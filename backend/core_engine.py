import pandas as pd
import numpy as np
import os
import time
import logging
import joblib
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
from unidecode import unidecode

# Bibliotecas de IA Semântica
import faiss

# Importar módulos de melhorias
try:
    from exceptions import (
        ClassifierError, ModelNotFoundError, ModelLoadError,
        InvalidDataError, CacheCorruptedError, ProcessingError
    )
    from validators import validate_text_input, validate_threshold
    from model_manager import get_model_manager
except ImportError as e:
    # Fallback se módulos não estiverem disponíveis
    logging.warning(f"Módulos de melhorias não disponíveis: {e}")
    # Criar stubs básicos
    class ClassifierError(Exception):
        pass
    class ModelNotFoundError(ClassifierError):
        pass
    class ModelLoadError(ClassifierError):
        pass
    class InvalidDataError(ClassifierError):
        pass
    class CacheCorruptedError(ClassifierError):
        pass
    class ProcessingError(ClassifierError):
        pass

    def validate_text_input(text, max_length=10000, field_name="texto"):
        if pd.isna(text) if hasattr(pd, 'isna') else (text is None or text == ''):
            return ""
        return str(text).strip()[:max_length]

    def validate_threshold(threshold):
        threshold = float(threshold)
        if not 0.0 <= threshold <= 1.0:
            raise ValueError(f"Threshold deve estar entre 0.0 e 1.0")
        return threshold

    def get_model_manager():
        class DummyManager:
            def get_model_path(self, custom_path=None):
                return os.path.join(os.path.dirname(os.path.abspath(__file__)), 'all-MiniLM-L6-v2')
        return DummyManager()

# Configuração de logging
# Criar handler de arquivo com encoding UTF-8
file_handler = logging.FileHandler('classificador_semantico.log', encoding='utf-8')
file_handler.setLevel(logging.INFO)

# Handler para console (stdout)
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# Formatter
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

# Configurar logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
logger.addHandler(file_handler)
logger.addHandler(console_handler)

# --- Configurações ---
BASE_APRENDIZADO_FILE = 'Base Analitica - Janeiro.24 a Setembro.25.xlsx'
# BASE_PENDENTE_FILE = 'Base 2 - Observação Pendente.xlsx'
BASE_PENDENTE_FILE = 'Base Anatel 2025 - Janeiro a 27.11.xlsx'

COLUNA_OBSERVACAO = 'observacao'
COLUNA_CLASSIFICACAO = 'Detalhamento'

COLUNA_SCORE_NOVA = 'Score Semantico'
COLUNA_CLASSIFICACAO_NOVA = 'Classificação Sugerida'
COLUNA_OBSERVACAO_REF = 'Observação de Referência (Match)'

SIMILARITY_THRESHOLD = 0.70

# --- CONFIGURAÇÕES ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = 'model_cache_semantic'

# Variável global para MODEL_PATH (pode ser sobrescrita)
MODEL_PATH = None  # Será definida dinamicamente pelo ModelManager

class SemanticPreprocessor:
    """
    Classe responsável por pré-processar textos antes da classificação.

    Realiza limpeza e normalização de textos para garantir consistência
    no processamento semântico.

    Attributes:
        Nenhum atributo público.
    """

    def clean(self, text: Any) -> str:
        """
        Limpa e normaliza um texto para processamento.

        Remove espaços extras, normaliza strings e trata valores nulos.

        Args:
            text: Texto a ser limpo (pode ser string, NaN, ou outro tipo)

        Returns:
            String limpa e normalizada, ou string vazia se o input for inválido

        Example:
            >>> preprocessor = SemanticPreprocessor()
            >>> preprocessor.clean("  Texto   com   espaços  ")
            'Texto com espaços'
            >>> preprocessor.clean(pd.NA)
            ''
        """
        try:
            return validate_text_input(text, max_length=10000, field_name="texto")
        except Exception:
            # Fallback para compatibilidade
            if pd.isna(text):
                return ""
            text = str(text).strip()
            text = " ".join(text.split())
            return text

class SemanticEngine:
    """
    Classe responsável por gerenciar o modelo de embeddings semânticos.

    Carrega o modelo sentence-transformers e converte textos em representações
    vetoriais (embeddings) que capturam o significado semântico.

    Attributes:
        model: Instância do modelo SentenceTransformer (carregado sob demanda)
        is_loaded: Flag indicando se o modelo já foi carregado
    """

    def __init__(self):
        """
        Inicializa o SemanticEngine sem carregar o modelo.

        O modelo é carregado sob demanda na primeira chamada de encode()
        para acelerar a inicialização da aplicação.
        """
        self.model = None
        self.is_loaded = False

    def load_model(self, model_path: Optional[str] = None):
        """
        Carrega o modelo de embeddings da pasta local.

        O modelo é carregado apenas uma vez (lazy loading) para otimizar
        o tempo de inicialização da aplicação.

        Args:
            model_path: Caminho customizado do modelo (opcional)

        Raises:
            ModelNotFoundError: Se a pasta do modelo não for encontrada
            ModelLoadError: Se houver erro ao carregar o modelo
        """
        if not self.is_loaded:
            from sentence_transformers import SentenceTransformer

            # Usar ModelManager para encontrar o modelo
            global MODEL_PATH
            try:
                model_manager = get_model_manager()
                if model_path:
                    MODEL_PATH = model_manager.get_model_path(custom_path=model_path)
                else:
                    MODEL_PATH = model_manager.get_model_path()

                logger.info(f"Carregando modelo OFFLINE da pasta: {MODEL_PATH}...")
            except ModelNotFoundError as e:
                raise ModelNotFoundError(
                    MODEL_PATH if MODEL_PATH else "modelo não especificado",
                    {'reason': 'modelo_nao_encontrado'}
                ) from e

            try:
                # Carrega direto da pasta local
                self.model = SentenceTransformer(MODEL_PATH)
                self.is_loaded = True
                logger.info("Modelo carregado com sucesso (Modo Offline)!")
            except Exception as e:
                error_msg = (
                    f"Erro ao carregar modelo local. "
                    f"Verifique se baixou o 'pytorch_model.bin' ou 'model.safetensors' "
                    f"e os arquivos '.json' corretamente."
                )
                logger.error(error_msg)
                raise ModelLoadError(MODEL_PATH, original_error=e) from e

    def encode(self, texts: List[str], batch_size: Optional[int] = None) -> np.ndarray:
        """
        Converte uma lista de textos em embeddings vetoriais.

        Args:
            texts: Lista de strings a serem convertidas em embeddings
            batch_size: Tamanho do lote para processamento (None = automático)

        Returns:
            numpy.ndarray: Array de embeddings com shape (n_texts, embedding_dim)

        Raises:
            ValueError: Se texts estiver vazio
            ProcessingError: Se houver erro durante o processamento

        Example:
            >>> engine = SemanticEngine()
            >>> textos = ["Sem sinal", "Não conecta"]
            >>> embeddings = engine.encode(textos)
            >>> print(embeddings.shape)
            (2, 384)
        """
        if not texts:
            raise ValueError("Lista de textos não pode estar vazia")

        # Ajustar batch size automaticamente se não especificado
        if batch_size is None:
            batch_size = min(64, max(8, len(texts) // 10))

        try:
            self.load_model()
            embeddings = self.model.encode(
                texts,
                batch_size=batch_size,
                show_progress_bar=True,
                convert_to_numpy=True,
                normalize_embeddings=True
            )
            return embeddings
        except Exception as e:
            raise ProcessingError("geração_de_embeddings", original_error=e) from e

class ComplaintClassifier:
    """
    Classe principal para classificação semântica de reclamações.

    Gerencia todo o processo de classificação, desde o carregamento da base
    de aprendizado até a classificação de novos textos usando busca semântica
    com FAISS.

    Attributes:
        preprocessor: Instância de SemanticPreprocessor para limpeza de textos
        engine: Instância de SemanticEngine para geração de embeddings
        faiss_index: Índice FAISS para busca rápida de similaridade
        df_base: DataFrame pandas com a base de aprendizado
        base_vectors: Array numpy com os embeddings da base de aprendizado
    """

    def __init__(self):
        """
        Inicializa o classificador com componentes básicos.

        O índice FAISS e a base de dados são carregados posteriormente
        através dos métodos load_training_data() ou load_cache().
        """
        self.preprocessor = SemanticPreprocessor()
        self.engine = SemanticEngine()
        self.faiss_index = None
        self.df_base = None
        self.base_vectors = None

    def load_training_data(self, filepath: str = BASE_APRENDIZADO_FILE) -> bool:
        """
        Carrega a base de aprendizado de um arquivo Excel.

        O arquivo deve conter as colunas 'observacao' e 'Detalhamento'.
        Remove duplicatas e valores nulos, e prepara os textos para processamento.

        Args:
            filepath: Caminho para o arquivo Excel com a base de aprendizado

        Returns:
            bool: True se carregou com sucesso, False caso contrário

        Raises:
            FileNotFoundError: Se o arquivo não existir
            InvalidDataError: Se o arquivo não tiver as colunas obrigatórias

        Note:
            Este método não constrói o índice FAISS. Chame build_index()
            após carregar os dados para poder classificar.
        """
        logger.info(f"Carregando base de conhecimento: {filepath}")

        try:
            from validators import validate_excel_file

            # Validar arquivo
            validation = validate_excel_file(
                filepath,
                required_columns=[COLUNA_OBSERVACAO, COLUNA_CLASSIFICACAO]
            )
        except ImportError:
            # Fallback se validators não estiver disponível
            if not os.path.exists(filepath):
                raise FileNotFoundError(filepath, "Base de aprendizado")
            validation = {'valid': True}

        try:
            df = pd.read_excel(filepath)

            # Validar colunas
            if COLUNA_OBSERVACAO not in df.columns or COLUNA_CLASSIFICACAO not in df.columns:
                missing = []
                if COLUNA_OBSERVACAO not in df.columns:
                    missing.append(COLUNA_OBSERVACAO)
                if COLUNA_CLASSIFICACAO not in df.columns:
                    missing.append(COLUNA_CLASSIFICACAO)
                raise InvalidDataError(
                    f"Colunas obrigatórias ausentes: {missing}",
                    field="colunas",
                    details={'found': list(df.columns), 'required': [COLUNA_OBSERVACAO, COLUNA_CLASSIFICACAO]}
                )

            # Processar dados
            df = df.dropna(subset=[COLUNA_OBSERVACAO, COLUNA_CLASSIFICACAO])
            self.df_base = df.drop_duplicates(subset=[COLUNA_OBSERVACAO]).reset_index(drop=True)
            self.df_base['processed_text'] = self.df_base[COLUNA_OBSERVACAO].apply(self.preprocessor.clean)

            logger.info(f"Base carregada: {len(self.df_base)} registros.")
            return True

        except (FileNotFoundError, InvalidDataError):
            raise
        except Exception as e:
            logger.error(f"Erro ao carregar base: {e}")
            raise ProcessingError("carregamento_base_aprendizado", original_error=e) from e

    def build_index(self, training_filepath: Optional[str] = None):
        """
        Constrói o índice FAISS a partir da base de aprendizado.

        Args:
            training_filepath: Caminho do arquivo de treinamento (para cache)
        """
        if self.df_base is None:
            raise ValueError("Base de dados não carregada. Chame load_training_data() primeiro.")

        logger.info("Gerando embeddings (pode demorar)...")
        texts = self.df_base['processed_text'].tolist()

        if not texts:
            raise ValueError("Nenhum texto válido na base de aprendizado.")

        try:
            self.base_vectors = self.engine.encode(texts)
            d = self.base_vectors.shape[1]
            self.faiss_index = faiss.IndexFlatIP(d)
            self.faiss_index.add(self.base_vectors)
            logger.info(f"Índice criado: {self.faiss_index.ntotal} vetores.")
        except Exception as e:
            raise ProcessingError("construcao_indice_faiss", original_error=e) from e

    def save_cache(self, training_filepath: Optional[str] = None):
        """
        Salva cache com metadata para validação futura.

        Args:
            training_filepath: Caminho do arquivo de treinamento (para hash)
        """
        os.makedirs(CACHE_DIR, exist_ok=True)

        # Gerar hash do arquivo de treinamento se fornecido
        data_hash = None
        if training_filepath and os.path.exists(training_filepath):
            try:
                with open(training_filepath, 'rb') as f:
                    data_hash = hashlib.md5(f.read()).hexdigest()
            except Exception as e:
                logger.warning(f"Erro ao gerar hash do arquivo: {e}")

        # Criar metadata
        metadata = {
            'data_hash': data_hash,
            'timestamp': datetime.now().isoformat(),
            'model_name': 'all-MiniLM-L6-v2',
            'model_path': MODEL_PATH if MODEL_PATH else 'unknown',
            'threshold': SIMILARITY_THRESHOLD,
            'num_records': len(self.df_base) if self.df_base is not None else 0,
            'vector_dim': self.base_vectors.shape[1] if self.base_vectors is not None else None
        }

        # Salvar cache com metadata
        cache_data = {
            'vectors': self.base_vectors,
            'df': self.df_base,
            'metadata': metadata
        }

        cache_path = os.path.join(CACHE_DIR, 'cache_data.joblib')
        joblib.dump(cache_data, cache_path)

        # Salvar metadata separadamente para leitura rápida
        metadata_path = os.path.join(CACHE_DIR, 'cache_metadata.json')
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

        logger.info(f"Cache salvo com {metadata['num_records']} registros.")

    def load_cache(self, training_filepath: Optional[str] = None,
                   validate_hash: bool = True) -> bool:
        """
        Carrega cache com validação de integridade.

        Args:
            training_filepath: Caminho do arquivo de treinamento (para validação)
            validate_hash: Se True, valida hash do arquivo de treinamento

        Returns:
            True se cache foi carregado com sucesso, False caso contrário

        Raises:
            CacheCorruptedError: Se o cache estiver corrompido
        """
        try:
            if not os.path.exists(CACHE_DIR):
                return False

            logger.info("Tentando carregar cache...")

            # Tentar carregar cache novo (com metadata)
            cache_path = os.path.join(CACHE_DIR, 'cache_data.joblib')
            if os.path.exists(cache_path):
                try:
                    cache_data = joblib.load(cache_path)

                    # Validar estrutura
                    if not isinstance(cache_data, dict) or 'vectors' not in cache_data:
                        raise CacheCorruptedError(cache_path, "estrutura_invalida")

                    metadata = cache_data.get('metadata', {})

                    # Validar hash se solicitado
                    if validate_hash and training_filepath and os.path.exists(training_filepath):
                        current_hash = None
                        try:
                            with open(training_filepath, 'rb') as f:
                                current_hash = hashlib.md5(f.read()).hexdigest()
                        except Exception as e:
                            logger.warning(f"Erro ao gerar hash atual: {e}")

                        cached_hash = metadata.get('data_hash')
                        if cached_hash and current_hash and cached_hash != current_hash:
                            logger.info("Base de aprendizado mudou, cache inválido.")
                            return False

                    # Carregar dados
                    self.base_vectors = cache_data['vectors']
                    self.df_base = cache_data['df']

                    # Reconstruir índice FAISS
                    d = self.base_vectors.shape[1]
                    self.faiss_index = faiss.IndexFlatIP(d)
                    self.faiss_index.add(self.base_vectors)

                    # Carregar modelo para uso futuro
                    self.engine.load_model()

                    logger.info(f"Cache carregado: {metadata.get('num_records', 'unknown')} registros.")
                    return True

                except CacheCorruptedError:
                    raise
                except Exception as e:
                    logger.warning(f"Erro ao carregar cache novo: {e}, tentando formato antigo...")

            # Fallback: formato antigo (compatibilidade)
            vec_path = os.path.join(CACHE_DIR, 'base_vectors.joblib')
            df_path = os.path.join(CACHE_DIR, 'df_base.pkl')

            if os.path.exists(vec_path) and os.path.exists(df_path):
                logger.info("Carregando cache em formato antigo...")
                self.base_vectors = joblib.load(vec_path)
                self.df_base = pd.read_pickle(df_path)

                d = self.base_vectors.shape[1]
                self.faiss_index = faiss.IndexFlatIP(d)
                self.faiss_index.add(self.base_vectors)

                self.engine.load_model()
                logger.info("Cache carregado (formato antigo).")

                # Migrar para novo formato
                self.save_cache(training_filepath)
                return True

            return False

        except CacheCorruptedError:
            raise
        except Exception as e:
            logger.error(f"Erro ao carregar cache: {e}")
            return False

    def add_to_base_batch(self, registros):
        """
        Adiciona múltiplos registros à base de conhecimento (FAISS e DataFrame) em lote.
        registros: lista de dicionários com 'observacao' e 'classificacao'
        Retorna: número de registros adicionados
        """
        if self.df_base is None or self.faiss_index is None:
            logger.warning("Base não inicializada. Não é possível adicionar registros.")
            return 0

        if not registros:
            return 0

        try:
            # Filtrar registros que já existem e preparar dados
            novos_dados = []
            textos_limpos = []

            for registro in registros:
                observacao = registro['observacao']
                classificacao = registro['classificacao']
                cleaned_obs = self.preprocessor.clean(observacao)

                # Verificar se já existe (evitar duplicatas)
                if cleaned_obs not in self.df_base['processed_text'].values:
                    novos_dados.append({
                        COLUNA_OBSERVACAO: observacao,
                        COLUNA_CLASSIFICACAO: classificacao,
                        'processed_text': cleaned_obs
                    })
                    textos_limpos.append(cleaned_obs)

            if not novos_dados:
                logger.info("Todos os registros já existem na base.")
                return 0

            # Adicionar ao DataFrame em lote
            novos_df = pd.DataFrame(novos_dados)
            self.df_base = pd.concat([self.df_base, novos_df], ignore_index=True)

            # Gerar embeddings em lote (muito mais eficiente)
            logger.info(f"Gerando embeddings para {len(textos_limpos)} novos registros...")
            embeddings = self.engine.encode(textos_limpos)

            # Adicionar ao índice FAISS em lote
            self.faiss_index.add(embeddings)

            # Atualizar base_vectors
            if self.base_vectors is None:
                self.base_vectors = embeddings
            else:
                self.base_vectors = np.vstack([self.base_vectors, embeddings])

            logger.info(f"[OK] {len(novos_dados)} registros adicionados à base FAISS")
            return len(novos_dados)

        except Exception as e:
            logger.error(f"Erro ao adicionar registros à base: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return 0

    def add_to_base(self, observacao, classificacao):
        """
        Adiciona um novo registro à base de conhecimento (FAISS e DataFrame).
        Mantido para compatibilidade, mas recomenda-se usar add_to_base_batch para múltiplos registros.
        Retorna: True se adicionado, False caso contrário
        """
        resultado = self.add_to_base_batch([{'observacao': observacao, 'classificacao': classificacao}])
        return resultado > 0

    def classify_batch(self, input_texts):
        logger.info(f"Classificando lote de {len(input_texts)}...")
        cleaned_texts = [self.preprocessor.clean(t) for t in input_texts]
        query_vectors = self.engine.encode(cleaned_texts)
        D, I = self.faiss_index.search(query_vectors, 1)

        results = []
        for i in range(len(input_texts)):
            score = float(D[i][0])
            idx_match = int(I[i][0])

            if score >= SIMILARITY_THRESHOLD and idx_match >= 0:
                match_row = self.df_base.iloc[idx_match]
                results.append({
                    COLUNA_CLASSIFICACAO_NOVA: match_row[COLUNA_CLASSIFICACAO],
                    COLUNA_SCORE_NOVA: score,
                    COLUNA_OBSERVACAO_REF: match_row[COLUNA_OBSERVACAO]
                })
            else:
                ref_text = self.df_base.iloc[idx_match][COLUNA_OBSERVACAO] if idx_match >= 0 else 'N/A'
                results.append({
                    COLUNA_CLASSIFICACAO_NOVA: 'BAIXA CONFIANÇA - REVISAR',
                    COLUNA_SCORE_NOVA: score,
                    COLUNA_OBSERVACAO_REF: ref_text
                })
        return results

def processar_classificacao():
    start_time = time.time()
    logger.info(">>> INICIANDO CLASSIFICADOR SEMÂNTICO (OFFLINE) <<<")

    classifier = ComplaintClassifier()

    # Pipeline
    if not classifier.load_cache():
        if classifier.load_training_data():
            classifier.build_index()
            classifier.save_cache()
        else:
            return

    # Processamento Arquivo Pendente
    if not os.path.exists(BASE_PENDENTE_FILE):
        logger.error(f"Arquivo pendente não encontrado.")
        return

    try:
        df_pendente = pd.read_excel(BASE_PENDENTE_FILE)
        if COLUNA_OBSERVACAO not in df_pendente.columns:
            logger.error("Coluna observacao nao encontrada.")
            return

        mask_validos = df_pendente[COLUNA_OBSERVACAO].notna() & (df_pendente[COLUNA_OBSERVACAO].astype(str).str.strip() != "")
        df_to_process = df_pendente[mask_validos].copy()

        texts_to_process = df_to_process[COLUNA_OBSERVACAO].astype(str).tolist()
        indices_to_process = df_to_process.index

        if texts_to_process:
            classification_results = classifier.classify_batch(texts_to_process)

            df_pendente[COLUNA_CLASSIFICACAO_NOVA] = np.nan
            df_pendente[COLUNA_SCORE_NOVA] = 0.0
            df_pendente[COLUNA_OBSERVACAO_REF] = ""

            # Coletar classificações com score > 0.8 para adicionar à base
            novos_registros = []

            for i, idx in enumerate(indices_to_process):
                res = classification_results[i]
                df_pendente.at[idx, COLUNA_CLASSIFICACAO_NOVA] = res[COLUNA_CLASSIFICACAO_NOVA]
                df_pendente.at[idx, COLUNA_SCORE_NOVA] = res[COLUNA_SCORE_NOVA]
                df_pendente.at[idx, COLUNA_OBSERVACAO_REF] = res[COLUNA_OBSERVACAO_REF]

                # Se score > 0.8 e não for "BAIXA CONFIANÇA", adicionar à base
                if res[COLUNA_SCORE_NOVA] > 0.8 and res[COLUNA_CLASSIFICACAO_NOVA] != 'BAIXA CONFIANÇA - REVISAR':
                    observacao_original = df_pendente.at[idx, COLUNA_OBSERVACAO]
                    classificacao = res[COLUNA_CLASSIFICACAO_NOVA]
                    novos_registros.append({
                        'observacao': observacao_original,
                        'classificacao': classificacao,
                        'score': res[COLUNA_SCORE_NOVA]
                    })

            # Adicionar novos registros à base FAISS
            if novos_registros:
                logger.info(f"Adicionando {len(novos_registros)} novos registros à base de conhecimento (score > 0.8)...")
                # Usar método batch para adicionar todos de uma vez (muito mais eficiente)
                adicionados = classifier.add_to_base_batch(novos_registros)

                logger.info(f"[OK] {adicionados} registros adicionados à base FAISS")

                # Atualizar cache com a base expandida
                classifier.save_cache()
                logger.info("[OK] Cache atualizado com novos registros")

                # Salvar base de aprendizado atualizada
                try:
                    # Ler base original para preservar outras colunas
                    df_base_original = pd.read_excel(BASE_APRENDIZADO_FILE)
                    # Adicionar novos registros
                    novos_df = pd.DataFrame([{
                        COLUNA_OBSERVACAO: r['observacao'],
                        COLUNA_CLASSIFICACAO: r['classificacao']
                    } for r in novos_registros])
                    df_base_atualizada = pd.concat([df_base_original, novos_df], ignore_index=True)
                    # Remover duplicatas baseado na observação
                    df_base_atualizada = df_base_atualizada.drop_duplicates(subset=[COLUNA_OBSERVACAO], keep='last')
                    # Salvar
                    df_base_atualizada.to_excel(BASE_APRENDIZADO_FILE, index=False)
                    logger.info(f"[OK] Base de aprendizado atualizada: {BASE_APRENDIZADO_FILE}")
                except Exception as e:
                    logger.warning(f"Não foi possível atualizar arquivo de base de aprendizado: {e}")

            date_stamp = datetime.now().strftime("%Y%m%d")
            base_name = os.path.splitext(BASE_PENDENTE_FILE)[0]
            output_file = f"{base_name}_CLASSIFICADO_{date_stamp}.xlsx"
            df_pendente.to_excel(output_file, index=False)

            scores = [r[COLUNA_SCORE_NOVA] for r in classification_results]
            matches = sum(1 for s in scores if s >= SIMILARITY_THRESHOLD)
            logger.info(f"Sucesso: {matches} / {len(scores)} ({(matches/len(scores)):.1%})")
            logger.info(f"Salvo: {output_file}")

    except Exception as e:
        logger.error(f"Erro: {e}")

    logger.info(f"Tempo: {time.time() - start_time:.2f}s")

if __name__ == "__main__":
    processar_classificacao()

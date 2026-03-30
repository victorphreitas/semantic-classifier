"""
Model path resolution for the Semantic Classifier backend.
Matches the calling signatures used in core_engine.py.
"""

import os
from exceptions import ModelNotFoundError

_DEFAULT_MODEL_DIR = "all-MiniLM-L6-v2"
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


class ModelManager:
    """Resolves the local path to the sentence-transformers model directory."""

    def get_model_path(self, custom_path=None):
        """
        Returns the absolute path to the model directory.

        Args:
            custom_path: Override path (relative or absolute). If None, uses
                         the default 'all-MiniLM-L6-v2' directory next to this file.

        Raises:
            ModelNotFoundError: If the resolved directory does not exist.
        """
        if custom_path:
            path = custom_path if os.path.isabs(custom_path) else os.path.join(_SCRIPT_DIR, custom_path)
        else:
            path = os.path.join(_SCRIPT_DIR, _DEFAULT_MODEL_DIR)

        if not os.path.isdir(path):
            raise ModelNotFoundError(path, {'reason': 'diretorio_nao_encontrado'})

        return path


def get_model_manager():
    """Returns a ModelManager instance (factory used by core_engine.py)."""
    return ModelManager()

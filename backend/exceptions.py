"""
Custom exceptions for the Semantic Classifier backend.
Matches the calling signatures used in core_engine.py.
"""


class ClassifierError(Exception):
    """Base exception for all classifier errors."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args)


class ModelNotFoundError(ClassifierError):
    """Raised when the model directory or files cannot be located."""
    def __init__(self, model_path=None, details=None, **kwargs):
        message = f"Model not found: {model_path}" if model_path else "Model not found"
        super().__init__(message)
        self.model_path = model_path
        self.details = details or {}


class ModelLoadError(ClassifierError):
    """Raised when the model exists but fails to load."""
    def __init__(self, model_path=None, original_error=None, **kwargs):
        message = f"Failed to load model: {model_path}" if model_path else "Failed to load model"
        if original_error:
            message += f" — {original_error}"
        super().__init__(message)
        self.model_path = model_path
        self.original_error = original_error


class InvalidDataError(ClassifierError):
    """Raised when input data fails validation."""
    def __init__(self, message=None, field=None, details=None, **kwargs):
        super().__init__(message or "Invalid data")
        self.field = field
        self.details = details or {}


class CacheCorruptedError(ClassifierError):
    """Raised when a cache file exists but its contents are invalid."""
    def __init__(self, cache_path=None, reason=None, **kwargs):
        message = f"Cache corrupted: {cache_path}"
        if reason:
            message += f" ({reason})"
        super().__init__(message)
        self.cache_path = cache_path
        self.reason = reason


class ProcessingError(ClassifierError):
    """Raised when a processing step fails at runtime."""
    def __init__(self, operation=None, original_error=None, **kwargs):
        message = f"Processing error during: {operation}" if operation else "Processing error"
        if original_error:
            message += f" — {original_error}"
        super().__init__(message)
        self.operation = operation
        self.original_error = original_error

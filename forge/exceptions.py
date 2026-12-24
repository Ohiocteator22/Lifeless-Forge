# forge/exceptions.py

class ForgeError(Exception):
    """Base exception for all Forge errors."""
    pass

class GenerationError(ForgeError):
    """Raised when archive generation fails."""
    pass

class ExtractionError(ForgeError, ValueError):
    """Raised when archive extraction fails.

    Also subclasses ValueError because extraction-safety rejections
    (path traversal, symlinks, ...) are invalid-value situations and
    callers historically catch ValueError for them.
    """
    pass

class CompressionError(ForgeError):
    """Raised when compression fails."""
    pass

class ConfigurationError(ForgeError):
    """Raised for configuration or validation errors."""
    pass

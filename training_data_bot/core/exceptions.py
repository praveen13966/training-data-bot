"""
Exceptions module.

Source: PDF Listing 3 imports `TrainingDataBotError` from `.core.exceptions`.
Listing 17 raises `ConfigurationError` on component-init failure.
Listing 39.1 raises `DocumentLoadError` on load failure.
Listing 46.3 raises `DocumentLoadError` when python-docx is missing.
Listing 47.3 raises `DocumentLoadError` when PyMuPDF is missing.

Assumption (from missing detail): the PDF names these exceptions and shows
them being raised/imported but never defines their bodies. Minimal
implementations are added here, each subclassing a common base as implied by
`TrainingDataBotError` being the general "alarm system" described in Part 3
("TrainingDataBotError = The alarm system (tells us when something goes
wrong)").
"""

from typing import Any, Optional


class TrainingDataBotError(Exception):
    """
    Base exception for the Training Data Bot.

    PDF: "TrainingDataBotError = The alarm system (tells us when something
    goes wrong)" (Part 3, Listing 3 explanation).
    """

    def __init__(self, message: str, *, cause: Optional[BaseException] = None, **context: Any):
        super().__init__(message)
        self.message = message
        self.cause = cause
        self.context = context

    def __str__(self) -> str:
        if self.cause:
            return f"{self.message} (caused by: {self.cause!r})"
        return self.message


class ConfigurationError(TrainingDataBotError):
    """
    Raised when bot component initialization fails.

    PDF Listing 17:
        except Exception as e:
            raise ConfigurationError("Failed to initialize bot components", ...)
    """


class DocumentLoadError(TrainingDataBotError):
    """
    Raised when a document fails to load.

    PDF Listing 39.1:
        raise DocumentLoadError(
            f"Failed to load document from {source}",
            file_path=str(source),
            cause=e
        )
    """

    def __init__(self, message: str, *, file_path: Optional[str] = None,
                 cause: Optional[BaseException] = None, **context: Any):
        super().__init__(message, cause=cause, file_path=file_path, **context)
        self.file_path = file_path

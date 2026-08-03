"""
Source: PDF Listing 5:
    from .tasks import (
        QAGenerator,
        ClassificationGenerator,
        SummarizationGenerator,
        TaskTemplate,
    )
`TaskTemplate` itself lives in core.models (Listing 27.1) and is re-exported
here so the import path shown in the PDF works unchanged.
"""

from ..core.models import TaskTemplate
from .generators import ClassificationGenerator, QAGenerator, SummarizationGenerator
from .manager import TaskManager

__all__ = [
    "QAGenerator",
    "ClassificationGenerator",
    "SummarizationGenerator",
    "TaskTemplate",
    "TaskManager",
]

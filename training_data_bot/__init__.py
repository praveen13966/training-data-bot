"""
Training Data Curation Bot

Enterprise-grade training data curation bot for LLM fine-tuning using
Decodo + Python automation.
"""
# Source: PDF Listing 1 ("Part 1: The Welcome Sign")

# Source: PDF Listing 2 ("Part 2: Factory Metadata")
__version__ = "0.1.0"
__author__ = "Training Data Bot Team"
__email__ = "team@company.com"
__description__ = "Enterprise-grade training data curation bot for LLM fine-tuning"

# Source: PDF Listing 3 ("Part 3: Core imports for easy access")
from .core.config import settings
from .core.logging import get_logger
from .core.exceptions import TrainingDataBotError

# Source: PDF Listing 4 ("Part 3: Main bot class")
from .bot import TrainingDataBot

# Source: PDF Listing 5 ("Part 3: Specialized workers")
from .sources import (
    PDFLoader,
    WebLoader,
    DocumentLoader,
    UnifiedLoader,
)

from .tasks import (
    QAGenerator,
    ClassificationGenerator,
    SummarizationGenerator,
    TaskTemplate,
)

# Source: PDF Listing 6 ("Part 3: Support services")
from .decodo import DecodoClient
from .preprocessing import TextPreprocessor
from .evaluation import QualityEvaluator
from .storage import DatasetExporter

# Source: PDF Listing 7 ("Part 4: The 'What Customers Can Buy' List")
__all__ = [
    # Core
    "TrainingDataBot",
    "settings",
    "get_logger",
    "TrainingDataBotError",

    # Sources
    "PDFLoader",
    "WebLoader",
    "DocumentLoader",
    "UnifiedLoader",

    # Tasks
    "QAGenerator",
    "ClassificationGenerator",
    "SummarizationGenerator",
    "TaskTemplate",

    # Services
    "DecodoClient",
    "TextPreprocessor",
    "QualityEvaluator",
    "DatasetExporter",
]

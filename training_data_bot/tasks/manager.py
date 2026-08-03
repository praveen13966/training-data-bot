"""
TaskManager - "Nick Fury (organizes all the missions)" (PDF Listing 15 /
"Avengers Analogy" in Step 2, Part 1: "TaskManager = Nick Fury (organizes
all the missions)").

Assumption (from missing detail): the PDF names this class and its import
(`from .tasks import TaskManager`, Listing 15) but never shows its body.
A minimal dispatcher is implemented, routing each `TaskType` to its
matching generator from generators.py.
"""

from typing import Dict, List

from ..core.models import TaskResult, TaskType, TextChunk
from .generators import BaseGenerator, ClassificationGenerator, QAGenerator, SummarizationGenerator


class TaskManager:
    def __init__(self):
        self._generators: Dict[TaskType, BaseGenerator] = {
            TaskType.QA_GENERATION: QAGenerator(),
            TaskType.CLASSIFICATION: ClassificationGenerator(),
            TaskType.SUMMARIZATION: SummarizationGenerator(),
        }

    def supported_task_types(self) -> List[TaskType]:
        return list(self._generators.keys())

    async def run_task(self, task_type: TaskType, chunk: TextChunk, ai_client) -> TaskResult:
        generator = self._generators.get(task_type)
        if generator is None:
            raise ValueError(
                f"No generator registered for task type: {task_type}. "
                f"Supported: {self.supported_task_types()}"
            )
        return await generator.generate(chunk, ai_client)

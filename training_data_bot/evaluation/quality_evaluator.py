"""
QualityEvaluator - "the quality inspector" (PDF Listing 6:
"from .evaluation import QualityEvaluator  # The quality checker").

Assumption (from missing detail): the PDF specifies *where* this component
is used -- Listing 20's Magic Recipe step "Check quality / Keep the good
ones!", and Listing 21's signature
    async def evaluate_dataset(self, dataset: Dataset, detailed_report: bool = True) -> QualityReport
-- and it lists the five QualityMetric categories (toxicity, bias,
diversity, coherence, relevance), but never shows scoring logic. A minimal,
deterministic heuristic scorer is implemented for each of those five named
metrics so the pipeline the PDF describes can actually run end-to-end.
"""

from typing import Dict, List
from uuid import uuid4

from ..core.models import Dataset, QualityMetric, QualityReport, TrainingExample


class QualityEvaluator:
    def __init__(self, pass_threshold: float = 0.5):
        self.pass_threshold = pass_threshold

    def score_example(self, example: TrainingExample) -> Dict[str, float]:
        input_len = len(example.input_text.strip())
        output_len = len(example.output_text.strip())

        # Deterministic heuristics standing in for the PDF's named metrics.
        coherence = 1.0 if output_len > 0 else 0.0
        relevance = 1.0 if input_len > 0 and output_len > 0 else 0.0
        diversity = min(1.0, len(set(example.output_text.split())) / max(output_len, 1) * 5)
        toxicity = 0.0  # Assumption: no toxicity model specified; default clean.
        bias = 0.0  # Assumption: no bias model specified; default neutral.

        return {
            QualityMetric.COHERENCE.value: coherence,
            QualityMetric.RELEVANCE.value: relevance,
            QualityMetric.DIVERSITY.value: round(diversity, 3),
            QualityMetric.TOXICITY.value: toxicity,
            QualityMetric.BIAS.value: bias,
        }

    def passes(self, scores: Dict[str, float]) -> bool:
        positive = [
            scores[QualityMetric.COHERENCE.value],
            scores[QualityMetric.RELEVANCE.value],
        ]
        negative = [scores[QualityMetric.TOXICITY.value], scores[QualityMetric.BIAS.value]]
        overall = sum(positive) / len(positive) - sum(negative) / max(len(negative), 1)
        return overall >= self.pass_threshold

    async def evaluate_dataset(self, dataset: Dataset, detailed_report: bool = True) -> QualityReport:
        issues: List[str] = []
        warnings: List[str] = []
        example_scores = []

        for example in dataset.examples:
            scores = example.quality_scores or self.score_example(example)
            example_scores.append(scores)
            if not self.passes(scores):
                issues.append(f"Example {example.id} failed quality thresholds")

        if not dataset.examples:
            warnings.append("Dataset has zero examples")

        if example_scores:
            overall_score = sum(
                sum(s.values()) / len(s) for s in example_scores
            ) / len(example_scores)
        else:
            overall_score = 0.0

        report = QualityReport(
            target_id=dataset.id,
            overall_score=round(overall_score, 3),
            passed=len(issues) == 0 and bool(dataset.examples),
            metric_scores={"per_example_count": len(example_scores)} if detailed_report else {},
            issues=issues,
            warnings=warnings,
        )
        return report

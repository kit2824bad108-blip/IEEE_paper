"""Seeded benchmark generation for SkillGapAI."""

from .dataset import DatasetConfig, generate_dataset
from .families import FAMILIES
from .generator import GenerationConfig, generate, instance_to_json
from .ground_truth import MAX_GROUND_TRUTH_N, ground_truth, write_answers
from .resumes import SKILL_POOL, distractor_terms, role_skill_matrix, synthetic_resume

__all__ = [
    "FAMILIES",
    "MAX_GROUND_TRUTH_N",
    "SKILL_POOL",
    "DatasetConfig",
    "GenerationConfig",
    "distractor_terms",
    "generate",
    "generate_dataset",
    "ground_truth",
    "instance_to_json",
    "role_skill_matrix",
    "synthetic_resume",
    "write_answers",
]

from dataclasses import dataclass


@dataclass(frozen=True)
class Goal:
    description: str
    success_criteria: str


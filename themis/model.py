"""Core data types: the vocabulary shared by every other module."""

from dataclasses import dataclass, field
from enum import Enum


class LinkType(str, Enum):
    DELEGATE = "delegate"
    ADVISE = "advise"
    VERIFY_REJECT = "verify_reject"
    APPROVE = "approve"


@dataclass(frozen=True)
class Role:
    name: str
    mandate: str
    produces: tuple = ()
    human: bool = False


@dataclass(frozen=True)
class Link:
    source: str
    target: str
    type: LinkType


@dataclass(frozen=True)
class ModelTier:
    name: str
    cost: int            # price of one attempt, in paise
    pass_rate: float     # measured share of outputs that pass verification


@dataclass(frozen=True)
class Organisation:
    name: str
    roles: dict
    links: tuple
    tiers: tuple
    risk: dict           # action name -> risk tier, 0 to 3
    approvers: dict      # risk tier -> role name
    max_reports: int = 7
    max_loops: int = 2


@dataclass
class Task:
    id: str
    role: str
    kind: str
    action: str
    inputs: dict
    budget: int          # in paise
    evidence: list = field(default_factory=list)


@dataclass(frozen=True)
class Artefact:
    task_id: str
    kind: str
    content: dict
    tier: str


@dataclass(frozen=True)
class CheckResult:
    verifier: str
    passed: bool
    evidence: str = ""

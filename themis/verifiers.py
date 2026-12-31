"""Verifiers: work can be sent back only with evidence from one of these."""

from abc import ABC, abstractmethod

from .model import CheckResult


class Verifier(ABC):
    name = "verifier"

    @abstractmethod
    def problem(self, artefact, task):
        """Return a description of what is wrong, or an empty string."""

    def check(self, artefact, task):
        found = self.problem(artefact, task)
        return CheckResult(self.name, not found, found)


class SchemaVerifier(Verifier):
    name = "schema_check"

    def __init__(self, required):
        self.required = required

    def problem(self, artefact, task):
        missing = [k for k in self.required if k not in artefact.content]
        return f"missing fields: {missing}" if missing else ""


class ReconcileVerifier(Verifier):
    """The reported total must equal the sum of distinct invoices."""

    name = "ledger_reconcile"

    def problem(self, artefact, task):
        unique = {i["number"]: i["amount"] for i in task.inputs["invoices"]}
        expected = sum(unique.values())
        reported = artefact.content.get("total")
        if reported != expected:
            return f"total is {reported}, ledger says {expected}"
        return ""


def verifiers_for(kind):
    """Factory: which checks apply to which kind of artefact."""
    registry = {
        "expense_report": (SchemaVerifier(("total", "duplicates")), ReconcileVerifier()),
    }
    return registry[kind]

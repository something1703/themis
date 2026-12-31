"""The engine runs one task: produce, verify, revise or escalate, approve, record."""

from dataclasses import dataclass

from .verifiers import verifiers_for


@dataclass(frozen=True)
class Outcome:
    status: str          # accepted, denied, over_budget or unverified
    artefact: object
    spent: int


class Engine:
    def __init__(self, org, router, worker, desk, ledger):
        self.org = org
        self.router = router
        self.worker = worker
        self.desk = desk
        self.ledger = ledger

    def run(self, task):
        spent = 0
        for tier in self.router.tiers[self.router.start_tier():]:
            for attempt in range(1, self.org.max_loops + 1):
                if spent + tier.cost > task.budget:
                    return self._finish(task, "over_budget", None, spent)
                artefact = self.worker.produce(task, tier)
                spent += tier.cost
                failures = self._verify(task, artefact, attempt)
                if not failures:
                    return self._approve(task, artefact, spent)
                task.evidence = failures
        return self._finish(task, "unverified", None, spent)

    def _verify(self, task, artefact, attempt):
        results = [v.check(artefact, task) for v in verifiers_for(task.kind)]
        failures = [f"{r.verifier}: {r.evidence}" for r in results if not r.passed]
        self.ledger.append("verified", task=task.id, tier=artefact.tier,
                           attempt=attempt, passed=not failures, evidence=failures)
        return failures

    def _approve(self, task, artefact, spent):
        allowed, by = self.desk.allows(task, artefact)
        self.ledger.append("approval", task=task.id, action=task.action,
                           allowed=allowed, by=by)
        return self._finish(task, "accepted" if allowed else "denied", artefact, spent)

    def _finish(self, task, status, artefact, spent):
        self.ledger.append("finished", task=task.id, status=status, spent=spent)
        return Outcome(status, artefact, spent)

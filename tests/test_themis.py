import json
import unittest
from pathlib import Path

from themis.approvals import ApprovalDesk
from themis.engine import Engine
from themis.ledger import DecisionLedger
from themis.model import Artefact, ModelTier, Task
from themis.odl import CompileError, compile_org
from themis.router import Router
from themis.workers import SimulatedWorker

ROOT = Path(__file__).resolve().parent.parent
ORG = compile_org((ROOT / "org" / "kapas-and-co.yaml").read_text())
INVOICES = json.loads((ROOT / "data" / "invoices.json").read_text())


def run(budget=500, approve=True, action="payment.release"):
    ledger = DecisionLedger()
    engine = Engine(ORG, Router(ORG.tiers), SimulatedWorker(),
                    ApprovalDesk(ORG, lambda task, artefact: approve), ledger)
    task = Task("T", "analyst", "expense_report", action, {"invoices": INVOICES}, budget)
    return engine.run(task), ledger


class ScriptedWorker:
    """Gives a wrong total a set number of times, then the right one."""

    def __init__(self, wrong):
        self.wrong = wrong

    def produce(self, task, tier):
        self.wrong -= 1
        total = 0 if self.wrong >= 0 else 30000
        return Artefact(task.id, task.kind, {"total": total, "duplicates": []}, tier.name)


class CompilerTests(unittest.TestCase):
    def test_all_problems_are_reported_together(self):
        with self.assertRaises(CompileError) as caught:
            compile_org((ROOT / "org" / "broken.yaml").read_text())
        text = " ".join(caught.exception.problems)
        for expected in ("undefined role: cmo", "authority cycle", "human approver"):
            self.assertIn(expected, text)

    def test_too_many_direct_reports(self):
        source = (ROOT / "org" / "kapas-and-co.yaml").read_text()
        with self.assertRaises(CompileError):
            compile_org(source.replace("max_reports: 7", "max_reports: 1"))


class RouterTests(unittest.TestCase):
    def test_cheap_model_first_when_it_pays(self):
        self.assertEqual(Router(ORG.tiers).start_tier(), 0)

    def test_skips_a_cheap_model_that_rarely_passes(self):
        tiers = (ModelTier("small", 5, 0.05), ModelTier("medium", 40, 0.85),
                 ModelTier("large", 300, 0.95))
        router = Router(tiers)
        self.assertEqual(router.start_tier(), 1)
        self.assertLess(router.expected_cost(1), router.expected_cost(0))


class EngineTests(unittest.TestCase):
    def test_failed_check_escalates_to_a_stronger_model(self):
        outcome, _ = run()
        self.assertEqual((outcome.status, outcome.spent), ("accepted", 50))
        self.assertEqual(outcome.artefact.tier, "medium")
        self.assertEqual(outcome.artefact.content["total"], 30000)

    def test_budget_is_never_exceeded(self):
        outcome, _ = run(budget=30)
        self.assertEqual(outcome.status, "over_budget")
        self.assertLessEqual(outcome.spent, 30)

    def test_risky_action_is_blocked_without_approval(self):
        self.assertEqual(run(approve=False)[0].status, "denied")

    def test_low_risk_action_needs_no_person(self):
        self.assertEqual(run(approve=False, action="report.save")[0].status, "accepted")

    def test_unknown_action_is_treated_as_risky(self):
        self.assertEqual(run(approve=False, action="server.delete")[0].status, "denied")


class BasisPathTests(unittest.TestCase):
    """One test for each independent path through Engine.run (Experiment 10)."""

    def test_all_five_paths(self):
        cases = (("no money for one attempt", 0, 3, "over_budget", 0),
                 ("passes first time", 0, 1000, "accepted", 5),
                 ("passes after a revision", 1, 1000, "accepted", 10),
                 ("passes on a stronger model", 2, 1000, "accepted", 50),
                 ("never passes", 99, 1000, "unverified", 690))
        for name, wrong, budget, status, spent in cases:
            with self.subTest(name):
                engine = Engine(ORG, Router(ORG.tiers), ScriptedWorker(wrong),
                                ApprovalDesk(ORG, lambda t, a: True), DecisionLedger())
                task = Task("T", "analyst", "expense_report", "report.save",
                            {"invoices": INVOICES}, budget)
                outcome = engine.run(task)
                self.assertEqual((outcome.status, outcome.spent), (status, spent))


class LedgerTests(unittest.TestCase):
    def test_tampering_is_detected(self):
        _, ledger = run()
        self.assertTrue(ledger.is_intact())
        ledger.entries()[1]["details"]["passed"] = True
        self.assertFalse(ledger.is_intact())


if __name__ == "__main__":
    unittest.main()

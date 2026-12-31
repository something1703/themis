"""Command line: python -m themis check | run [--deny] [--budget PAISE]"""

import argparse
import json
import sys
from pathlib import Path

from .approvals import ApprovalDesk
from .engine import Engine
from .ledger import DecisionLedger
from .model import Task
from .odl import CompileError, compile_org
from .router import Router
from .workers import SimulatedWorker

ROOT = Path(__file__).resolve().parent.parent


def rupees(paise):
    return f"Rs. {paise / 100:.2f}"


def check(path):
    try:
        org = compile_org(path.read_text())
    except CompileError as error:
        print(f"REJECTED  {path.name}")
        for problem in error.problems:
            print(f"  - {problem}")
        return 1
    print(f"OK  {org.name}: {len(org.roles)} roles, {len(org.links)} links, "
          f"{len(org.tiers)} model tiers")
    return 0


def run(path, invoices, budget, approve):
    org = compile_org(path.read_text())
    router, ledger = Router(org.tiers), DecisionLedger()
    desk = ApprovalDesk(org, decide=lambda task, artefact: approve)
    task = Task("T-001", "analyst", "expense_report", "payment.release",
                {"invoices": json.loads(invoices.read_text())}, budget)
    outcome = Engine(org, router, SimulatedWorker(), desk, ledger).run(task)
    for entry in ledger.entries():
        shown = ", ".join(f"{k}={v}" for k, v in entry["details"].items() if k != "task")
        print(f"{entry['seq']}. {entry['event']:<9} {shown}")
    print(f"Result: {outcome.status}, cost {rupees(outcome.spent)}")
    if outcome.artefact:
        print(f"Report: {outcome.artefact.content}")
    print(f"Ledger intact: {ledger.is_intact()}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="themis")
    parser.add_argument("command", choices=("check", "run"))
    parser.add_argument("--org", type=Path, default=ROOT / "org" / "kapas-and-co.yaml")
    parser.add_argument("--invoices", type=Path, default=ROOT / "data" / "invoices.json")
    parser.add_argument("--budget", type=int, default=500, help="in paise")
    parser.add_argument("--deny", action="store_true", help="answer no to approvals")
    args = parser.parse_args(argv)
    if args.command == "check":
        return check(args.org)
    return run(args.org, args.invoices, args.budget, not args.deny)


if __name__ == "__main__":
    sys.exit(main())

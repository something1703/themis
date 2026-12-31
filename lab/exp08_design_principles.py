"""Experiment 8: software design principles, shown on one Themis problem.

Problem: an expense report must add up the invoices, ignoring duplicates.
Run from the repository root:  python lab/exp08_design_principles.py
"""

import ast
from pathlib import Path

INVOICES = [("INV-101", 18500), ("INV-102", 4200), ("INV-103", 7300), ("INV-102", 4200)]
PACKAGE = Path(__file__).resolve().parent.parent / "themis"


# ---------- 1. Function-oriented design: data is passed between functions ----------

def remove_duplicates(invoices):
    return dict(invoices)


def total_amount(unique):
    return sum(unique.values())


def function_oriented():
    unique = remove_duplicates(INVOICES)
    print("Total =", total_amount(unique))


# ---------- 2. Object-oriented design: data and behaviour live together ----------

class ExpenseReport:
    def __init__(self):
        self._invoices = {}
        self._duplicates = []

    def add(self, number, amount):
        if number in self._invoices:
            self._duplicates.append(number)
        else:
            self._invoices[number] = amount

    def total(self):
        return sum(self._invoices.values())

    def duplicates(self):
        return list(self._duplicates)


def object_oriented():
    report = ExpenseReport()
    for number, amount in INVOICES:
        report.add(number, amount)
    print("Total =", report.total())
    print("Duplicates =", report.duplicates())


# ---------- 3. Top-down design: write the main step first, then refine it ----------

def run_task():
    draft = produce()
    return "accepted" if verify(draft) else "sent back"


def produce():
    return {"total": sum(amount for _, amount in INVOICES)}


def verify(draft):
    return draft["total"] == total_amount(remove_duplicates(INVOICES))


# ---------- 4. Bottom-up design: build small parts first, then combine them ----------

class Check:
    def __init__(self, name, test):
        self.name, self.test = name, test

    def passes(self, draft):
        return self.test(draft)


class Gate:
    """Assembled from finished Check objects."""

    def __init__(self, checks):
        self.checks = checks

    def failures(self, draft):
        return [c.name for c in self.checks if not c.passes(draft)]


def bottom_up():
    gate = Gate([Check("has_total", lambda d: "total" in d),
                 Check("reconciles", verify)])
    print("Draft 34200 fails:", gate.failures({"total": 34200}))
    print("Draft 30000 fails:", gate.failures({"total": 30000}))


# ---------- 5. Coupling and cohesion, measured on the real themis package ----------

def imports_of(tree):
    return {n.module for n in ast.walk(tree)
            if isinstance(n, ast.ImportFrom) and n.level == 1 and n.module}


def method_groups(cls):
    """LCOM4: groups of methods linked by a shared attribute or by a call."""
    methods = [m for m in cls.body if isinstance(m, ast.FunctionDef)
               and not m.name.startswith("__") and not m.decorator_list]
    uses = [{m.name} | {n.attr for n in ast.walk(m) if isinstance(n, ast.Attribute)
                        and isinstance(n.value, ast.Name) and n.value.id == "self"}
            for m in methods]
    groups = []
    for names in uses:
        linked = [g for g in groups if g & names]
        groups = [g for g in groups if not g & names] + [names.union(*linked)]
    return len(groups)


def coupling_and_cohesion():
    trees = {p.stem: ast.parse(p.read_text()) for p in sorted(PACKAGE.glob("*.py"))
             if p.stem != "__init__"}
    depends = {name: imports_of(tree) for name, tree in trees.items()}
    print(f"{'Module':<12}{'Uses':>5}{'Used by':>9}{'Instability':>13}")
    for name, out in depends.items():
        used_by = sum(name in other for other in depends.values())
        total = len(out) + used_by
        print(f"{name:<12}{len(out):>5}{used_by:>9}{len(out) / total if total else 0:>13.2f}")
    print()
    print(f"{'Class':<18}{'LCOM4':>6}")
    for module in ("engine", "ledger", "router", "approvals"):
        for node in trees[module].body:
            if isinstance(node, ast.ClassDef) and method_groups(node):
                print(f"{node.name:<18}{method_groups(node):>6}")


def main():
    for title, demo in (("Function-oriented design", function_oriented),
                        ("Object-oriented design", object_oriented),
                        ("Top-down design", lambda: print("Task was", run_task())),
                        ("Bottom-up design", bottom_up),
                        ("Coupling and cohesion", coupling_and_cohesion)):
        print(f"--- {title} ---")
        demo()
        print()


if __name__ == "__main__":
    main()

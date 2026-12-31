"""Workers. SimulatedWorker stands in for a language model so runs repeat exactly."""

from .model import Artefact


class SimulatedWorker:
    """The small tier adds up every invoice; stronger tiers spot duplicates."""

    WEAK_TIERS = ("small",)

    def produce(self, task, tier):
        invoices = task.inputs["invoices"]
        numbers = [i["number"] for i in invoices]
        if tier.name in self.WEAK_TIERS:
            content = {"total": sum(i["amount"] for i in invoices), "duplicates": []}
        else:
            unique = {i["number"]: i["amount"] for i in invoices}
            duplicates = sorted({n for n in numbers if numbers.count(n) > 1})
            content = {"total": sum(unique.values()), "duplicates": duplicates}
        return Artefact(task.id, task.kind, content, tier.name)

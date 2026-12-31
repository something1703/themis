"""Budget-aware model routing."""


class Router:
    def __init__(self, tiers):
        self.tiers = tuple(tiers)

    def expected_cost(self, start):
        """Expected cost of trying tiers in order from `start` until one passes."""
        total, reach = 0.0, 1.0
        for tier in self.tiers[start:]:
            total = total + reach * tier.cost
            reach = reach * (1 - tier.pass_rate)
        return total

    def start_tier(self):
        """The starting point with the lowest expected cost."""
        return min(range(len(self.tiers)), key=self.expected_cost)

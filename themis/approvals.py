"""Human approval of consequential (tier-3) actions."""


class ApprovalDesk:
    def __init__(self, org, decide):
        self.org = org
        self.decide = decide      # callable(task, artefact) -> bool, a person's answer

    def risk_of(self, action):
        return self.org.risk.get(action, 3)      # an unknown action is treated as risky

    def allows(self, task, artefact):
        """Return (allowed, who decided)."""
        if self.risk_of(task.action) < 3:
            return True, "policy"
        return self.decide(task, artefact), self.org.approvers[3]

"""Append-only decision ledger. Each entry is chained to the one before it."""

import hashlib
import json


class DecisionLedger:
    GENESIS = "0" * 64

    def __init__(self):
        self._entries = []

    def append(self, event, **details):
        previous = self._entries[-1]["hash"] if self._entries else self.GENESIS
        body = {"seq": len(self._entries) + 1, "event": event,
                "details": details, "previous": previous}
        self._entries.append({**body, "hash": self._digest(body)})

    def entries(self):
        return tuple(self._entries)

    def is_intact(self):
        previous = self.GENESIS
        for entry in self._entries:
            body = {k: v for k, v in entry.items() if k != "hash"}
            if body["previous"] != previous or self._digest(body) != entry["hash"]:
                return False
            previous = entry["hash"]
        return True

    @staticmethod
    def _digest(body):
        return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()

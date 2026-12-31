"""Organisation Definition Language: load a YAML file and compile it safely."""

import yaml

from .model import Link, LinkType, ModelTier, Organisation, Role


class CompileError(Exception):
    """Raised with every problem found, so all can be fixed in one pass."""

    def __init__(self, problems):
        super().__init__("; ".join(problems))
        self.problems = problems


def parse(text):
    raw = yaml.safe_load(text)
    roles = {
        name: Role(name, r.get("mandate", ""), tuple(r.get("produces", ())),
                   r.get("human", False))
        for name, r in raw["roles"].items()
    }
    links = tuple(Link(k["from"], k["to"], LinkType(k["type"])) for k in raw["links"])
    tiers = tuple(ModelTier(**t) for t in raw["tiers"])
    limits = raw.get("limits", {})
    return Organisation(raw["org"], roles, links, tiers, raw["risk"],
                        raw["approvers"], **limits)


def undefined_roles(org):
    used = {r for k in org.links for r in (k.source, k.target)}
    used |= set(org.approvers.values())
    return [f"undefined role: {name}" for name in sorted(used - set(org.roles))]


def authority_cycles(org):
    edges = {}
    for k in org.links:
        if k.type in (LinkType.DELEGATE, LinkType.VERIFY_REJECT):
            edges.setdefault(k.source, []).append(k.target)

    def reaches_itself(start):
        stack, seen = list(edges.get(start, [])), set()
        while stack:
            node = stack.pop()
            if node == start:
                return True
            if node not in seen:
                seen.add(node)
                stack.extend(edges.get(node, []))
        return False

    return [f"authority cycle through: {n}" for n in sorted(edges) if reaches_itself(n)]


def too_many_reports(org):
    counts = {}
    for k in org.links:
        if k.type is LinkType.DELEGATE:
            counts[k.source] = counts.get(k.source, 0) + 1
    return [f"{name} has {n} direct reports, limit is {org.max_reports}"
            for name, n in sorted(counts.items()) if n > org.max_reports]


def missing_human_approver(org):
    if 3 not in org.risk.values():
        return []
    approver = org.roles.get(org.approvers.get(3))
    if approver is None or not approver.human:
        return ["tier-3 actions need a human approver"]
    return []


RULES = (undefined_roles, authority_cycles, too_many_reports, missing_human_approver)


def compile_org(text):
    org = parse(text)
    problems = [p for rule in RULES for p in rule(org)]
    if problems:
        raise CompileError(problems)
    return org

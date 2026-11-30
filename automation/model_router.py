"""Validate and select an explicitly configured model and effort."""
import re
from dataclasses import dataclass

CATEGORIES = (
    "routine", "documentation", "routine_coding", "complex_engineering",
    "architecture_validation", "advanced_research",
)
EFFORTS = ("low", "medium", "high", "xhigh", "max", "ultra")


@dataclass(frozen=True)
class Route:
    model: str
    effort: str


def load_routes(raw):
    if not isinstance(raw, dict) or set(raw) != set(CATEGORIES):
        raise ValueError("invalid route categories")
    routes = {}
    for category, entry in raw.items():
        if not isinstance(entry, dict) or set(entry) != {"model", "effort"}:
            raise ValueError("invalid route fields")
        model, effort = entry["model"], entry["effort"]
        if not isinstance(model, str) or not re.fullmatch(r"gpt-[a-z0-9.-]{1,48}", model):
            raise ValueError("invalid OpenAI model identifier")
        if effort not in EFFORTS:
            raise ValueError("invalid reasoning effort")
        routes[category] = Route(model, effort)
    return routes


def select_route(routes, category, escalate_to=None):
    primary = routes[category]
    if escalate_to is None:
        return primary
    target = routes[escalate_to]
    if (CATEGORIES.index(escalate_to) <= CATEGORIES.index(category)
            or target == primary):
        raise ValueError("escalation must explicitly select a different higher category")
    return target

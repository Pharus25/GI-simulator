"""Look up existing request/result state by English character key or numeric ID."""
from gi_simulator.catalog.references import normalize_character_mapping, resolve_character_id


def get_character_state(context, character: str | int):
    """Return the existing mutable state; raise KeyError if it is not initialized."""
    return normalize_character_mapping(context.character_states)[resolve_character_id(character)]


def get_equipment_state(context, character: str | int):
    """Return the existing equipment state from an ActionRequest or ActionResult."""
    return normalize_character_mapping(context.equipment_states)[resolve_character_id(character)]


def get_health_state(context, character: str | int):
    """Return the existing health state from an ActionRequest or ActionResult."""
    return normalize_character_mapping(context.health_states)[resolve_character_id(character)]


def get_character_report(result, character: str | int):
    """Return this action's report; raise KeyError if the action produced none."""
    return normalize_character_mapping(result.character_reports)[resolve_character_id(character)]

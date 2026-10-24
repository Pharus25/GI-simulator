"""Handwritten character skills: damage components and full actions."""
from gi_simulator.models.actions import ActionEffects, ActionRequest
from . import escoffier

__all__ = ['escoffier']

CHARACTER_SKILLS = {'escoffier': escoffier}


def resolve_action(request: ActionRequest) -> ActionEffects:
    try:
        module = CHARACTER_SKILLS[request.action.character_key]
    except KeyError as exc:
        raise ValueError(f'Unsupported action character: {request.action.character_key}') from exc
    return module.build_effects(request)

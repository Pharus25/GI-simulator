"""Handwritten character skills: damage components and full actions."""
from gi_simulator.models.actions import ActionEffects, ActionRequest
from . import escoffier
from gi_simulator.models.skill import Skill

__all__ = ['escoffier']

CHARACTER_SKILLS = {'escoffier': escoffier}


def resolve_action(request: ActionRequest) -> ActionEffects:
    from .escoffier_constellations import prepare_constellations

    if isinstance(request.action, Skill):
        effects = ActionEffects(damages=[request.action])
    else:
        try:
            module = CHARACTER_SKILLS[request.action.character_key]
        except KeyError as exc:
            raise ValueError(f'Unsupported action character: {request.action.character_key}') from exc
        effects = module.build_effects(request)
    prepare_constellations(request, effects)
    return effects


def resolve_damage_skill(skill, character, constellation):
    if skill.source is None:
        return skill
    module = CHARACTER_SKILLS.get(skill.source.character_key)
    if module is None:
        return skill
    return module.resolve_constellation_skill(skill, character, constellation)


def constellation_additive_damage(request, skill, report):
    from .escoffier_constellations import c2_additive_damage
    return c2_additive_damage(request, skill, report)

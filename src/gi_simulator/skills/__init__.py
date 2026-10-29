"""Handwritten character skills: damage components and full actions."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gi_simulator.models.actions import ActionEffects, ActionRequest

__all__ = ['escoffier', 'skirk', 'furina', 'vodyanitsa']


def __getattr__(name):
    if name != 'CHARACTER_SKILLS':
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from . import escoffier, skirk, furina, vodyanitsa
    registry = {'escoffier': escoffier, 'skirk': skirk, 'furina': furina, 'vodyanitsa': vodyanitsa}
    globals()[name] = registry
    return registry


def character_skills():
    # Preserve the shared registry used by data validation and action dispatch.
    from gi_simulator.skills import CHARACTER_SKILLS
    return CHARACTER_SKILLS


def resolve_action(request: ActionRequest) -> ActionEffects:
    from gi_simulator.models.actions import ActionEffects
    from gi_simulator.models.skill import Skill
    from .escoffier.constellations import prepare_constellations

    if isinstance(request.action, Skill):
        effects = ActionEffects(damages=[request.action])
    else:
        try:
            module = character_skills()[request.action.character_key]
        except KeyError as exc:
            raise ValueError(f'Unsupported action character: {request.action.character_key}') from exc
        effects = module.build_effects(request)
    prepare_constellations(request, effects)
    return effects


def resolve_damage_skill(skill, character, constellation):
    if skill.source is None:
        return skill
    module = character_skills().get(skill.source.character_key)
    if module is None:
        return skill
    return module.resolve_constellation_skill(skill, character, constellation)


def constellation_additive_damage(request, skill, report):
    from .escoffier.constellations import c2_additive_damage
    return c2_additive_damage(request, skill, report)


def team_skill_bonus(request):
    from . import skirk
    elements = {m.character.element.name for m in request.party}
    return int(any(m.character.id == skirk.CHARACTER_ID for m in request.party)
               and elements == {'CRYO', 'HYDRO'})


def apply_party_talent_bonus(request):
    """Tagged single hits need party resolution here; role actions resolve it locally.

    Never rewrite SkillAction.level: periodic effects must retain the caller's base
    level, otherwise each follow-up would add the utility talent again.
    """
    from gi_simulator.models.skill import Skill
    action = request.action
    if not isinstance(action, Skill) or not action.source or action.source.level_mode != 'base':
        return
    module = character_skills().get(action.source.character_key)
    rule = module._DAMAGE_COMPONENTS.get(action.source.key) if module else None
    if rule and rule[0] == 'combat2' and team_skill_bonus(request):
        request.action = action.model_copy(deep=True)
        request.action.source.level = min(15, action.source.level + 1)


def effective_talent_level(skill, character, override=None):
    from gi_simulator.models.constellations import constellation_level
    source = skill.source
    if source is None or source.character_id != character.id:
        return None
    module = character_skills().get(source.character_key)
    rule = module._DAMAGE_COMPONENTS.get(source.key) if module else None
    if rule is None:
        return None
    return module.talent_level(rule[0], source.level, constellation_level(character, override), source.level_mode)


def collect_character_buffs(request, index):
    from .furina import state as furina_state
    from .vodyanitsa import state as vodyanitsa_state
    providers = {'furina': furina_state.buffs, 'vodyanitsa': vodyanitsa_state.buffs}
    return [buff for provider in providers.values() for buff in provider(request, index)]

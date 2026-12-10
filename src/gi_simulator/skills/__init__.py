"""Handwritten character skills: damage components and full actions."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gi_simulator.models.actions import ActionEffects, ActionRequest

def resolve_action(request: ActionRequest) -> ActionEffects:
    from gi_simulator.models.actions import ActionEffects
    from gi_simulator.models.skill import Skill
    from .runtime import dispatch_party_hook

    if isinstance(request.action, Skill):
        effects = ActionEffects(damages=[request.action])
    else:
        try:
            from gi_simulator.extensions.registry import character_registration
            registration = character_registration(request.action.character_key)
        except (KeyError, ValueError) as exc:
            raise ValueError(f'Unsupported action character: {request.action.character_key}') from exc
        effects = _build_with_collision(registration, request)
    dispatch_party_hook(request, 'prepare_action', effects)
    return effects


def _build_with_collision(registration, request: ActionRequest) -> ActionEffects:
    """``low_plunge[collision=1]``：先按碰撞键生成下坠期间伤害，再生成下落本身，碰撞段排在最前（见 skills/plunge.py）。

    角色机制只看到去掉 ``collision`` 后的动作；碰撞那次只取伤害，其余效果以下落本身为准。"""
    from .plunge import split_collision

    original = request.action
    action, collision = split_collision(original)
    if collision is None and action is original:
        return registration.build_action(request)
    try:
        extra = []
        if collision is not None:
            request.action = action.model_copy(update={'key': collision, 'params': {}})
            extra = registration.build_action(request).damages
        request.action = action
        effects = registration.build_action(request)
    finally:
        request.action = original
    effects.damages[:0] = extra
    return effects


def resolve_damage_skill(skill, character, constellation):
    if skill.source is None:
        return skill
    from gi_simulator.extensions.registry import characters
    registration = characters().get(skill.source.character_key)
    definition = registration.definition() if registration else None
    return definition.resolve_skill(skill, character, constellation) if definition else skill


def team_skill_bonus(request):
    from .runtime import collect_party_values
    return sum(collect_party_values(request, 'skill_level_bonuses'))


def team_normal_bonus(request):
    """Party-wide Normal Attack level bonus (e.g. 达达利亚「诸武精通」)."""
    from .runtime import collect_party_values
    return sum(collect_party_values(request, 'normal_level_bonuses'))


def apply_party_talent_bonus(request):
    """Tagged single hits need party resolution here; role actions resolve it locally.

    Never rewrite SkillAction.level: periodic effects must retain the caller's base
    level, otherwise each follow-up would add the utility talent again.
    """
    from gi_simulator.models.skill import Skill
    action = request.action
    if not isinstance(action, Skill) or not action.source or action.source.level_mode != 'base':
        return
    from gi_simulator.extensions.registry import characters
    registration = characters().get(action.source.character_key)
    definition = registration.definition() if registration else None
    rule = definition.components.get(action.source.key) if definition else None
    bonus = (team_skill_bonus(request) if rule and rule.combat == 'combat2'
             else team_normal_bonus(request) if rule and rule.combat == 'combat1' else 0)
    if bonus:
        request.action = action.model_copy(deep=True)
        request.action.source.level = min(15, action.source.level + bonus)


def effective_talent_level(skill, character, override=None):
    source = skill.source
    if source is None:
        return None
    from gi_simulator.extensions.registry import characters
    registration = characters().get(source.character_key)
    definition = registration.definition() if registration else None
    return definition.effective_level(skill, character, override) if definition else None


def collect_character_buffs(request, index):
    """Conditional buffs for one member from party role hooks and party-facing equipment."""
    from .runtime import collect_party_values
    from gi_simulator.equipment.runtime import collect_party_equipment_buffs
    from gi_simulator.engine.resonance import party_buffs
    return [*collect_party_values(request, 'buffs', index), *collect_party_equipment_buffs(request, index),
            *party_buffs(request, index)]

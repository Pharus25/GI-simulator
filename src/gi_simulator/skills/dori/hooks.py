"""多莉：引擎阶段钩子。"""
from enka.enums.gi import Element
from gi_simulator.models.constellations import constellation_level
from .definition import C6_NAME, CHARACTER_ID
from .mechanics import BURST_HEAL_NAME, INFUSION_DAMAGE_TYPES, record_rule, state_of


def before_hit(request, resolution, context, effects):
    """六命：施放战技后 3 秒内，多莉的普攻/重击/下落攻击获得雷元素附魔（可被更高优先级附魔覆盖）。"""
    skill = resolution.skill
    if skill.source is None or skill.source.character_id != CHARACTER_ID:
        return
    _, member = next(
        ((i, m) for i, m in enumerate(request.party) if m.character.id == CHARACTER_ID),
        (None, None),
    )
    if member is None or constellation_level(member.character, member.constellation) < 6:
        return
    state = state_of(request)
    if not state.c6_infusion:
        return
    if (
        skill.damage_type in INFUSION_DAMAGE_TYPES
        and skill.element == Element.NONE
        and skill.reaction_damage is None
    ):
        resolution.skill = skill.model_copy(update={"element": Element.ELECTRO})
        record_rule("c6", True, f"{C6_NAME}：武器雷元素附魔")


def modify_healing(request, phase, healing, index, effects):
    """爆发持续治疗：使用实时生命上限与施放时快照的治疗加成。"""
    caster = request.party[request.caster_index]
    if caster.character.id != CHARACTER_ID or healing.name != BURST_HEAL_NAME:
        return
    state = state_of(request)
    if state.burst_snap_heal_bonus is None:
        return
    snap_bonus = state.burst_snap_heal_bonus
    base = healing.scaling_stat_value * healing.multiplier + healing.flat
    healing.healing_bonus = snap_bonus
    healing.amount = base * max(0.0, 1.0 + snap_bonus + healing.incoming_healing_bonus)


HOOK_ORDER = {"before_hit": 8}


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks

    return CharacterHooks(
        order=HOOK_ORDER,
        before_hit=before_hit,
        modify_healing=modify_healing,
    )

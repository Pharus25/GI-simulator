"""星鹫赤羽：扩散后的攻击力与按队伍异元素人数的重击、爆发增伤；返回描述，不修改调用方状态。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, KEY, ATTACK_DURATION, SWIRL_REACTIONS, ATTACK_KEY


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).attack_active:
        return []
    meta, _, _, values = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·攻击力', attack_percent=values[0]), SOURCE, 'attack',
                      owner_id=context.character.id)]


def other_elements(context, request):
    return sum(m.character.element != context.character.element for m in request.party)


def damage_buffs(context, request, skill, hit_context):
    count = other_elements(context, request)
    if not count or skill.damage_type not in ('charged', 'burst'):
        return []
    meta, _, _, (_, charged_one, charged_two, burst_one, burst_two) = resolve_weapon_properties(context.weapon)
    two = count >= 2
    bonus = (charged_two if two else charged_one) if skill.damage_type == 'charged' else (burst_two if two else burst_one)
    return [collected(Buff(name=f'{meta["name"]}·{"重击" if skill.damage_type == "charged" else "元素爆发"}增伤',
                           damage_bonus=bonus, damage_types=[skill.damage_type]), SOURCE, 'damage',
                      owner_id=context.character.id)]


def activate_attack(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.source_id != identity or event.reaction.value not in SWIRL_REACTIONS:
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'attack', owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()
    explain(SOURCE, 'attack', owner_id=identity, reaction=event.reaction.value, duration=ATTACK_DURATION)
    state = context.state.effect(SOURCE).model_copy(update={'attack_active': True})
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state)],
        state_events=[StateEvent(source_id=identity, key=ATTACK_KEY, operation='refresh', duration=ATTACK_DURATION)])


def expire_in_place(state, key):
    if key != ATTACK_KEY:
        raise ValueError(f"Unknown Astral Vulture's Crimson Plumage window: {key}")
    state.attack_active = False


def expire_astral_vulture(request, source_id, *, explanation=None):
    """显式接口：攻击力提高的十二秒结束；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError("Astral Vulture's Crimson Plumage expiry requires its equipped holder")
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, ATTACK_KEY)
        explain(SOURCE, 'expiry', owner_id=source_id, state_after=state.model_dump())
        return updated


class AstralVulturesCrimsonPlumage(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def hit_buffs(self, context, request, skill, hit_context):
        return damage_buffs(context, request, skill, hit_context)

    def on_event(self, context, request, event):
        return activate_attack(context, request, event)

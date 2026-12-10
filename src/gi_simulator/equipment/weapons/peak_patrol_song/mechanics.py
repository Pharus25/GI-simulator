"""岩峰巡歌：普攻或下落命中叠加荣花之歌，两层时按防御力为全队提供元素伤害加成；返回描述，不修改调用方状态。

队伍加成在触发时按装备者当时的防御力（含本次新增的层数）确定，多名装备者按互斥组取最强（gcsim 为同名效果覆盖）。
"""
from enka.enums.gi import FightPropType
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.stats import fight_value
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, effect_origin
from ..builds import resolve_weapon_properties
from .definition import SOURCE, DURATION, TEAM_DURATION, INTERVAL, MAX_STACKS

STACK_KEY = 'peakpatrolsong.stacks'
ICD_KEY = 'peakpatrolsong.icd'


def collect_passive_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return []
    meta, _, _, (defense, bonus, _, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·荣花之歌', defense_percent=defense * stacks,
                           all_elemental_damage_bonus=bonus * stacks), SOURCE, 'stacks', owner_id=context.character.id)]


def gain_stack(context, request, skill, result, hit_context):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not hit_context.hit or skill.damage_type not in ('normal', 'plunge') or not state.ready:
        return EquipmentEffects()
    meta, _, _, (defense, _, per_1000, cap) = resolve_weapon_properties(context.weapon)
    stacks = min(MAX_STACKS, state.stacks + 1)
    new = state.model_copy(update={'stacks': stacks, 'ready': False})
    explain(SOURCE, 'stacks', owner_id=identity, stacks=stacks)
    effects = EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=[
        StateEvent(source_id=identity, key=STACK_KEY, operation='refresh', duration=DURATION),
        StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL)])
    if stacks == MAX_STACKS:
        index = next(i for i, m in enumerate(request.party) if m.character.id == identity)
        base = fight_value(context.character, FightPropType.FIGHT_PROP_BASE_DEFENSE)
        total = resolve_member_stats(request, index)['defense'] + (stacks - state.stacks) * defense / 100 * base
        bonus = min(cap, per_1000 * total / 1000)
        explain(SOURCE, 'team', owner_id=identity, bonus=bonus, defense=total)
        origin = effect_origin(SOURCE, 'team', identity)
        effects.applied_effects = [AppliedEffect(
            effect_id='peakpatrolsong.team', exclusive_group='peakpatrolsong.team', strength=bonus, source_id=identity,
            target='member', target_index=i, duration=TEAM_DURATION, origin=origin,
            buff=collected(Buff(name=f'{meta["name"]}·队伍', all_elemental_damage_bonus=bonus), SOURCE, 'team',
                           owner_id=identity)) for i in range(len(request.party))]
    return effects


def expire_in_place(state, key):
    if key == STACK_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Peak Patrol Song window: {key}')


class PeakPatrolSong(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)

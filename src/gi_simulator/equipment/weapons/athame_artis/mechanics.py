"""黑蚀：元素爆发暴击伤害与白昼之刃自身/队友攻击力加成；返回描述，不修改调用方状态。"""
from gi_simulator.catalog.affiliations import secret_rite
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, effect_origin
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (BUFF_NAME, KEY, RITE_MULTIPLIER, SELF_DURATION, SOURCE,
                         TEAM_DURATION, WINDOW_KEY)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (_, self_atk, _) = resolve_weapon_properties(context.weapon)
    multiplier = RITE_MULTIPLIER if state.rite else 1.0
    return [collected(Buff(name=f'{meta["name"]}·{BUFF_NAME}', attack_percent=self_atk * multiplier),
                      SOURCE, 'self_attack', owner_id=context.character.id)]


def burst_crit_damage(context, request, skill, hit_context):
    if skill.damage_type != 'burst':
        return []
    meta, _, _, (burst_cd, _, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·元素爆发暴击伤害', crit_damage=burst_cd, damage_types=['burst']),
                      SOURCE, 'burst_crit_damage', owner_id=context.character.id)]


def team_buff_effect(party, holder_id, weapon, target_index, *, duration=TEAM_DURATION):
    meta, _, _, (_, _, party_atk) = resolve_weapon_properties(weapon)
    atk = party_atk * (RITE_MULTIPLIER if secret_rite(party) else 1.0)
    origin = effect_origin(SOURCE, 'party_attack', holder_id)
    return AppliedEffect(
        effect_id='athameartis.party_attack',
        exclusive_group='athameartis.party_attack',
        strength=atk,
        source_id=holder_id,
        target='member',
        target_index=target_index,
        duration=duration,
        origin=origin,
        buff=collected(Buff(name=f'{meta["name"]}·{BUFF_NAME}·队友', attack_percent=atk),
                       SOURCE, 'party_attack', owner_id=holder_id),
    )


def trigger_blade(context, request, skill, result, hit_context):
    if skill.damage_type != 'burst' or not hit_context.hit:
        return EquipmentEffects()
    identity = context.character.id
    rite = secret_rite(request.party)
    state = context.state.effect(SOURCE)
    was_active = state.active
    new_state = state.model_copy(update={'active': True, 'rite': rite})
    explain(SOURCE, 'self_attack', owner_id=identity, duration=SELF_DURATION, rite=rite)
    applied = []
    if not was_active and request.party[request.active_index].character.id != identity:
        explain(SOURCE, 'party_attack', owner_id=identity,
                target_id=request.party[request.active_index].character.id,
                duration=TEAM_DURATION, rite=rite)
        applied.append(team_buff_effect(request.party, identity, context.weapon, request.active_index,
                                        duration=TEAM_DURATION))
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=SELF_DURATION)],
        applied_effects=applied,
    )


def expire_in_place(state, key):
    if key != WINDOW_KEY:
        raise ValueError(f'Unknown Athame Artis window: {key}')
    state.active = False
    state.rite = False


def expire_athame_artis(request, source_id, *, explanation=None):
    """显式接口：三秒「白昼之刃」自身攻击力加成结束；返回新请求。"""
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, WINDOW_KEY),
                               label='Athame Artis', explanation=explanation)


class AthameArtis(EquipmentEffect):
    """只实现需要的阶段：collect_buffs / hit_buffs 是只读查询，触发放在 on_hit。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def hit_buffs(self, context, request, skill, hit_context):
        return burst_crit_damage(context, request, skill, hit_context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_blade(context, request, skill, result, hit_context)

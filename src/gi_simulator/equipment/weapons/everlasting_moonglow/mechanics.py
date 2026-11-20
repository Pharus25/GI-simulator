"""不灭月华：治疗加成、普攻按生命值上限追加伤害、施放爆发后普攻回能；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.trace import BuffUsage
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, HitModifier, StateChange
from ...explanation import explain, collected, effect_origin
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, PASSIVE_NAME, WINDOW_DURATION, ENERGY, ENERGY_INTERVAL, WINDOW_KEY, ICD_KEY


def holder_index(context, request):
    return next(i for i, m in enumerate(request.party) if m.character.id == context.character.id)


def collect_passive_buffs(context):
    meta, _, _, (healing, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], healing_bonus=healing), SOURCE, 'healing_bonus',
                      owner_id=context.character.id)]


def normal_hit(context, request, skill, hit_context):
    """装备者的普通攻击：追加生命值上限比例的基础伤害（命中时的生命值上限，gcsim 同）。"""
    from gi_simulator.engine.member_stats import resolve_member_stats
    index = holder_index(context, request)
    if request.caster_index != index or skill.damage_type != 'normal' or not hit_context.hit:
        return None
    _, _, _, (_, ratio) = resolve_weapon_properties(context.weapon)
    addition = ratio / 100 * resolve_member_stats(request, index)['hp']
    identity = context.character.id
    explain(SOURCE, 'normal_damage', owner_id=identity, addition=addition)
    usage = BuffUsage(name=f'不灭月华·{PASSIVE_NAME}', origin=effect_origin(SOURCE, 'normal_damage', identity),
                      recipient_id=identity, values={'additive_base_damage': addition}, category='modifier')
    return HitModifier(additive_base_damage=addition, usages=[usage])


def open_window(context, request):
    if cast_kind(request) != 'burst' or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'window', owner_id=identity, duration=WINDOW_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'window': True}))],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=WINDOW_DURATION)])


def restore_energy(context, request, skill, result, hit_context):
    state = context.state.effect(SOURCE)
    identity = context.character.id
    if skill.damage_type != 'normal' or not hit_context.hit or not state.window or not state.ready:
        return EquipmentEffects()
    explain(SOURCE, 'energy', owner_id=identity, energy=ENERGY)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'ready': False}))],
        state_events=[StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ENERGY_INTERVAL)],
        energy_events=[EnergyEvent(kind='direct_energy', source_id=identity, target_id=identity, amount=ENERGY,
                                   reason=f'不灭月华·{PASSIVE_NAME}')])


def expire_in_place(state, key):
    if key == WINDOW_KEY:
        state.window = False
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Everlasting Moonglow window: {key}')


def expire_moonglow(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'window'（十二秒结束）或 'icd'（回能间隔结束）；返回新请求。"""
    key = f'{KEY}.{window}'
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
                               label='Everlasting Moonglow', explanation=explanation, window=window)


class EverlastingMoonglow(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_hit(self, context, request, skill, hit_context):
        return normal_hit(context, request, skill, hit_context)

    def on_cast(self, context, request):
        return open_window(context, request)

    def on_hit(self, context, request, skill, result, hit_context):
        return restore_energy(context, request, skill, result, hit_context)

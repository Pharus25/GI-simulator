"""有乐御簾切：普攻 / 战技增伤与防御力，场上角色造成岩元素伤害后增伤翻倍；返回描述，不修改调用方状态。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, BOOST_DURATION, BOOST_MULTIPLIER, BOOST_KEY


def collect_passive_buffs(context):
    meta, _, _, (normal, skill, defense) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    boosted = context.state.effect(SOURCE).boosted
    factor = BOOST_MULTIPLIER if boosted else 1
    name = f'{meta["name"]}·强化' if boosted else meta['name']
    return [collected(Buff(name=meta['name'], defense_percent=defense), SOURCE, 'passive', owner_id=identity),
            collected(Buff(name=name, damage_bonus=normal * factor, damage_types=['normal']), SOURCE, 'passive',
                      owner_id=identity),
            collected(Buff(name=name, damage_bonus=skill * factor, damage_types=['skill']), SOURCE, 'passive',
                      owner_id=identity)]


def observe_geo_damage(context, request, event):
    """队伍中的当前场上角色造成岩元素伤害：开启或刷新 15 秒强化。"""
    if event.skill.element != Element.GEO:
        return EquipmentEffects()
    identity = context.character.id
    if event.source_id != event.active_id:
        explain(SOURCE, 'boost', owner_id=identity, triggered=False, reason='attacker_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'boost', owner_id=identity, attacker=event.source_id, duration=BOOST_DURATION)
    return EquipmentEffects(
        state_changes=[] if state.boosted else [
            StateChange(identity, SOURCE, state.model_copy(update={'boosted': True}))],
        state_events=[StateEvent(source_id=identity, key=BOOST_KEY, operation='refresh', duration=BOOST_DURATION)])


def expire_in_place(state, key):
    if key != BOOST_KEY:
        raise ValueError(f'Unknown Uraku Misugiri window: {key}')
    state.boosted = False


def expire_uraku_misugiri(request, source_id, *, explanation=None):
    """显式接口：强化结束；返回新请求。"""
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BOOST_KEY),
                               label='Uraku Misugiri', explanation=explanation, window='boost')


class UrakuMisugiri(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_party_damage(self, context, request, event):
        return observe_geo_damage(context, request, event)

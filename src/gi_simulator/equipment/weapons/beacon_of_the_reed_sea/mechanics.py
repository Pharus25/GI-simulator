"""苇海信标：战技命中与受伤各提供 8 秒攻击力（前后台均可），无护盾时提高生命值上限。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, PASSIVE_NAME, BUFF_DURATION, SKILL_WINDOW_KEY, DAMAGED_WINDOW_KEY


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    meta, _, _, (skill_atk, damaged_atk, _) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = []
    if state.skill_active:
        buffs.append(collected(Buff(name=f'{meta["name"]}·战技', attack_percent=skill_atk),
                               SOURCE, 'skill_attack', owner_id=identity))
    if state.damaged_active:
        buffs.append(collected(Buff(name=f'{meta["name"]}·受击', attack_percent=damaged_atk),
                               SOURCE, 'damaged_attack', owner_id=identity))
    return buffs


def unshielded_hp_buffs(context, request, index):
    identity = context.character.id
    if request.party[index].character.id != identity:
        return []
    # 护盾只保护当前场上角色；装备者处于后台或 request.shielded 为 False 时不处于护盾庇护下（gcsim 同）。
    if request.shielded and request.active_index == index:
        observe(SOURCE, 'unshielded_hp', owner_id=identity, reason='holder_shielded')
        return []
    meta, _, _, (_, _, hp_percent) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', hp_percent=hp_percent),
                      SOURCE, 'unshielded_hp', owner_id=identity)]


def on_skill_hit(context, request, skill, result, hit_context):
    if skill.damage_type != 'skill' or not hit_context.hit:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'skill_attack', owner_id=identity, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'skill_active': True}))],
        state_events=[StateEvent(source_id=identity, key=SKILL_WINDOW_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def observe_damage_taken(context, request, events):
    identity = context.character.id
    if not any(e.reason == 'damage' and e.target_id == identity and e.after < e.before for e in events):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'damaged_attack', owner_id=identity, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'damaged_active': True}))],
        state_events=[StateEvent(source_id=identity, key=DAMAGED_WINDOW_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def expire_in_place(state, key):
    if key == SKILL_WINDOW_KEY:
        state.skill_active = False
    elif key == DAMAGED_WINDOW_KEY:
        state.damaged_active = False
    else:
        raise ValueError(f'Unknown Beacon of the Reed Sea window: {key}')


def expire_beacon(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'skill' 或 'damaged'；返回新请求。"""
    key = {'skill': SKILL_WINDOW_KEY, 'damaged': DAMAGED_WINDOW_KEY}.get(window, window)
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
                               label='Beacon of the Reed Sea', explanation=explanation, window=window)


class BeaconOfTheReedSea(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_buffs(self, context, request, index):
        return unshielded_hp_buffs(context, request, index)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_skill_hit(context, request, skill, result, hit_context)

    def on_health_events(self, context, request, events):
        return observe_damage_taken(context, request, events)

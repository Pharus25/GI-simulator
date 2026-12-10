"""狼的末路：常驻攻击力提升，命中低生命值敌人时全队攻击力提升；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.actions import AppliedEffect
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, InputChange, StateChange
from ...explanation import explain, collected, effect_origin
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, PASSIVE_NAME, BUFF_DURATION, COOLDOWN, COOLDOWN_KEY
from .models import WolfsGravestoneInputs


def collect_passive_buffs(context):
    meta, _, _, (attack, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], attack_percent=attack), SOURCE, 'attack',
                      owner_id=context.character.id)]


def party_attack_effects(context, request):
    meta, _, _, (_, party_atk) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    origin = effect_origin(SOURCE, 'party_attack', identity)
    return [
        AppliedEffect(
            effect_id='wolfsgravestone.party_attack',
            exclusive_group='wolfsgravestone.party_attack',
            strength=party_atk,
            source_id=identity,
            target='member',
            target_index=index,
            duration=BUFF_DURATION,
            buff=collected(Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=party_atk),
                           SOURCE, 'party_attack', owner_id=identity),
            origin=origin,
        )
        for index in range(len(request.party))
    ]


def trigger_party_buff(context, request, skill, result, hit_context):
    identity = context.character.id
    if not hit_context.hit:
        return EquipmentEffects()
    inputs = request.equipment_inputs.get(identity, {}).get(SOURCE)
    enemy_low_hp = bool(inputs and inputs.enemy_low_hp)
    if not enemy_low_hp:
        return EquipmentEffects()
    consumed = [InputChange(identity, SOURCE, WolfsGravestoneInputs(enemy_low_hp=False))]
    if context.off_field:
        explain(SOURCE, 'party_attack', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects(input_changes=consumed)
    state = context.state.effect(SOURCE)
    if not state.ready:
        explain(SOURCE, 'party_attack', owner_id=identity, triggered=False, reason='cooldown')
        return EquipmentEffects(input_changes=consumed)
    explain(SOURCE, 'party_attack', owner_id=identity, duration=BUFF_DURATION, cooldown=COOLDOWN)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'ready': False}))],
        input_changes=consumed,
        applied_effects=party_attack_effects(context, request),
        state_events=[StateEvent(source_id=identity, key=COOLDOWN_KEY, operation='refresh', duration=COOLDOWN)],
    )


def expire_in_place(state, key):
    if key != COOLDOWN_KEY:
        raise ValueError(f"Unknown Wolf's Gravestone window: {key}")
    state.ready = True


def expire_wolfs_gravestone(request, source_id, window='cooldown', *, explanation=None):
    """显式接口：三十秒触发冷却结束；返回新请求。"""
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, COOLDOWN_KEY),
                               label="Wolf's Gravestone", explanation=explanation, window=window)


class WolfsGravestone(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_party_buff(context, request, skill, result, hit_context)

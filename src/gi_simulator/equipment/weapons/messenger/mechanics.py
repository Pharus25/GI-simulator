"""信使：重击命中要害后冷却并造成必定暴击的物理伤害。"""
from enka.enums.gi import Element
from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models import Buff, Skill
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, InputChange
from ..builds import resolve_weapon_properties
from .definition import COOLDOWN, COOLDOWN_KEY, PASSIVE_NAME, SOURCE
from .models import MessengerInputs


def messenger_proc_damage(weapon):
    """一次信使飞矢传书物理伤害：100%～200% 攻击力，不属于普攻/重击/战技/爆发。"""
    meta, _, _, (damage_from_attack,) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=damage_from_attack, element=Element.NONE)


def _is_proc_skill(weapon, skill):
    if skill.reaction_damage is not None or skill.damage_type is not None:
        return False
    meta, _, _, _ = resolve_weapon_properties(weapon)
    return skill.name == f'{meta["name"]}·{PASSIVE_NAME}'


def trigger_messenger_proc(context, request, skill, result, hit_context):
    identity = context.character.id
    req_inputs = request.equipment_inputs.get(identity, {}).get(SOURCE)
    has_req_weakspot = isinstance(req_inputs, MessengerInputs) and req_inputs.weak_point_hit
    consumed = (
        [InputChange(identity, SOURCE, req_inputs.model_copy(update={'weak_point_hit': False}))]
        if has_req_weakspot
        else []
    )

    if not hit_context.hit:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='hit_missed')
        return EquipmentEffects(input_changes=consumed)
    if context.off_field:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects(input_changes=consumed)
    if skill.reaction_damage is not None or skill.damage_type != 'charged':
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='not_charged_attack')
        return EquipmentEffects(input_changes=consumed)

    hit_inp = equipment_input(hit_context, identity, SOURCE, hit=True)
    params = getattr(request.action, 'params', {})
    weak_point = params.get('weakspot', 0) == 1 or has_req_weakspot or bool(hit_inp and hit_inp.weak_point_hit)
    if not weak_point:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='not_weak_point')
        return EquipmentEffects(input_changes=consumed)

    ready = hit_inp.ready if (hit_inp is not None and hit_inp.ready is not None) else (
        req_inputs.ready if isinstance(req_inputs, MessengerInputs) else None
    )
    if ready is None:
        raise ValueError('Messenger requires explicit ready')
    if not ready:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return EquipmentEffects(input_changes=consumed)

    _, _, _, (damage_from_attack,) = resolve_weapon_properties(context.weapon)
    explain(SOURCE, 'proc', owner_id=identity, multiplier=damage_from_attack, cooldown=COOLDOWN)
    return EquipmentEffects(
        input_changes=consumed,
        state_events=[StateEvent(
            source_id=identity,
            key=COOLDOWN_KEY,
            operation='activate',
            duration=COOLDOWN,
        )],
    )


def hit_proc_crit_buff(context, request, skill, hit_context):
    if not _is_proc_skill(context.weapon, skill):
        return []
    meta, _, _, _ = resolve_weapon_properties(context.weapon)
    # 引擎在 damage._critical_results 中将暴击率上限封顶在 1.0（100%），
    # 因此仅对信使被动伤害附加 +100% 暴击率即可在期望和随机模式下确保必定暴击。
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}暴击', crit_rate=100.0),
        SOURCE, 'crit', owner_id=context.character.id,
    )]


class Messenger(EquipmentEffect):
    def hit_buffs(self, context, request, skill, hit_context):
        return hit_proc_crit_buff(context, request, skill, hit_context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_messenger_proc(context, request, skill, result, hit_context)

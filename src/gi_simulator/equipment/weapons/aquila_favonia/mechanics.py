"""风鹰剑：攻击力提升，装备者受到伤害时触发治疗与伤害；返回描述，不修改调用方状态。

显式接口只记录触发与冷却（``observe_damage_taken``），治疗与伤害用 ``trigger_effects`` 取得后由调用方结算；
按帧战斗由适配器在触发当帧结算（见 battle.py）。
"""
from enka.enums.gi import Element
from gi_simulator.models import Buff, Skill
from gi_simulator.models.actions import ActionEffects, HealingEffect
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, PASSIVE_NAME, COOLDOWN, COOLDOWN_KEY


def collect_passive_buffs(context):
    meta, _, _, (attack, _, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], attack_percent=attack), SOURCE, 'attack', owner_id=context.character.id)]


def observe_damage_taken(context, request, events):
    """装备者因受到伤害而扣血（``reason='damage'``）：不在冷却中时触发并进入 15 秒冷却。"""
    identity = context.character.id
    if not any(e.reason == 'damage' and e.target_id == identity and e.after < e.before for e in events):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        explain(SOURCE, 'trigger', owner_id=identity, triggered=False, reason='cooldown')
        return EquipmentEffects()
    explain(SOURCE, 'trigger', owner_id=identity, cooldown=COOLDOWN)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'ready': False}))],
        state_events=[StateEvent(source_id=identity, key=COOLDOWN_KEY, operation='activate', duration=COOLDOWN)])


def trigger_effects(weapon):
    """一次苏醒：(按装备者攻击力治疗当前场上角色的 ActionEffects, 物理伤害 Skill)，都以装备者为施放者结算。"""
    meta, _, _, (_, healing, damage) = resolve_weapon_properties(weapon)
    name = f'{meta["name"]}·{PASSIVE_NAME}'
    heal = ActionEffects(healings=[HealingEffect(scaling_owner='caster', target='active', healing=Healing(
        name=name, scaling_stat=ScalingStat.ATTACK, multiplier=healing))])
    return heal, Skill(name=name, multiplier=damage, element=Element.NONE)


def expire_in_place(state, key):
    if key != COOLDOWN_KEY:
        raise ValueError(f'Unknown Aquila Favonia window: {key}')
    state.ready = True


def expire_aquila(request, source_id, *, explanation=None):
    """显式接口：冷却结束；返回新请求。"""
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, COOLDOWN_KEY),
                               label='Aquila Favonia', explanation=explanation, window='cooldown')


class AquilaFavonia(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_health_events(self, context, request, events):
        return observe_damage_taken(context, request, events)

"""沙上楼阁史话：重击命中后的普攻 / 重击 / 下落增伤与普攻攻速；二件套由 ARTIFACT_RULES 收集。

gcsim 在 ``OnEnemyDamage`` 时检查攻击者为装备者、攻击为重击（不检查是否在场），随后加入 15 秒的攻速与伤害增益，
因此从下一次命中起生效，对应本项目的 ``on_hit``。
"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from .definition import SOURCE, DAMAGE_BONUS, DAMAGE_TYPES, DURATION, WINDOW_KEY

NAME = '沙上楼阁史话'


def collect_buffs(context):
    if not context.state.effect(SOURCE).active:
        observe(SOURCE, 'damage_bonus', owner_id=context.character.id, reason='inactive')
        return []
    return [collected(Buff(name=NAME, damage_bonus=DAMAGE_BONUS, damage_types=list(DAMAGE_TYPES)),
                      SOURCE, 'damage_bonus', owner_id=context.character.id)]


def open_window(context, request, skill, result, hit_context):
    identity = context.character.id
    if skill.damage_type != 'charged' or not hit_context.hit:
        return EquipmentEffects()
    explain(SOURCE, 'window', owner_id=identity, duration=DURATION)
    state = context.state.effect(SOURCE).model_copy(update={'active': True})
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state)], state_events=[
        StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=DURATION)])


def expire_in_place(state, key):
    if key != WINDOW_KEY:
        raise ValueError(f'Unknown Desert Pavilion Chronicle window: {key}')
    state.active = False


class DesertPavilionChronicle(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def collect_buffs(self, context):
        return collect_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return open_window(context, request, skill, result, hit_context)

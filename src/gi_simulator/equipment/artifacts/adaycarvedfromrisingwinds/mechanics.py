"""风起之日：普攻 / 重击 / 战技 / 爆发命中后的攻击力（魔女会成员另加暴击率）；二件套由 ARTIFACT_RULES 收集。

gcsim 在 ``OnEnemyDamage`` 时检查攻击者为装备者、攻击为普通攻击 / 重击 / 元素战技 / 元素爆发（不检查在场），随后加入
6 秒增益，从下一次命中起生效，对应本项目的 ``on_hit``。魔女会成员同 gcsim ``IsHexerei``（catalog.affiliations）。
"""
from gi_simulator.catalog.affiliations import is_hexerei
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from .definition import (SOURCE, BLESSING_ATTACK, RESOLVE_CRIT_RATE, DURATION, TRIGGER_TYPES, BLESSING_NAME,
                         RESOLVE_NAME, WINDOW_KEY)


def collect_buffs(context):
    identity = context.character.id
    if not context.state.effect(SOURCE).active:
        observe(SOURCE, 'bonus', owner_id=identity, reason='inactive')
        return []
    if is_hexerei(context.character):
        buff = Buff(name=f'风起之日·{RESOLVE_NAME}', attack_percent=BLESSING_ATTACK, crit_rate=RESOLVE_CRIT_RATE)
    else:
        buff = Buff(name=f'风起之日·{BLESSING_NAME}', attack_percent=BLESSING_ATTACK)
    return [collected(buff, SOURCE, 'bonus', owner_id=identity)]


def open_window(context, request, skill, result, hit_context):
    identity = context.character.id
    if skill.damage_type not in TRIGGER_TYPES or not hit_context.hit:
        return EquipmentEffects()
    explain(SOURCE, 'window', owner_id=identity, duration=DURATION)
    state = context.state.effect(SOURCE).model_copy(update={'active': True})
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state)], state_events=[
        StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=DURATION)])


def expire_in_place(state, key):
    if key != WINDOW_KEY:
        raise ValueError(f'Unknown A Day Carved From Rising Winds window: {key}')
    state.active = False


class ADayCarvedFromRisingWinds(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def collect_buffs(self, context):
        return collect_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return open_window(context, request, skill, result, hit_context)

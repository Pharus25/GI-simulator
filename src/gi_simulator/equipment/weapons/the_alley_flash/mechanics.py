"""暗巷闪光：常驻伤害提升，受击扣血后失效 5 秒；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, explain, observe
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import KEY, LOCKOUT_DURATION, LOCKOUT_KEY, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    identity = context.character.id
    if not context.state.effect(SOURCE).active:
        observe(SOURCE, 'damage_bonus', owner_id=identity, reason='lockout')
        return []
    meta, _, _, (dmg_bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', damage_bonus=dmg_bonus),
        SOURCE, 'damage_bonus', owner_id=identity,
    )]


def observe_damage_taken(context, request, events):
    """装备者因受到伤害而扣血（``reason='damage'``）：失效 5 秒，失效期间再次受伤则刷新。"""
    identity = context.character.id
    if not any(e.reason == 'damage' and e.target_id == identity and e.after < e.before for e in events):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'lockout', owner_id=identity, duration=LOCKOUT_DURATION, refreshed=not state.active)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': False}))],
        state_events=[StateEvent(source_id=identity, key=LOCKOUT_KEY, operation='refresh', duration=LOCKOUT_DURATION)],
    )


def expire_in_place(state, key):
    if key != LOCKOUT_KEY:
        raise ValueError(f'Unknown The Alley Flash window: {key}')
    state.active = True


def expire_the_alley_flash(request, source_id, *, explanation=None):
    """显式接口：5 秒失效结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, LOCKOUT_KEY),
        label='The Alley Flash', explanation=explanation, window='lockout',
    )


class TheAlleyFlash(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_health_events(self, context, request, events):
        return observe_damage_taken(context, request, events)

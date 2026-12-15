"""木棉之环：在场施放元素战技时按当时生命值上限算定 10 秒普通攻击增伤。"""
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_KEY, BUFF_SECONDS, EFFECT_NAME, KEY, SOURCE


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active or state.bonus <= 0:
        return []
    meta, _, _, _ = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{EFFECT_NAME}',
            damage_bonus=state.bonus,
            damage_types=['normal'],
        ),
        SOURCE, 'crown', owner_id=context.character.id,
    )]


def on_skill_cast(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    if context.off_field:
        observe(SOURCE, 'crown', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()

    meta, _, _, (per_1000_hp, max_bonus) = resolve_weapon_properties(context.weapon)
    live_request = request if request.stat_snapshot is None else request.model_copy(update={'stat_snapshot': None})
    max_hp = resolve_member_stats(live_request, request.caster_index)['hp']
    bonus = min(max_bonus, max_hp / 1000 * per_1000_hp)
    new_state = context.state.effect(SOURCE).model_copy(update={'active': True, 'bonus': bonus})
    explain(SOURCE, 'crown', owner_id=identity, bonus=bonus, max_hp=max_hp, duration=BUFF_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_SECONDS)],
    )


def expire_in_place(state, key):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Ring of Yaxche window: {key}')
    state.active = False
    state.bonus = 0.0


def expire_ring_of_yaxche(request, source_id, *, explanation=None):
    """显式接口：10 秒「玉锻之冕」效果结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Ring of Yaxche', explanation=explanation,
    )


class RingOfYaxche(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_skill_cast(context, request)

"""暗巷的酒与诗：前台冲刺或替代冲刺后，攻击力提升 5 秒。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import is_sprint
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_KEY, BUFF_SECONDS, KEY, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (_, attack_percent) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=attack_percent),
        SOURCE, 'attack', owner_id=context.character.id,
    )]


def on_sprint_cast(context, request):
    identity = context.character.id
    if not is_sprint(request) or request.followup is not None:
        return EquipmentEffects()
    if context.off_field:
        observe(SOURCE, 'attack', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new_state = state.model_copy(update={'active': True})
    explain(SOURCE, 'attack', owner_id=identity, duration=BUFF_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_SECONDS)],
    )


def expire_in_place(state, key=BUFF_KEY):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Wine and Song window: {key}')
    state.active = False


def expire_wine_and_song(request, source_id, *, explanation=None):
    """显式接口：使 5 秒攻击力加成窗口到期；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Wine and Song', explanation=explanation,
    )


class WineAndSong(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_sprint_cast(context, request)

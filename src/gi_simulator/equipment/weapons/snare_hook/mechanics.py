"""罗网勾针：触发元素反应提升元素精通（月兆·满辉额外提升，后台可触发）。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.skills.lunar import moonsign_level
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, EM_KEY, KEY, PASSIVE_NAME, SOURCE

NON_ENEMY_REACTIONS = frozenset({Reaction.HYPERBLOOM, Reaction.BURGEON})


def collect_passive_buffs(context, request):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (em_bonus, ascendant_bonus) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    bonus = em_bonus + (ascendant_bonus if moonsign_level(request) >= 2 else 0.0)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', elemental_mastery=bonus),
        SOURCE, 'reaction_em', owner_id=identity,
    )]


def on_reaction(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity:
        return EquipmentEffects()
    if event.reaction in NON_ENEMY_REACTIONS:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'reaction_em', owner_id=identity, reaction=event.reaction.value, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True}))],
        state_events=[StateEvent(source_id=identity, key=EM_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def expire_in_place(state, key):
    if key == EM_KEY:
        state.active = False
    else:
        raise ValueError(f'Unknown Snare Hook window: {key}')


def expire_snare_hook(request, source_id, *, explanation=None):
    """显式接口：12 秒元素精通窗口结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, EM_KEY),
        label='Snare Hook', explanation=explanation,
    )


class SnareHook(EquipmentEffect):
    def party_buffs(self, context, request, index):
        if request.party[index].character.id != context.character.id:
            return []
        return collect_passive_buffs(context, request)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)

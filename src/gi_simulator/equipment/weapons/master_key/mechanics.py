"""万能钥匙：在敌人身上触发元素反应后提升元素精通，满辉额外提升。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.skills.lunar import moonsign_level
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, BUFF_KEY, KEY, MOONSIGN_THRESHOLD, PASSIVE_NAME, SOURCE

# gcsim 使用 args[0].(*enemy.Enemy) 过滤，超绽放与烈绽放以草原核（Gadget）为目标，不触发此效果。
NON_ENEMY_REACTIONS = frozenset({Reaction.HYPERBLOOM, Reaction.BURGEON})


def collect_buffs(context, request):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (em_bonus, ascendant_em_bonus) = resolve_weapon_properties(context.weapon)
    bonus = em_bonus + (ascendant_em_bonus if moonsign_level(request) >= MOONSIGN_THRESHOLD else 0)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', elemental_mastery=bonus),
        SOURCE, 'reaction', owner_id=context.character.id,
    )]


def on_reaction(context, request, event):
    identity = context.character.id
    if (not isinstance(event, ReactionEvent) or event.ongoing
            or event.source_id != identity or event.reaction in NON_ENEMY_REACTIONS):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'reaction', owner_id=identity, reaction=event.reaction.value, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True}))],
        state_events=[StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def expire_in_place(state, key):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Master Key window: {key}')
    state.active = False


def expire_master_key(request, source_id, *, explanation=None):
    """显式接口：12 秒元素精通提升窗口结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Master Key', explanation=explanation, window='buff',
    )


class MasterKey(EquipmentEffect):
    def party_buffs(self, context, request, index):
        if request.party[index].character.id != context.character.id:
            return []
        return collect_buffs(context, request)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)

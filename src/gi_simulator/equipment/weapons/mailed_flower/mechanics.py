"""饰铁之花：前台元素战技命中或触发元素反应后提升攻击力与元素精通。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, BUFF_KEY, KEY, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).active:
        return []
    meta, _, _, (attack_percent, elemental_mastery) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}',
            attack_percent=attack_percent,
            elemental_mastery=elemental_mastery,
        ),
        SOURCE, 'buff', owner_id=context.character.id,
    )]


def _activate_buff(context, reason):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    new_state = state.model_copy(update={'active': True})
    explain(SOURCE, 'buff', owner_id=identity, reason=reason, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(
            source_id=identity,
            key=BUFF_KEY,
            operation='refresh',
            duration=BUFF_DURATION,
        )],
    )


def trigger_on_skill_hit(context, request, skill, result, hit_context):
    if skill.damage_type != 'skill':
        return EquipmentEffects()
    identity = context.character.id
    if context.off_field:
        explain(SOURCE, 'buff', owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        explain(SOURCE, 'buff', owner_id=identity, triggered=False, reason='hit_missed')
        return EquipmentEffects()
    return _activate_buff(context, 'skill_hit')


def trigger_on_reaction(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.source_id != identity:
        return EquipmentEffects()
    # gcsim OnBurning 仅在燃烧开始时发出，持续跳伤（ongoing=True）不重复触发。
    if event.reaction == Reaction.BURNING and event.ongoing:
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'buff', owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()
    return _activate_buff(context, event.reaction.value)


def expire_in_place(state, key):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Mailed Flower window: {key}')
    state.active = False


def expire_mailed_flower(request, source_id, *, explanation=None):
    """显式接口：8 秒持续时间结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Mailed Flower', explanation=explanation, window='buff',
    )


class MailedFlower(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_on_skill_hit(context, request, skill, result, hit_context)

    def on_event(self, context, request, event):
        return trigger_on_reaction(context, request, event)

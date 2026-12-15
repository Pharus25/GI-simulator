"""虹蛇的雨弦：后台攻击命中敌人后提升攻击力，持续 8 秒。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import ATK_KEY, BUFF_DURATION, KEY, PASSIVE_NAME, SOURCE

NON_ENEMY_REACTIONS = frozenset({Reaction.HYPERBLOOM, Reaction.BURGEON})


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (atk_percent,) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=atk_percent),
        SOURCE, 'off_field_atk', owner_id=identity,
    )]


def trigger_atk(context):
    identity = context.character.id
    if not context.off_field:
        observe(SOURCE, 'off_field_atk', owner_id=identity, reason='holder_on_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'off_field_atk', owner_id=identity, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True}))],
        state_events=[StateEvent(source_id=identity, key=ATK_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def expire_in_place(state, key):
    if key == ATK_KEY:
        state.active = False
    else:
        raise ValueError(f'Unknown Rainbow Serpents Rainbow window: {key}')


def expire_rainbow_serpents_rainbow(request, source_id, *, explanation=None):
    """显式接口：8 秒攻击力窗口结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, ATK_KEY),
        label='Rainbow Serpents Rainbow', explanation=explanation,
    )


class RainbowSerpentsRainbow(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        if not hit_context.hit:
            observe(SOURCE, 'off_field_atk', owner_id=context.character.id, reason='hit_missed')
            return EquipmentEffects()
        return trigger_atk(context)

    def on_reaction_damage(self, context, request, event):
        if event.source_id != context.character.id:
            return EquipmentEffects()
        if event.reaction in NON_ENEMY_REACTIONS:
            return EquipmentEffects()
        return trigger_atk(context)

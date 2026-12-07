"""霜结的誓金枝：常驻防御力、战技/月结晶命中触发自身与月笼队友岩伤/月结晶增伤。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionModifier
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    KEY,
    SELF_BUFF_NAME,
    SELF_DURATION,
    SELF_KEY,
    SOURCE,
    TEAM_BUFF_NAME,
    TEAM_DURATION,
    TEAM_KEY,
)

LC = Reaction.LUNAR_CRYSTALLIZE


def collect_passive_buffs(context):
    meta, _, _, (def_bonus, self_geo, self_lc, _, _) = resolve_weapon_properties(context.weapon)
    owner = context.character.id
    buffs = [collected(
        Buff(name=meta['name'], defense_percent=def_bonus),
        SOURCE,
        'defense',
        owner_id=owner,
    )]
    if context.state.effect(SOURCE).self_active:
        buffs.append(collected(
            Buff(
                name=f'{meta["name"]}·{SELF_BUFF_NAME}',
                elemental_damage_bonus={Element.GEO: self_geo},
                reaction_modifiers=[
                    ReactionModifier(name=f'{meta["name"]}·{SELF_BUFF_NAME}·月结晶', reactions={LC}, damage_bonus=self_lc)
                ],
            ),
            SOURCE,
            'trigger',
            owner_id=owner,
        ))
    return buffs


def party_mischief_buffs(context, request, index):
    state = context.state.effect(SOURCE)
    owner = context.character.id
    if not state.team_active or request.party[index].character.id == owner:
        return []
    meta, _, _, (_, _, _, team_geo, team_lc) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{TEAM_BUFF_NAME}',
            elemental_damage_bonus={Element.GEO: team_geo},
            reaction_modifiers=[
                ReactionModifier(name=f'{meta["name"]}·{TEAM_BUFF_NAME}·月结晶', reactions={LC}, damage_bonus=team_lc)
            ],
        ),
        SOURCE,
        'team',
        owner_id=owner,
    )]


def _activate_oath(context, request):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    has_moondrift = bool(getattr(request, 'moondrift', False))
    new_state = state.model_copy(update={
        'self_active': True,
        'team_active': state.team_active or has_moondrift,
    })
    events = [StateEvent(source_id=identity, key=SELF_KEY, operation='refresh', duration=SELF_DURATION)]
    if has_moondrift:
        events.append(StateEvent(source_id=identity, key=TEAM_KEY, operation='refresh', duration=TEAM_DURATION))
    explain(SOURCE, 'trigger', owner_id=identity, duration=SELF_DURATION, moondrift=has_moondrift)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=events,
    )


def trigger_on_skill_or_lunar_hit(context, request, skill, result, hit_context):
    if not hit_context.hit:
        return EquipmentEffects()
    if skill.damage_type != 'skill' and skill.reaction_damage != LC:
        return EquipmentEffects()
    return _activate_oath(context, request)


def trigger_on_lunar_reaction(context, request, event):
    if event.result.breakdown.reaction != LC or event.source_id != context.character.id:
        return EquipmentEffects()
    return _activate_oath(context, request)


def expire_in_place(state, window_key):
    if window_key == SELF_KEY:
        state.self_active = False
    elif window_key == TEAM_KEY:
        state.team_active = False
    else:
        raise ValueError(f'Unknown Golden Frostbound Oath window: {window_key}')


def expire_golden_frostbound_oath(request, source_id, window='self', *, explanation=None):
    """显式接口：``window`` 为 'self' 或 'team'；返回新请求。"""
    window_key = {'self': SELF_KEY, 'team': TEAM_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY,
        lambda s: expire_in_place(s, window_key),
        label='Golden Frostbound Oath',
        explanation=explanation,
        window=window,
    )


class GoldenFrostboundOath(EquipmentEffect):
    """霜结的誓金枝：战技/月结晶命中触发自身与月笼队友增益。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_buffs(self, context, request, index):
        return party_mischief_buffs(context, request, index)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_on_skill_or_lunar_hit(context, request, skill, result, hit_context)

    def on_reaction_damage(self, context, request, event):
        return trigger_on_lunar_reaction(context, request, event)

"""纺夜天镜：终北圣言、朔月诗篇与绽放类反应增伤；返回描述，不修改调用方状态。

两种效果同时存在时为队伍提供反应增伤；同一队伍有多把纺夜天镜时本实现分别计算（gcsim 同样未明确）。
"""
from enka.enums.gi import Element
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, KEY, PRAYER_NAME, VERSE_NAME, PRAYER_DURATION, VERSE_DURATION

PRAYER_KEY = 'nightweavers.prayer'
VERSE_KEY = 'nightweavers.verse'
BONUS_INDEX = {Reaction.BLOOM: 2, Reaction.HYPERBLOOM: 3, Reaction.BURGEON: 3, Reaction.LUNAR_BLOOM: 4}


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    meta, _, _, values = resolve_weapon_properties(context.weapon)
    buffs = []
    for active, name, amount, rule in ((state.prayer_active, PRAYER_NAME, values[0], 'prayer'),
                                       (state.verse_active, VERSE_NAME, values[1], 'verse')):
        if active:
            buffs.append(collected(Buff(name=f'{meta["name"]}·{name}', elemental_mastery=amount), SOURCE, rule,
                                   owner_id=context.character.id))
    return buffs


def _refresh(context, field, key, duration, rule):
    identity = context.character.id
    new = context.state.effect(SOURCE).model_copy(update={field: True})
    explain(SOURCE, rule, owner_id=identity, duration=duration)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)],
                            state_events=[StateEvent(source_id=identity, key=key, operation='refresh', duration=duration)])


def on_skill_hit(context, request, skill, result, hit_context):
    if (not hit_context.hit or skill.damage_type != 'skill' or skill.reaction_damage is not None
            or skill.element not in (Element.HYDRO, Element.DENDRO)):
        return EquipmentEffects()
    return _refresh(context, 'prayer_active', PRAYER_KEY, PRAYER_DURATION, 'prayer')


def on_lunar_bloom(context, request, event):
    if not isinstance(event, ReactionEvent) or event.reaction != Reaction.LUNAR_BLOOM:
        return EquipmentEffects()
    return _refresh(context, 'verse_active', VERSE_KEY, VERSE_DURATION, 'verse')


def bloom_modifiers(context, request, damage):
    state = context.state.effect(SOURCE)
    index = BONUS_INDEX.get(damage.reaction)
    if index is None or not (state.prayer_active and state.verse_active):
        return {}
    meta, _, _, values = resolve_weapon_properties(context.weapon)
    modifier = ReactionModifier(name=f'{meta["name"]}·绽放增伤', reactions={damage.reaction}, damage_bonus=values[index])
    return {c.source_id: [modifier] for c in damage.contributors}


def expire_in_place(state, key):
    if key == PRAYER_KEY:
        state.prayer_active = False
    elif key == VERSE_KEY:
        state.verse_active = False
    else:
        raise ValueError(f"Unknown Nightweaver's Looking Glass window: {key}")


def expire_nightweavers(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'prayer' 或 'verse'；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError("Nightweaver's Looking Glass expiry requires its equipped holder")
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, {'prayer': PRAYER_KEY, 'verse': VERSE_KEY}.get(window, window))
        explain(SOURCE, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class NightweaversLookingGlass(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_skill_hit(context, request, skill, result, hit_context)

    def on_event(self, context, request, event):
        return on_lunar_bloom(context, request, event)

    def prepare_reaction_damage(self, context, request, damage):
        return bloom_modifiers(context, request, damage)

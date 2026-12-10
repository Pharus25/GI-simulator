"""天之美赐：魔女会装备者施放战技后的天光之引与凡世颂歌；二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.catalog.affiliations import is_hexerei, secret_rite
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.engine.action_log import ELEMENT_LABELS, trace_scope
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, effect_origin
from .definition import SOURCE, KEY, GUIDANCE_NAME, HYMN_NAME, BONUS, RITE_BONUS, DURATION, WINDOW_KEY
from .models import CelestialGiftState


def element_name(character):
    return character.element.name.lower()


def grant_guidance(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    if not is_hexerei(context.character):
        explain(SOURCE, 'guidance', owner_id=identity, triggered=False, reason='not_hexerei')
        return EquipmentEffects()
    rite = secret_rite(request.party)
    bonus = RITE_BONUS if rite else BONUS
    element = element_name(context.character)
    name = HYMN_NAME if rite else GUIDANCE_NAME
    explain(SOURCE, 'guidance', owner_id=identity, element=element, bonus=bonus, duration=DURATION)
    effects = EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, CelestialGiftState(active=True))],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=DURATION)])
    for index in range(len(request.party)):
        effects.applied_effects.append(AppliedEffect(
            effect_id=f'celestialgift.{element}', exclusive_group=f'celestialgift.{element}', strength=bonus,
            source_id=identity, target='member', target_index=index, duration=DURATION,
            buff=collected(Buff(name=f'天之美赐·{name}·{ELEMENT_LABELS[element]}', elemental_damage_bonus={element: bonus}),
                           SOURCE, 'guidance', owner_id=identity),
            origin=effect_origin(SOURCE, 'guidance', identity)))
    return effects


def active_element_buffs(context, request, index):
    """凡世颂歌：按当前场上角色的元素为全队加成；与任一生效中的天光之引同元素时不重复，多名装备者只计一次。只读。"""
    if not context.state.effect(SOURCE).active or not secret_rite(request.party):
        return []
    holders = [m for m in request.party if m.artifacts is not None and m.artifacts.sets.get(KEY, 0) >= 4
               and request.equipment_states.get(m.character.id, EquipmentState()).effect(SOURCE).active]
    if holders[0].character.id != context.character.id:
        return []
    element = element_name(request.party[request.active_index].character)
    if element in {element_name(m.character) for m in holders}:
        return []
    return [collected(Buff(name=f'天之美赐·{HYMN_NAME}·当前场上{ELEMENT_LABELS[element]}', elemental_damage_bonus={element: RITE_BONUS}),
                      SOURCE, 'hymn', owner_id=context.character.id)]


def expire_celestial_gift(request, source_id, *, explanation=None):
    """显式接口：二十秒结束（按当前场上角色元素的加成随之结束；装备者元素的加成由效果自身到期）；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.artifacts is None or member.artifacts.sets.get(KEY, 0) < 4:
            raise ValueError('Celestial Gift expiry requires a four-piece holder')
        updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE).active = False
        explain(SOURCE, 'expiry', owner_id=source_id)
        return updated


class CelestialGift(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现施放战技后的加成。"""

    def on_cast(self, context, request):
        return grant_guidance(context, request)

    def party_buffs(self, context, request, index):
        return active_element_buffs(context, request, index)

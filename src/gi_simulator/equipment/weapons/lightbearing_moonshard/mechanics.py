"""朏魄含光：防御力提升与战技后月结晶增伤；返回描述，不修改调用方状态。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.engine.action_log import trace_scope
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, KEY, SKILL_WINDOW

SKILL_KEY = 'moonshard.skill'
LC = Reaction.LUNAR_CRYSTALLIZE


def collect_passive_buffs(context):
    meta, _, _, (defense, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·防御力', defense_percent=defense), SOURCE, 'defense',
                      owner_id=context.character.id)]


def open_skill_window(context, request):
    """装备者在场施放元素战技：开启（刷新）5 秒窗口。"""
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'skill', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    new = context.state.effect(SOURCE).model_copy(update={'skill_active': True})
    explain(SOURCE, 'skill', owner_id=identity, duration=SKILL_WINDOW)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)],
                            state_events=[StateEvent(source_id=identity, key=SKILL_KEY, operation='refresh',
                                                     duration=SKILL_WINDOW)])


def lunar_modifiers(context, request, damage):
    """战技窗口内，装备者作为贡献者的月结晶伤害（含直接月结晶）提升（gcsim 的反应增伤修正）。"""
    identity = context.character.id
    if damage.reaction != LC or not context.state.effect(SOURCE).skill_active:
        return {}
    if identity not in {c.source_id for c in damage.contributors}:
        return {}
    meta, _, _, (_, bonus) = resolve_weapon_properties(context.weapon)
    return {identity: [ReactionModifier(name=f'{meta["name"]}·月结晶增伤', reactions={LC}, damage_bonus=bonus)]}


def expire_in_place(state, key):
    if key != SKILL_KEY:
        raise ValueError(f'Unknown Lightbearing Moonshard window: {key}')
    state.skill_active = False


def expire_moonshard(request, source_id, *, explanation=None):
    """显式接口：战技后窗口结束；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError('Lightbearing Moonshard expiry requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, SKILL_KEY)
        explain(SOURCE, 'expiry', owner_id=source_id, state_after=state.model_dump())
        return updated


class LightbearingMoonshard(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return open_skill_window(context, request)

    def prepare_reaction_damage(self, context, request, damage):
        return lunar_modifiers(context, request, damage)

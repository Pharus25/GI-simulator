"""神乐之真意：施放元素战技叠加的神乐舞；返回描述，不修改调用方状态。"""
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
from .definition import SOURCE, KEY, DANCE_NAME, STACK_DURATION, MAX_STACKS, STACKS_KEY


def collect_passive_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return []
    meta, _, _, (skill, _, elemental) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    name = f'{meta["name"]}·{DANCE_NAME}×{stacks}'
    buffs = [collected(Buff(name=name, damage_bonus=skill * stacks, damage_types=['skill']), SOURCE, 'skill',
                       owner_id=identity)]
    if stacks == MAX_STACKS:
        buffs.append(collected(Buff(name=name, all_elemental_damage_bonus=elemental), SOURCE, 'skill',
                               owner_id=identity))
    return buffs


def stellar_modifiers(context, request, damage):
    stacks = context.state.effect(SOURCE).stacks
    if damage.reaction != Reaction.STELLAR_CONDUCT or not stacks:
        return {}
    meta, _, _, (_, stellar, _) = resolve_weapon_properties(context.weapon)
    return {context.character.id: [ReactionModifier(name=f'{meta["name"]}·{DANCE_NAME}',
                                                    reactions={Reaction.STELLAR_CONDUCT},
                                                    damage_bonus=stellar * stacks)]}


def gain_stack(context, request):
    """装备者在场施放元素战技：叠一层并刷新共用的 24 秒持续时间（gcsim 的 OnSkill）。"""
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    if context.off_field:
        explain(SOURCE, 'stack', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1)})
    explain(SOURCE, 'stack', owner_id=identity, stacks=new.stacks, duration=STACK_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[StateEvent(source_id=identity, key=STACKS_KEY, operation='refresh', duration=STACK_DURATION)])


def expire_in_place(state, key):
    if key != STACKS_KEY:
        raise ValueError(f"Unknown Kagura's Verity window: {key}")
    state.stacks = 0


def expire_kagura(request, source_id, *, explanation=None):
    """显式接口：神乐舞持续时间结束，清除层数；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError("Kagura's Verity expiry requires its equipped holder")
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, STACKS_KEY)
        explain(SOURCE, 'expiry', owner_id=source_id, state_after=state.model_dump())
        return updated


class KagurasVerity(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def prepare_reaction_damage(self, context, request, damage):
        return stellar_modifiers(context, request, damage)

    def on_cast(self, context, request):
        return gain_stack(context, request)

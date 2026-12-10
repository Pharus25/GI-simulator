"""柔灯挽歌：常驻攻击力；装备者触发燃烧或对燃烧状态的敌人造成草元素伤害后叠层增伤并回能。返回描述，不修改调用方状态。

按 gcsim：两种触发都没有间隔，后台也能触发；层数在命中后获得（AttackMod 在伤害计算前读取），增伤在命中时按当前层数
读取。燃烧只在开始时算作触发（ReactionEvent.ongoing 为 False）；草元素伤害按命中后的敌人状态判断燃烧。
"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, MAX_STACKS, DURATION, ENERGY_INTERVAL

STACK_KEY = 'lumidouceelegy.stacks'
ENERGY_KEY = 'lumidouceelegy.energy'


def collect_passive_buffs(context):
    meta, _, _, (attack, _, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], attack_percent=attack), SOURCE, 'attack', owner_id=context.character.id)]


def gain_stack(context, reason):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    stacks = min(MAX_STACKS, state.stacks + 1)
    update = {'stacks': stacks}
    events = [StateEvent(source_id=identity, key=STACK_KEY, operation='refresh', duration=DURATION)]
    energy_events = []
    if stacks == MAX_STACKS and state.energy_ready:
        meta, _, _, (_, _, energy) = resolve_weapon_properties(context.weapon)
        update['energy_ready'] = False
        events.append(StateEvent(source_id=identity, key=ENERGY_KEY, operation='refresh', duration=ENERGY_INTERVAL))
        energy_events.append(EnergyEvent(kind='direct_energy', source_id=identity, target_id=identity, amount=energy,
                                         reason=meta['name']))
    explain(SOURCE, 'stacks', owner_id=identity, reason=reason, stacks=stacks, energy=bool(energy_events))
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state.model_copy(update=update))],
                            state_events=events, energy_events=energy_events)


def burning_stack(context, request, event):
    if (not isinstance(event, ReactionEvent) or event.reaction != Reaction.BURNING or event.ongoing
            or event.source_id != context.character.id):
        return EquipmentEffects()
    return gain_stack(context, 'burning')


def dendro_stack(context, request, skill, result, hit_context):
    if (skill.element != Element.DENDRO or not hit_context.hit or hit_context.enemy_auras is None
            or 'burning' not in hit_context.enemy_auras):
        return EquipmentEffects()
    index = next(i for i, m in enumerate(request.party) if m.character.id == context.character.id)
    if request.caster_index != index:
        return EquipmentEffects()
    return gain_stack(context, 'dendro_on_burning')


def stack_bonus(context, request, skill, hit_context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return []
    meta, _, _, (_, per_stack, _) = resolve_weapon_properties(context.weapon)
    buff = Buff(name=f'{meta["name"]}·{stacks}层', damage_bonus=per_stack * stacks)
    return [collected(buff, SOURCE, 'bonus', owner_id=context.character.id)]


def expire_in_place(state, key):
    if key == STACK_KEY:
        state.stacks = 0
    elif key == ENERGY_KEY:
        state.energy_ready = True
    else:
        raise ValueError(f'Unknown Lumidouce Elegy window: {key}')


class Lumidouceelegy(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return burning_stack(context, request, event)

    def hit_buffs(self, context, request, skill, hit_context):
        return stack_bonus(context, request, skill, hit_context)

    def on_hit(self, context, request, skill, result, hit_context):
        return dendro_stack(context, request, skill, result, hit_context)

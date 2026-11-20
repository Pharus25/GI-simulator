"""雾切之回光：所有元素伤害加成与雾切之巴印；返回描述，不修改调用方状态。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind, current_energy
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, EMBLEM_NAME, NORMAL_DURATION, BURST_DURATION, NORMAL_KEY, BURST_KEY


def energy_not_full(context):
    from gi_simulator.extensions.registry import character_registration
    try:
        registration = character_registration(context.character.id)
    except ValueError:
        registration = None
    if registration is not None and registration.energy_resource == 'none':
        # 没有元素能量的角色（如丝柯克，能量恒为 0）视为“能量低于 100%”，常驻这一层（gcsim 同）。
        return True
    maximum = registration.energy_max if registration is not None else None
    if not maximum:
        observe(SOURCE, 'emblem', owner_id=context.character.id, reason='energy_max_unknown')
        return False
    if context.state.energy is None:
        # 常驻部分不依赖能量；未提供当前能量时（含按帧战斗初始化生命值时）不计能量巴印。
        observe(SOURCE, 'emblem', owner_id=context.character.id, reason='energy_not_provided')
        return False
    return current_energy(context.character, context.state) < maximum


def collect_passive_buffs(context):
    meta, _, _, (bonus, *tiers) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = [collected(Buff(name=meta['name'], all_elemental_damage_bonus=bonus), SOURCE, 'elemental_bonus',
                       owner_id=identity)]
    state = context.state.effect(SOURCE)
    count = state.normal + state.burst + energy_not_full(context)
    if count:
        element = context.character.element
        buffs.append(collected(Buff(name=f'{meta["name"]}·{EMBLEM_NAME}×{count}',
                                    elemental_damage_bonus={element: tiers[count - 1]}), SOURCE, 'emblem',
                               owner_id=identity))
    return buffs


def window(context, name, key, duration):
    identity = context.character.id
    explain(SOURCE, 'emblem', owner_id=identity, emblem=name, duration=duration)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, context.state.effect(SOURCE).model_copy(update={name: True}))],
        state_events=[StateEvent(source_id=identity, key=key, operation='refresh', duration=duration)])


def on_hit(context, request, skill, result, hit_context):
    if skill.damage_type not in ('normal', 'charged') or skill.element == Element.NONE or not hit_context.hit:
        return EquipmentEffects()
    return window(context, 'normal', NORMAL_KEY, NORMAL_DURATION)


def on_cast(context, request):
    if cast_kind(request) != 'burst' or request.followup is not None or context.off_field:
        return EquipmentEffects()
    return window(context, 'burst', BURST_KEY, BURST_DURATION)


def expire_in_place(state, key):
    if key not in (NORMAL_KEY, BURST_KEY):
        raise ValueError(f'Unknown Mistsplitter Reforged window: {key}')
    setattr(state, 'normal' if key == NORMAL_KEY else 'burst', False)


def expire_mistsplitter(request, source_id, window_name, *, explanation=None):
    """显式接口：``window_name`` 为 'normal'（普攻巴印）或 'burst'（爆发巴印）；返回新请求。"""
    key = {'normal': NORMAL_KEY, 'burst': BURST_KEY}.get(window_name, window_name)
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
                         label='Mistsplitter Reforged', explanation=explanation, window=window_name)


class MistsplitterReforged(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_hit(context, request, skill, result, hit_context)

    def on_cast(self, context, request):
        return on_cast(context, request)

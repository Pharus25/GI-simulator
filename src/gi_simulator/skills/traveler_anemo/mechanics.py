"""旅行者·风：动作效果与规则；不推进时钟、不抽随机数。

说明：
- 一命的聚怪牵引与四命的风涡剑期间 10% 减伤对单目标伤害无直接数值影响，在机制表中登记说明。
- 突破四「复苏之风」需要用风涡剑击败敌人触发：单目标按帧战斗模型不模拟敌人死亡，显式动作通过
  ``TravelerAnemoInputs(enemy_defeated=True)`` 触发（5 秒冷却，用后消费）。
- 爆发「风息激荡」倍率按本地数据（1 级 80.8% / 24.8%），与 gcsim（37.6% / 18.8%）不同，见 definition.py。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
    FollowupAction,
    HealingEffect,
    PeriodicEffect,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.skills.traveler import BASIC_ATTACKS, basic_attack_damages
from .actions import (
    ELEMENT_MAP,
    a1_wind_blade,
    burst_absorb,
    burst_dot,
    skill_initial_cutting,
    skill_initial_cutting_absorb,
    skill_initial_storm,
    skill_initial_storm_absorb,
    skill_max_cutting,
    skill_max_cutting_absorb,
    skill_max_storm,
    skill_max_storm_absorb,
)
from .definition import (
    A1_NAME,
    A1_RATIO,
    A4_HEAL_INTERVAL_SECONDS,
    A4_HEAL_PERCENT,
    A4_HEAL_TICKS,
    A4_ICD_SECONDS,
    A4_NAME,
    ABSORB_PRIORITY,
    BURST_NAME,
    BURST_TICKS,
    C2_ER_BONUS,
    C2_NAME,
    C6_DURATION,
    C6_NAME,
    C6_RES_SHRED,
    CHARACTER_ID,
    DEFINITION,
    SKILL_HOLD_DEFAULT,
    SKILL_HOLD_MAX,
    SKILL_HOLD_MIN,
    SKILL_NAME,
)
from .models import TravelerAnemoInputs, TravelerAnemoState

ID = CHARACTER_ID
SOURCE = 'character:traveleranemo'
EXPIRY_KEYS = ('a4_cd', 'burst')
ELEMENT_LABELS = {'pyro': '火', 'hydro': '水', 'electro': '雷', 'cryo': '冰'}
SKILL_DAMAGE_KEYS = frozenset({
    'skill_initial_cutting',
    'skill_initial_cutting_absorb',
    'skill_max_cutting',
    'skill_max_cutting_absorb',
    'skill_initial_storm',
    'skill_initial_storm_absorb',
    'skill_max_storm',
    'skill_max_storm_absorb',
})


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> TravelerAnemoState | None:
    return request.character_states.get(ID)


def inputs_of(request: ActionRequest) -> TravelerAnemoInputs:
    value = request.character_inputs.get(ID)
    return value if isinstance(value, TravelerAnemoInputs) else TravelerAnemoInputs()


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace(
        'character_mechanism',
        SOURCE,
        reason,
        status='triggered' if triggered else 'skipped',
        mechanism_id=f'{SOURCE}.{mechanism}',
        owner_id=ID,
        **details,
    )


def state_event(effects: ActionEffects, key: str, duration: float | None = None, operation: str = 'refresh') -> None:
    effects.state_events.append(StateEvent(source_id=ID, key=f'traveleranemo.{key}', operation=operation, duration=duration))


def initialize_state(request: ActionRequest) -> None:
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = TravelerAnemoState()


def parse_hold_ticks(params: dict) -> int:
    """解析长按战技的 hold_ticks（1～6，默认 6；兼容 hold=1）。"""
    if 'hold_ticks' in params:
        ticks = params['hold_ticks']
        if not isinstance(ticks, int) or isinstance(ticks, bool) or not (SKILL_HOLD_MIN <= ticks <= SKILL_HOLD_MAX):
            raise ValueError(
                f'traveleranemo skill_hold hold_ticks must be an integer in {SKILL_HOLD_MIN}..{SKILL_HOLD_MAX}, got {ticks!r}'
            )
        return ticks
    if 'hold' in params:
        hold = params['hold']
        if hold != 1:
            raise ValueError(f'traveleranemo skill_hold hold param must be 1 if provided, got {hold!r}')
        return SKILL_HOLD_DEFAULT
    return SKILL_HOLD_DEFAULT


def make_a4_heal() -> HealingEffect:
    return HealingEffect(
        target='caster',
        healing=Healing(flat=0.0, multiplier=A4_HEAL_PERCENT, scaling_stat='hp', name=A4_NAME),
    )


def c6_effect(element: Element, suffix: str) -> AppliedEffect:
    label = '风' if element == Element.ANEMO else ELEMENT_LABELS.get(suffix, suffix)
    buff = _buff('c6', name=f'{C6_NAME}·{label}', elemental_resistance_shred={element: C6_RES_SHRED})
    return AppliedEffect(effect_id=f'traveleranemo.c6.{suffix}', source_id=ID, target='enemy', buff=buff, duration=C6_DURATION)


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """只读收集：二命常驻元素充能效率提升 16%。"""
    own, member = owner(request)
    if member is None or index != own:
        return []
    if cons_of(member) >= 2:
        return [_buff('c2', name=C2_NAME, energy_recharge=C2_ER_BONUS)]
    return []


def absorb_skill_in_place(state: TravelerAnemoState, element: str) -> bool:
    if element not in ABSORB_PRIORITY:
        raise ValueError(f'Unsupported absorbed element: {element!r}')
    if state.skill_absorbed is not None:
        return False
    state.skill_absorbed = element
    record_rule('skill', True, f'{SKILL_NAME}发生元素转化', element=element)
    return True


def absorb_burst_in_place(state: TravelerAnemoState, element: str) -> bool:
    if element not in ABSORB_PRIORITY:
        raise ValueError(f'Unsupported absorbed element: {element!r}')
    if not state.burst_active or state.burst_absorbed is not None:
        return False
    state.burst_absorbed = element
    record_rule('burst', True, f'{BURST_NAME}发生元素转化', element=element)
    return True


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == 'a4_cd':
        state.a4_on_cooldown = False
    elif key == 'burst':
        state.burst_active = False
        state.burst_absorbed = None
    else:
        raise ValueError(f'Unknown traveleranemo expiry key: {key!r}')


def expire(request: ActionRequest, key: str) -> ActionRequest:
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown traveleranemo expiry key: {key!r}')
    updated = request.model_copy(deep=True)
    expire_in_place(updated, key)
    return updated


def _vortex_absorb_skill(part: int | str, element: str, level: int):
    factories = {
        0: skill_initial_cutting_absorb,
        1: skill_max_cutting_absorb,
        2: skill_initial_storm_absorb,
        3: skill_max_storm_absorb,
        'initial_cutting': skill_initial_cutting_absorb,
        'max_cutting': skill_max_cutting_absorb,
        'initial_storm': skill_initial_storm_absorb,
        'max_storm': skill_max_storm_absorb,
    }
    factory = factories.get(part)
    if factory is None:
        raise ValueError(f'Unknown vortex_absorb part: {part!r}')
    return factory(element=element, level=level, level_mode='final')


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = state_of(request)
    if state is None:
        state = TravelerAnemoState()
        request.character_states[ID] = state
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        effects.damages = basic_attack_damages(DEFINITION, request)
        if key == 'normal_attack_5' and member.character.ascension >= 1 and not state.battle_managed:
            effects.followups.append(
                FollowupAction(
                    source_id=ID,
                    skill=a1_wind_blade(level=1, level_mode='final'),
                    reason=A1_NAME,
                    phase='after_hit',
                )
            )
            record_rule('a1', True, f'{A1_NAME}：普攻最后一段打出风刃', ratio=A1_RATIO)
        return effects

    if key == 'wind_blade':
        if member.character.ascension < 1:
            raise ValueError('traveleranemo wind_blade requires ascension >= 1')
        effects.damages.append(a1_wind_blade(level=1, level_mode='final'))
        return effects

    if key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(skill_initial_storm(level=level, level_mode='final'))
        record_rule('skill', True, f'施放{SKILL_NAME}（点按）')
        return effects

    if key == 'skill_hold':
        hold_ticks = parse_hold_ticks(request.action.params)
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_absorbed = None
        for i in range(hold_ticks):
            factory = skill_initial_cutting if i < 2 else skill_max_cutting
            effects.damages.append(factory(level=level, level_mode='final'))
        storm_factory = skill_max_storm if hold_ticks >= 2 else skill_initial_storm
        effects.damages.append(storm_factory(level=level, level_mode='final'))
        record_rule('skill', True, f'施放{SKILL_NAME}（长按）', hold_ticks=hold_ticks)

        if not state.battle_managed:
            inputs = inputs_of(request)
            if inputs.absorb_element is not None:
                absorb_skill_in_place(state, inputs.absorb_element)
                for i in range(hold_ticks):
                    part = 'initial_cutting' if i < 2 else 'max_cutting'
                    effects.damages.append(_vortex_absorb_skill(part, inputs.absorb_element, level))
                storm_part = 'max_storm' if hold_ticks >= 2 else 'initial_storm'
                effects.damages.append(_vortex_absorb_skill(storm_part, inputs.absorb_element, level))
        return effects

    if key == 'vortex_absorb':
        level = DEFINITION.action_level(request, 'combat2')
        part = request.action.params.get('part', 1)
        elem = state.skill_absorbed
        if elem is None:
            raise ValueError('traveleranemo vortex_absorb requires absorbed element on state.skill_absorbed')
        effects.damages.append(_vortex_absorb_skill(part, elem, level))
        return effects

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        duration = DEFINITION.named_parameter('burst_duration', level)
        state.burst_active = True
        state.burst_absorbed = None
        record_rule('burst', True, f'施放{BURST_NAME}', duration=duration)
        if not state.battle_managed:
            inputs = inputs_of(request)
            for _ in range(BURST_TICKS):
                effects.damages.append(burst_dot(level=level, level_mode='final'))
            if inputs.absorb_element is not None:
                absorb_burst_in_place(state, inputs.absorb_element)
                for _ in range(BURST_TICKS):
                    effects.damages.append(burst_absorb(element=inputs.absorb_element, level=level, level_mode='final'))
        return effects

    if key == 'tornado_tick':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(burst_dot(level=level, level_mode='final'))
        return effects

    if key == 'tornado_absorb':
        if state.burst_absorbed is None:
            raise ValueError('traveleranemo tornado_absorb requires absorbed element on state.burst_absorbed')
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(burst_absorb(element=state.burst_absorbed, level=level, level_mode='final'))
        return effects

    if key == 'a4_heal':
        if member.character.ascension < 4:
            raise ValueError('traveleranemo a4_heal requires ascension >= 4')
        effects.healings.append(make_a4_heal())
        return effects

    raise ValueError(f'Unknown traveleranemo action: {key!r}')


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    if not context.hit:
        return
    _, member = owner(request)
    if member is None:
        return
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return

    state = state_of(request)
    if state is not None and not state.battle_managed and source.key in SKILL_DAMAGE_KEYS:
        inputs = inputs_of(request)
        if inputs.enemy_defeated:
            request.character_inputs[ID] = inputs.model_copy(update={'enemy_defeated': False})
            if member.character.ascension >= 4 and not state.a4_on_cooldown:
                state.a4_on_cooldown = True
                state_event(effects, 'a4_cd', A4_ICD_SECONDS)
                effects.periodic_effects.append(
                    PeriodicEffect(
                        effect_id='traveleranemo.a4_heal',
                        source_id=ID,
                        name=A4_NAME,
                        target='caster',
                        action=DEFINITION.action('a4_heal', 1, 'final'),
                        interval=A4_HEAL_INTERVAL_SECONDS,
                        duration=A4_HEAL_TICKS * A4_HEAL_INTERVAL_SECONDS,
                    )
                )
                record_rule('a4', True, f'{A4_NAME}：风涡剑击败敌人，5 秒内每秒恢复生命值', heal_percent=A4_HEAL_PERCENT)
            else:
                record_rule(
                    'a4',
                    False,
                    f'{A4_NAME}：未触发',
                    skip_reason='ascension_below_4' if member.character.ascension < 4 else 'cooldown',
                )

    cons = cons_of(member)
    if cons >= 6:
        if source.key == 'burst_dot':
            effects.applied_effects.append(c6_effect(Element.ANEMO, 'anemo'))
            record_rule('c6', True, f'{C6_NAME}：降低敌人风元素抗性', shred=C6_RES_SHRED, duration=C6_DURATION)
        elif source.key == 'burst_absorb':
            elem = resolution.skill.element
            suffix = elem.name.lower()
            effects.applied_effects.append(c6_effect(elem, suffix))
            record_rule(
                'c6', True, f'{C6_NAME}：降低敌人转化元素抗性', element=suffix, shred=C6_RES_SHRED, duration=C6_DURATION
            )

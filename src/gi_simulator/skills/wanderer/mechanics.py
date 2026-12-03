"""流浪者：动作效果、优风倾姿状态、突破天赋与命座规则。"""
from gi_simulator.catalog.characters import WANDERER
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.skill import SkillSource
from .actions import (
    a4_arrow,
    burst,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3_hit_1,
    normal_attack_3_hit_2,
    plunge_collision,
    skill,
)
from .definition import (
    A1_CRYO_CRIT_RATE,
    A1_ELECTRO_ENERGY,
    A1_ELEMENTS,
    A1_HYDRO_POINTS,
    A1_MAX_ELEMENTS,
    A1_NAME,
    A1_PYRO_ATK_PERCENT,
    A4_ARROW_COUNT,
    A4_BASE_PROB,
    A4_PROB_STEP,
    BURST_HITS,
    C2_BURST_DMG_MAX,
    C2_BURST_DMG_PER_POINT,
    C2_NAME,
    C4_NAME,
    C6_EXTRA_RATIO,
    C6_MAX_PROCS,
    C6_NAME,
    C6_POINT_RESTORE,
    C6_POINT_THRESHOLD,
    CHARACTER_ID,
    DASH_POINT_COST,
    DEFINITION,
    INITIAL_POINTS,
    PLUNGE_AVAILABLE_FRAMES,
    WINDFAVORED_DURATION,
    WINDFAVORED_CHARGED_NAME,
    WINDFAVORED_NORMAL_NAME,
)
from .models import WandererInputs, WandererState

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3_hit_1, normal_attack_3_hit_2),
    'charged_attack': (charged_attack,),
    'plunge_collision': (plunge_collision,),
    'high_plunge': (high_plunge,),
}

WINDFAVORED_NORMALS = {
    'windfavored_normal_1': (normal_attack_1,),
    'windfavored_normal_2': (normal_attack_2,),
    'windfavored_normal_3': (normal_attack_3_hit_1, normal_attack_3_hit_2),
}


def owner_index(request) -> int | None:
    return next((i for i, m in enumerate(request.party) if m.character.id == CHARACTER_ID), None)


def initialize_state(request) -> None:
    if owner_index(request) is None:
        return
    request.character_states.setdefault(CHARACTER_ID, WandererState())


def wanderer_state(request) -> WandererState:
    state = request.character_states.get(CHARACTER_ID)
    if not isinstance(state, WandererState):
        state = WandererState()
        request.character_states[CHARACTER_ID] = state
    return state


def wanderer_inputs(request) -> WandererInputs:
    inputs = request.character_inputs.get(CHARACTER_ID)
    return inputs if isinstance(inputs, WandererInputs) else WandererInputs()


SOURCE = f'character:{WANDERER.key}'


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    emit_trace(
        'character_mechanism', SOURCE, message,
        mechanism_id=f'{SOURCE}.{key}',
        status='triggered' if applied else 'skipped',
        owner_id=CHARACTER_ID,
        **details,
    )


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=CHARACTER_ID)


def _plunge_collision_enabled(params: dict | None) -> bool:
    if not params:
        return False
    value = params.get('collision', 0)
    if value not in (0, 1):
        raise ValueError(f'wanderer.low_plunge: collision must be 0 or 1, got {value}')
    return value == 1


def _absorb_a1_elements(
    candidates: tuple[str, ...],
    *,
    ascension: int,
    constellation: int,
    c4_element: str | None = None,
    rng=None,
) -> tuple[str, ...]:
    if ascension < 1:
        return ()
    absorbed: list[str] = []
    for elem in candidates:
        if elem in A1_ELEMENTS and elem not in absorbed:
            absorbed.append(elem)
            if len(absorbed) >= A1_MAX_ELEMENTS:
                break
    if constellation >= 4 and len(absorbed) >= 1:
        remaining = [e for e in A1_ELEMENTS if e not in absorbed]
        if remaining:
            if c4_element in remaining:
                chosen = c4_element
            elif rng is not None:
                chosen = remaining[min(len(remaining) - 1, int(rng() * len(remaining)))]
            else:
                chosen = remaining[0]
            absorbed.append(chosen)
            record_rule('c4', True, f'{C4_NAME}额外获得 {chosen}', element=chosen)
    return tuple(absorbed)


def exit_windfavored_state(state: WandererState, *, plunge_available: bool = True) -> WandererState:
    return state.model_copy(update={
        'windfavored': False,
        'points': 0,
        'max_points': INITIAL_POINTS,
        'a1_elements': (),
        'a1_electro_ready': True,
        'a4_active': False,
        'a4_prob': A4_BASE_PROB,
        'a4_ready': True,
        'c6_count': 0,
        'c6_ready': True,
        'plunge_available': plunge_available,
    })


def exit_windfavored_in_place(world, *, plunge_available: bool = True) -> WandererState | None:
    current = world.character_states.get(CHARACTER_ID)
    if not isinstance(current, WandererState):
        return None
    updated = exit_windfavored_state(current, plunge_available=plunge_available)
    world.character_states[CHARACTER_ID] = updated
    return updated


def collect_buffs(request, index: int) -> list[Buff]:
    if index != owner_index(request):
        return []
    state = wanderer_state(request)
    if not state.windfavored:
        return []
    buffs: list[Buff] = []
    if 'pyro' in state.a1_elements:
        buffs.append(_buff('a1', name=f'{A1_NAME}·火', attack_percent=A1_PYRO_ATK_PERCENT))
    if 'cryo' in state.a1_elements:
        buffs.append(_buff('a1', name=f'{A1_NAME}·冰', crit_rate=A1_CRYO_CRIT_RATE))
    return buffs


def _is_own_cast(request) -> bool:
    return 0 <= request.caster_index < len(request.party) and request.party[request.caster_index].character.id == CHARACTER_ID


def apply_hit_modifiers(request, resolution, context, effects) -> None:
    if not _is_own_cast(request):
        return
    state = wanderer_state(request)
    action_key = getattr(request.action, 'key', '')
    source_key = resolution.skill.source.key if resolution.skill.source else ''
    if action_key in WINDFAVORED_NORMALS and source_key != 'c6_extra':
        resolution.talent_multiplier *= DEFINITION.named_parameter('windfavored_normal_ratio', state.skill_level)
    elif action_key == 'windfavored_charged':
        resolution.talent_multiplier *= DEFINITION.named_parameter('windfavored_charged_ratio', state.skill_level)
    if resolution.skill.damage_type == 'burst' and state.burst_c2_bonus > 0:
        resolution.buffs.append(_buff('c2', name=C2_NAME, damage_bonus=state.burst_c2_bonus))
        record_rule('c2', True, '狂言·式乐五番伤害提升', bonus=state.burst_c2_bonus)


def build_effects(request: ActionRequest, *, rng=None) -> ActionEffects:
    key = request.action.key
    idx = owner_index(request)
    if idx is None:
        raise ValueError('Wanderer must be present in party')
    member = request.party[idx]
    asc = member.character.ascension
    cons = constellation_level(member.character, member.constellation)
    state = wanderer_state(request)
    inputs = wanderer_inputs(request)

    normal_level = DEFINITION.action_level(request, 'combat1')
    skill_level = DEFINITION.action_level(request, 'combat2')
    burst_level = DEFINITION.action_level(request, 'combat3')

    if key in BASIC_ATTACKS:
        return ActionEffects(
            damages=[factory(level=normal_level, level_mode='final') for factory in BASIC_ATTACKS[key]],
        )

    if key == 'low_plunge':
        if not state.plunge_available:
            raise ValueError('wanderer.low_plunge: only available after Windfavored state ends')
        collision = _plunge_collision_enabled(getattr(request.action, 'params', None))
        damages = []
        if collision:
            damages.append(plunge_collision(level=normal_level, level_mode='final'))
        damages.append(low_plunge(level=normal_level, level_mode='final'))
        state.plunge_available = False
        return ActionEffects(
            damages=damages,
            state_events=[StateEvent(source_id=CHARACTER_ID, key='wanderer.plunge', operation='clear')],
        )

    if key in WINDFAVORED_NORMALS or key == 'windfavored_charged':
        if not inputs.battle_managed:
            # 显式模式没有时间轴：0.1 / 0.2 秒门控按每个动作重置一次（同一动作内的多段只判定一次）。
            state.a1_electro_ready = state.a4_ready = state.c6_ready = True

    if key in WINDFAVORED_NORMALS:
        damages = []
        for factory in WINDFAVORED_NORMALS[key]:
            base = factory(level=normal_level, level_mode='final')
            damages.append(base.model_copy(update={
                'name': f'{WINDFAVORED_NORMAL_NAME} · {base.name}',
            }))
        return ActionEffects(damages=damages)

    if key == 'windfavored_charged':
        base = charged_attack(level=normal_level, level_mode='final')
        return ActionEffects(damages=[
            base.model_copy(update={
                'name': f'{WINDFAVORED_CHARGED_NAME} · {base.name}',
            }),
        ])

    if key == 'skill_exit' or (key == 'skill' and state.windfavored and not inputs.battle_managed):
        request.character_states[CHARACTER_ID] = exit_windfavored_state(state, plunge_available=True)
        record_rule('skill_exit', True, '主动结束优风倾姿状态')
        return ActionEffects(
            state_events=[
                StateEvent(source_id=CHARACTER_ID, key='wanderer.windfavored', operation='clear'),
                StateEvent(
                    source_id=CHARACTER_ID,
                    key='wanderer.plunge',
                    operation='refresh',
                    duration=PLUNGE_AVAILABLE_FRAMES / 60,
                ),
            ],
        )

    if key == 'skill':
        candidates = inputs.absorb_elements or state.absorb_elements
        absorbed = _absorb_a1_elements(
            candidates,
            ascension=asc,
            constellation=cons,
            c4_element=inputs.c4_element,
            rng=rng,
        )
        max_pts = INITIAL_POINTS + (A1_HYDRO_POINTS if 'hydro' in absorbed else 0)
        request.character_states[CHARACTER_ID] = state.model_copy(update={
            'windfavored': True,
            'points': max_pts,
            'max_points': max_pts,
            'skill_level': skill_level,
            'a1_elements': absorbed,
            'a1_electro_ready': True,
            'a4_active': False,
            'a4_prob': A4_BASE_PROB,
            'a4_ready': True,
            'c6_count': 0,
            'c6_ready': True,
            'plunge_available': False,
            'burst_c2_bonus': 0.0,
        })
        if absorbed:
            record_rule('a1', True, '拾玉得花元素强化', elements=list(absorbed))
        return ActionEffects(
            damages=[skill(level=skill_level, level_mode='final')],
            state_events=[StateEvent(
                source_id=CHARACTER_ID,
                key='wanderer.windfavored',
                operation='refresh',
                duration=WINDFAVORED_DURATION,
            )],
        )

    if key == 'windfavored_dash':
        if state.a4_active:
            c1_a4 = cons >= 1 and asc >= 1
            state.a4_active = False
            record_rule('a4_dash', True, '消耗倾落免费空中加速并发射风矢', c1=c1_a4)
            return ActionEffects(
                damages=[a4_arrow(c1=c1_a4) for _ in range(A4_ARROW_COUNT)],
            )
        state.points = max(0, state.points - DASH_POINT_COST)
        return ActionEffects()

    if key == 'windfavored_jump' or key.startswith('walk_'):
        return ActionEffects()

    if key in ('burst', 'windfavored_burst'):
        c2_bonus = 0.0
        if (key == 'windfavored_burst' or state.windfavored) and cons >= 2:
            c2_bonus = min((state.max_points - state.points) * C2_BURST_DMG_PER_POINT, C2_BURST_DMG_MAX)
        state.burst_c2_bonus = c2_bonus
        if key == 'windfavored_burst' and inputs.battle_managed:
            # gcsim WindfavoredBurst：施放时空居力清零，状态（及突破一增益）保留到下一个动作，
            # 由下一个动作按点数耗尽退出并计入下落延迟；切人时直接退出。
            state.points = 0
        return ActionEffects(
            damages=[burst(level=burst_level, level_mode='final') for _ in range(BURST_HITS)],
        )

    raise ValueError(f'Unsupported wanderer action: {key}')


def after_hit(request, resolution, context, effects, health_events, *, rng=None) -> None:
    if not _is_own_cast(request) or not context.hit:
        return
    idx = owner_index(request)
    if idx is None:
        return
    member = request.party[idx]
    asc = member.character.ascension
    cons = constellation_level(member.character, member.constellation)
    state = wanderer_state(request)
    inputs = wanderer_inputs(request)
    action_key = getattr(request.action, 'key', '')
    source_key = resolution.skill.source.key if resolution.skill.source else ''

    is_windfavored_attack = action_key in (
        'windfavored_normal_1',
        'windfavored_normal_2',
        'windfavored_normal_3',
        'windfavored_charged',
    )

    if is_windfavored_attack and state.windfavored:
        # A1 雷元素：普攻/重击命中恢复 0.8 能量（0.2s ICD）
        if asc >= 1 and 'electro' in state.a1_elements and state.a1_electro_ready:
            state.a1_electro_ready = False
            effects.energy_events.append(EnergyEvent(
                kind='direct_energy',
                source_id=CHARACTER_ID,
                target_id=CHARACTER_ID,
                amount=A1_ELECTRO_ENERGY,
                reason=f'{A1_NAME}·雷',
            ))
            record_rule('a1_electro', True, '拾玉得花·雷恢复元素能量', energy=A1_ELECTRO_ENERGY)

        # A4 倾落判定（0.1s ICD）：按帧战斗由 battle.py 在 resolved 阶段使用战斗 RNG 抽样；
        # 显式模式支持 trigger_a4 或概率 >= 1.0 确定性触发。
        if not inputs.battle_managed and asc >= 4 and not state.a4_active and state.a4_ready:
            if inputs.trigger_a4 is not None:
                procced = inputs.trigger_a4
            elif rng is not None:
                procced = rng() <= state.a4_prob
            else:
                procced = state.a4_prob >= 1.0
            state.a4_ready = False
            if procced:
                state.a4_active = True
                state.a4_prob = A4_BASE_PROB
                record_rule('a4', True, '获得倾落效果')
            else:
                state.a4_prob = min(1.0, state.a4_prob + A4_PROB_STEP)
                record_rule('a4', False, '未触发倾落，提升下次概率', next_prob=state.a4_prob)

        # C6：主动施放的空居·不生断命中时恢复空居力并追加 40% 伤害
        if cons >= 6 and action_key in WINDFAVORED_NORMALS and source_key != 'c6_extra' and state.points > 0:
            if state.c6_count < C6_MAX_PROCS and state.c6_ready and state.points < C6_POINT_THRESHOLD:
                state.c6_count += 1
                state.c6_ready = False
                state.points = min(state.max_points, state.points + C6_POINT_RESTORE)
                record_rule('c6_points', True, '六命恢复空居力', points=state.points, count=state.c6_count)

            ratio = DEFINITION.named_parameter('windfavored_normal_ratio', state.skill_level)
            c6_skill = DEFINITION.damage('c6_extra', 1, 'final').model_copy(update={
                'multiplier': resolution.skill.multiplier * ratio * C6_EXTRA_RATIO,
            })
            effects.followups.append(FollowupAction(
                source_id=CHARACTER_ID,
                reason=C6_NAME,
                phase='after_hit',
                skill=c6_skill,
            ))
            record_rule('c6_extra', True, '六命追加空居·不生断伤害')
        return

    # 显式模式下，状态内爆发最后一段命中后退出优风倾姿
    if (
        source_key in ('burst', 'windfavored_burst')
        and not inputs.battle_managed
        and state.windfavored
        and len(effects.damages) == BURST_HITS - 1
    ):
        request.character_states[CHARACTER_ID] = exit_windfavored_state(
            state, plunge_available=True,
        ).model_copy(update={'burst_c2_bonus': 0.0})

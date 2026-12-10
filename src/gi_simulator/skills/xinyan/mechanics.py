"""辛焱：热情拂扫、叛逆刮弦、护盾等级、突破与命座规则。"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
    FollowupAction,
    PeriodicEffect,
    SkillAction,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ShieldEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    burst_dot,
    burst_initial,
    charged_attack,
    charged_attack_final,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    plunge_collision,
    skill_dot,
    skill_swing,
)
from .definition import (
    A4_NAME,
    A4_PHYSICAL_DMG_BONUS,
    BURST_DOT_INTERVAL_FRAMES,
    BURST_NAME,
    C1_DURATION_SECONDS,
    C1_NAME,
    C2_CRIT_RATE_BONUS,
    C2_NAME,
    C4_DURATION_SECONDS,
    C4_NAME,
    C4_PHYSICAL_SHRED,
    C6_DEF_TO_ATK_RATIO,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    SHIELD_KEY,
    SKILL_DOT_INTERVAL_FRAMES,
    SKILL_NAME,
    SKILL_PARAMS,
)
from .models import XinyanState

ID = CHARACTER_ID
SOURCE = 'character:xinyan'
EXPIRY_KEYS = frozenset(('c1',))

NORMALS = frozenset(f'normal_attack_{step}' for step in range(1, 5))
BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3,),
    'normal_attack_4': (normal_attack_4,),
    'charged_attack': (charged_attack,),
    'charged_attack_final': (charged_attack_final,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> XinyanState | None:
    existing = request.character_states.get(ID)
    return existing if isinstance(existing, XinyanState) else None


def _origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    emit_trace(
        'character_mechanism',
        SOURCE,
        message,
        mechanism_id=f'{SOURCE}.{key}',
        status='triggered' if applied else 'skipped',
        owner_id=ID,
        **details,
    )


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, XinyanState())


def parse_skill_hits(params: dict[str, int], *, default: int = 1) -> int:
    unknown = set(params) - SKILL_PARAMS
    if unknown:
        raise ValueError(f'Xinyan skill does not accept parameters: {", ".join(sorted(unknown))}')
    hits = params.get('hits', default)
    if type(hits) is not int or hits < 0:
        raise ValueError(f'Xinyan skill hits param must be a non-negative integer, got {hits!r}')
    return hits


def resolve_shield_level(ascension: int, hits: int) -> int:
    """根据突破一与命中敌人数决定护盾等级（1~3）。"""
    lvl3_req = 2 if ascension >= 1 else 3
    lvl2_req = 1 if ascension >= 1 else 2
    if hits >= lvl3_req:
        return 3
    if hits >= lvl2_req:
        return 2
    return 1


def compute_shield_absorption(request: ActionRequest, member_index: int, skill_level: int, shield_level: int) -> float:
    """计算对应等级护盾的基础吸收量（不含护盾强效）。"""
    defense = resolve_member_stats(request, member_index)['defense']
    ratio = DEFINITION.named_parameter(f'shield_{shield_level}_def_ratio', skill_level)
    flat = DEFINITION.named_parameter(f'shield_{shield_level}_flat', skill_level)
    return ratio * defense + flat


def c4_applied_effect(duration: float = C4_DURATION_SECONDS) -> AppliedEffect:
    """四命「节奏的传染」：降低敌人 15% 物理抗性。"""
    return AppliedEffect(
        effect_id='xinyan.c4_shred',
        source_id=ID,
        target='enemy',
        duration=duration,
        origin=_origin('c4'),
        buff=_buff('c4', name=C4_NAME, elemental_resistance_shred={Element.NONE: C4_PHYSICAL_SHRED}),
    )


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])

    state = state_of(request)
    battle_managed = state is not None and state.battle_managed
    member = request.party[request.caster_index]
    cons = cons_of(member)

    if key == 'skill':
        params = getattr(request.action, 'params', None) or {}
        hits = parse_skill_hits(params, default=1)
        skill_level = DEFINITION.action_level(request, 'combat2')
        shield_level = resolve_shield_level(member.character.ascension, hits)
        effects = ActionEffects(damages=[skill_swing(level=skill_level, level_mode='final')])

        if not battle_managed:
            duration = DEFINITION.named_parameter('shield_duration', skill_level)
            absorption = compute_shield_absorption(request, request.caster_index, skill_level, shield_level)
            effects.emitted_events.append(
                ShieldEvent(
                    source_id=ID,
                    key=SHIELD_KEY,
                    element='pyro',
                    absorption=absorption,
                    duration=duration,
                )
            )
            if state is not None:
                state.shield_active = True
                state.shield_level = shield_level
            if shield_level == 3:
                effects.periodic_effects.append(
                    PeriodicEffect(
                        effect_id='xinyan.shield_dot',
                        source_id=ID,
                        name=f'{SKILL_NAME} · 三级护盾持续伤害',
                        target='enemy',
                        action=DEFINITION.action('shield_dot', skill_level, 'final'),
                        duration=duration,
                        interval=SKILL_DOT_INTERVAL_FRAMES / 60.0,
                        snapshot=False,
                    )
                )
            if cons >= 4 and hits > 0:
                effects.applied_effects.append(c4_applied_effect(C4_DURATION_SECONDS))
        return effects

    if key == 'burst':
        burst_level = DEFINITION.action_level(request, 'combat3')
        burst_duration = DEFINITION.named_parameter('burst_duration', burst_level)
        effects = ActionEffects(
            damages=[burst_initial(level=burst_level, level_mode='final')],
            periodic_effects=[
                PeriodicEffect(
                    effect_id='xinyan.riff_dot',
                    source_id=ID,
                    name=f'{BURST_NAME} · 火元素持续伤害',
                    target='enemy',
                    action=DEFINITION.action('riff_dot', burst_level, 'final'),
                    duration=burst_duration,
                    interval=BURST_DOT_INTERVAL_FRAMES / 60.0,
                    snapshot=False,
                )
            ],
        )
        if cons >= 2 and not battle_managed:
            skill_level = DEFINITION.action_level(request, 'combat2')
            shield_duration = DEFINITION.named_parameter('shield_duration', skill_level)
            absorption = compute_shield_absorption(request, request.caster_index, skill_level, 3)
            effects.emitted_events.append(
                ShieldEvent(
                    source_id=ID,
                    key=SHIELD_KEY,
                    element='pyro',
                    absorption=absorption,
                    duration=shield_duration,
                )
            )
            if state is not None:
                state.shield_active = True
                state.shield_level = 3
            effects.followups.extend([
                FollowupAction(
                    source_id=ID,
                    phase='after_cast',
                    skill=skill_dot(level=skill_level, level_mode='final'),
                    reason=C2_NAME,
                ),
                FollowupAction(
                    source_id=ID,
                    phase='after_cast',
                    skill=skill_dot(level=skill_level, level_mode='final'),
                    reason=C2_NAME,
                ),
            ])
        return effects

    if key == 'riff_dot':
        burst_level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(damages=[burst_dot(level=burst_level, level_mode='final')])

    if key == 'shield_dot':
        skill_level = DEFINITION.action_level(request, 'combat2')
        return ActionEffects(damages=[skill_dot(level=skill_level, level_mode='final')])

    if key == 'c2_pulse':
        skill_level = DEFINITION.action_level(request, 'combat2')
        return ActionEffects(
            damages=[
                skill_dot(level=skill_level, level_mode='final'),
                skill_dot(level=skill_level, level_mode='final'),
            ]
        )

    raise ValueError(f'Unsupported xinyan action: {key}')


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """突破四「…这才是摇滚！」：处于热情拂扫护盾保护下的当前场上角色物理伤害提高 15%。"""
    _, member = owner(request)
    if member is None or member.character.ascension < 4:
        return []
    state = state_of(request)
    if state is None or not state.shield_active:
        return []
    if index != request.active_index:
        return []
    return [_buff('a4', name=A4_NAME, elemental_damage_bonus={Element.NONE: A4_PHYSICAL_DMG_BONUS})]


def before_hit(request: ActionRequest, resolution, context, effects) -> None:
    if request.party[request.caster_index].character.id != ID:
        return
    member = request.party[request.caster_index]
    cons = cons_of(member)
    skill = resolution.skill

    # 二命：叛逆刮弦造成的物理伤害暴击率提升 100%
    if cons >= 2 and skill.damage_type == 'burst' and skill.element == Element.NONE:
        resolution.buffs.append(_buff('c2', name=C2_NAME, crit_rate=C2_CRIT_RATE_BONUS))
        record_rule('c2', True, f'{C2_NAME}：叛逆刮弦物理伤害暴击率提升 {C2_CRIT_RATE_BONUS:.0f}%')

    # 六命：进行重击时，基于防御力的 50% 获得攻击力加成
    if cons >= 6 and skill.damage_type == 'charged':
        defense = resolve_member_stats(request, request.caster_index)['defense']
        bonus_atk = defense * C6_DEF_TO_ATK_RATIO
        resolution.buffs.append(_buff('c6', name=C6_NAME, flat_attack=bonus_atk))
        record_rule('c6', True, f'{C6_NAME}：重击按防御力 50% 提高攻击力', bonus_atk=bonus_atk)


def after_hit(request: ActionRequest, resolution, context, effects, health_events) -> None:
    if request.party[request.caster_index].character.id != ID:
        return
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = state_of(request)
    source = getattr(resolution.skill, 'source', None)
    source_key = getattr(source, 'key', '')

    # 四命：热情拂扫挥舞伤害命中使敌人物理抗性降低 15%，持续 12 秒
    if cons >= 4 and source is not None and source.character_id == ID and source_key == 'skill_swing':
        effects.applied_effects.append(c4_applied_effect(C4_DURATION_SECONDS))
        record_rule('c4', True, f'{C4_NAME}：战技挥舞命中降低敌人 {C4_PHYSICAL_SHRED:.0f}% 物理抗性')

    # 一命：辛焱在前台造成暴击后 5 秒内普攻/重击攻速 +12%（每 5 秒至多触发一次）
    if (
        cons >= 1
        and request.caster_index == request.active_index
        and context.critical
        and state is not None
        and state.c1_icd_ready
    ):
        state.c1_active = True
        state.c1_icd_ready = False
        effects.state_events.append(
            StateEvent(
                source_id=ID,
                key='xinyan.c1',
                operation='refresh',
                duration=C1_DURATION_SECONDS,
            )
        )
        record_rule('c1', True, f'{C1_NAME}：前台暴击触发 5 秒普攻/重击攻速提升')


def expire_in_place(request: ActionRequest, name: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if name == 'c1':
        state.c1_active = False
        state.c1_icd_ready = True

"""辛焱的时间相关特例：
- 热情拂扫：第 0 帧快照防御力，第 15 帧挥舞命中产 4 颗火元素微粒（0.2 秒 ICD），第 28 帧形成护盾；
- 三级护盾周期火伤：护盾形成后每 2 秒触发，第 720 帧护盾到期后不再触发；
- 叛逆刮弦：第 57 帧起每 17 帧触发火元素持续伤害共 7 次；
- 二命：施放叛逆刮弦第 43 帧形成三级护盾，第 65、83 帧额外触发 2 次三级护盾火伤脉冲（第 1 帧锁面板）；
- 一命：前台暴击后 5 秒内普攻攻速 +12%（仅在普通攻击状态中生效，首段不加速）。
"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.watchers import normal_attack_ongoing
from gi_simulator.models.actions import ActionEffects, PeriodicEffect, SkillAction
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ShieldEndEvent, ShieldEvent
from .definition import (
    BURST_DOT_COUNT,
    BURST_DOT_FIRST_FRAME,
    BURST_DOT_INTERVAL_FRAMES,
    BURST_SHIELD_START_FRAME,
    C1_ATK_SPD_BONUS,
    C2_NAME,
    CHARACTER_ID,
    DEFINITION,
    SHIELD_KEY,
    SKILL_DOT_COUNT,
    SKILL_DOT_FIRST_FRAME,
    SKILL_DOT_INTERVAL_FRAMES,
    SKILL_NAME,
    SKILL_PARAMS,
    SKILL_PARTICLES,
    SKILL_PARTICLE_ICD_FRAMES,
    SKILL_SELF_AURA_FRAMES,
    SKILL_SHIELD_START_FRAME,
)
from .mechanics import (
    EXPIRY_KEYS,
    compute_shield_absorption,
    expire_in_place,
    parse_skill_hits,
    record_rule,
    resolve_shield_level,
)

ACTION_PARAMS = {
    'skill': SKILL_PARAMS,
}
TALENT_CATEGORIES = {
    'riff_dot': 'burst',
    'shield_dot': 'skill',
    'c2_pulse': 'skill',
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _skill_level(ctx) -> int:
    base_skill = ctx.member.talents.skill if ctx.member.talents is not None else 10
    return DEFINITION.talent_level('combat2', base_skill, _cons(ctx), 'base')


def battle_adapter() -> BattleAdapter:
    shield_cast_info: dict[int, tuple[float, int, int, float]] = {}

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def adjust_timing(ctx, key, previous, timing, origins):
        if key == 'skill':
            parse_skill_hits(ctx.action_params, default=1)

    def _spawn_shield(ctx, absorption: float, shield_level: int, skill_level: int, duration: float, reason: str):
        if ctx.state is not None:
            ctx.state.shield_active = True
            ctx.state.shield_level = shield_level
        effects = ActionEffects(
            emitted_events=[
                ShieldEvent(
                    source_id=CHARACTER_ID,
                    key=SHIELD_KEY,
                    element='pyro',
                    absorption=absorption,
                    duration=duration,
                )
            ]
        )
        if shield_level == 3:
            effects.periodic_effects.append(
                PeriodicEffect(
                    effect_id='xinyan.shield_dot',
                    source_id=CHARACTER_ID,
                    name=f'{SKILL_NAME} · 三级护盾持续伤害',
                    target='enemy',
                    action=DEFINITION.action('shield_dot', skill_level, 'final'),
                    duration=duration,
                    interval=SKILL_DOT_INTERVAL_FRAMES / 60.0,
                    snapshot=False,
                )
            )
        ctx.run_effects(effects, reason)
        record_rule('shield', True, f'{reason}形成 {shield_level} 级护盾', level=shield_level, absorption=absorption)

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        if key == 'skill':
            params = getattr(execution.action, 'params', None) or {}
            hits = parse_skill_hits(params, default=1)
            skill_level = _skill_level(ctx)
            shield_level = resolve_shield_level(ctx.member.character.ascension, hits)
            absorption = compute_shield_absorption(ctx.world, ctx.index, skill_level, shield_level)
            duration = DEFINITION.named_parameter('shield_duration', skill_level)
            shield_cast_info[execution.start] = (absorption, shield_level, skill_level, duration)
            ctx.apply_self_aura('pyro', SKILL_SELF_AURA_FRAMES)
            version = ctx.version('xinyan.skill_shield')
            ctx.schedule(
                execution.start + SKILL_SHIELD_START_FRAME,
                lambda s=execution.start, v=version: (
                    _spawn_shield(ctx, *shield_cast_info[s], SKILL_NAME)
                    if ctx.current('xinyan.skill_shield', v) and s in shield_cast_info
                    else None
                ),
            )
            return

        if key == 'burst' and _cons(ctx) >= 2:
            skill_level = _skill_level(ctx)
            absorption = compute_shield_absorption(ctx.world, ctx.index, skill_level, 3)
            duration = DEFINITION.named_parameter('shield_duration', skill_level)
            version = ctx.version('xinyan.c2_shield')
            ctx.schedule(
                execution.start + BURST_SHIELD_START_FRAME,
                lambda v=version, a=absorption, sl=skill_level, d=duration: (
                    _spawn_shield(ctx, a, 3, sl, d, C2_NAME)
                    if ctx.current('xinyan.c2_shield', v)
                    else None
                ),
            )
            # 二命额外 2 次三级护盾脉冲（第 65、83 帧命中，第 1 帧锁面板）
            ctx.schedule(
                execution.start,
                lambda sl=skill_level: ctx.start_action(
                    DEFINITION.action('c2_pulse', sl, 'final')
                ),
            )

    def configure_period(ctx, execution, effect, period):
        if effect.effect_id == 'xinyan.riff_dot':
            period.first = float(BURST_DOT_FIRST_FRAME)
            period.interval = float(BURST_DOT_INTERVAL_FRAMES)
            period.count = BURST_DOT_COUNT
        elif effect.effect_id == 'xinyan.shield_dot':
            period.first = float(SKILL_DOT_FIRST_FRAME)
            period.interval = float(SKILL_DOT_INTERVAL_FRAMES)
            period.count = SKILL_DOT_COUNT

    def allow_tick(ctx, key) -> bool:
        if key == 'xinyan.shield_dot':
            return (
                ctx.shield(SHIELD_KEY) is not None
                and ctx.state is not None
                and ctx.state.shield_level == 3
            )
        return True

    def resolved(ctx, execution, skill):
        source = getattr(skill, 'source', None)
        if source is None or source.character_id != CHARACTER_ID or source.key != 'skill_swing':
            return
        if not ctx.ready('xinyan.particle_icd'):
            return
        ctx.gate('xinyan.particle_icd', SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
        ctx.particles(SKILL_PARTICLES, 'pyro')

    def attack_speed(ctx) -> float:
        state = ctx.state
        if (
            state is not None
            and state.c1_active
            and normal_attack_ongoing(ctx)
            and ctx.foreground.actor == ctx.owner
        ):
            return C1_ATK_SPD_BONUS
        return 0.0

    def on_event(ctx, event) -> None:
        if isinstance(event, ShieldEvent) and event.shield_key == SHIELD_KEY:
            if ctx.state is not None:
                ctx.state.shield_active = True
            return
        if (
            isinstance(event, ShieldEndEvent)
            and event.key == SHIELD_KEY
            and event.reason in ('expired', 'broken')
            and ctx.state is not None
        ):
            ctx.state.shield_active = False
            ctx.state.shield_level = 0

    def expire_state(ctx, key, target) -> bool:
        name = key.removeprefix('xinyan.')
        if not key.startswith('xinyan.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=4,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        configure_period=configure_period,
        allow_tick=allow_tick,
        resolved=resolved,
        attack_speed=attack_speed,
        on_event=on_event,
        expire_state=expire_state,
    )

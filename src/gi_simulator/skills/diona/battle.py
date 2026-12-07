"""迪奥娜的时间相关特例：瞄准蓄力与飞行延迟、C4 缩短蓄力、战技护盾叠加、产球、爆发领域与 C1/C6。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, ShieldEvent
from .definition import (
    AIMED_C4_DURATION,
    AIMED_C4_HITMARK,
    AIMED_DURATIONS,
    AIMED_HITMARKS,
    AIM_PARAMS,
    BURST_TICK_COUNT,
    BURST_TICK_FIRST_FRAME,
    BURST_TICK_INTERVAL_FRAMES,
    C1_ENERGY,
    C1_NAME,
    C6_CHECK_END_FRAME,
    C6_CHECK_FIRST_FRAME,
    C6_CHECK_INTERVAL_FRAMES,
    C6_NAME,
    CHARACTER_ID,
    DEFAULT_TRAVEL,
    DEFINITION,
    NORMAL_PARAMS,
    SKILL_HOLD_CD_FRAMES,
    SKILL_HOLD_HITMARK,
    SKILL_HOLD_PAWS,
    SKILL_NAME,
    SKILL_PARAMS,
    SKILL_PARTICLE_CHANCE,
    SKILL_SELF_AURA_FRAMES,
    SKILL_TAP_CD_FRAMES,
    SKILL_TAP_HITMARK,
    SKILL_TAP_PAWS,
)
from .mechanics import (
    EXPIRY_KEYS,
    NORMALS,
    c6_applied_effect,
    compute_shield_absorption,
    expire_in_place,
    parse_aim_params,
    parse_skill_params,
    parse_travel,
    record_rule,
)

ACTION_PARAMS = {
    **{k: NORMAL_PARAMS for k in NORMALS},
    'aimed_shot': NORMAL_PARAMS,
    'charged_attack': AIM_PARAMS,
    'skill': SKILL_PARAMS,
    'skill_hold': SKILL_PARAMS,
}
TALENT_CATEGORIES = {
    'aimed_shot': 'normal',
    'field_tick': 'burst',
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def battle_adapter() -> BattleAdapter:
    # 记录每次施放战技在第 0 帧计算的护盾基础吸收量与来源帧
    skill_shields: dict[int, tuple[float, float]] = {}
    last_shield_src: int | None = None

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def adjust_timing(ctx, key, previous, timing, origins):
        params = ctx.action_params
        cons = _cons(ctx)

        if key in NORMALS:
            delta = parse_travel(params) - DEFAULT_TRAVEL
            if delta and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f + delta for f in timing.hit_frames]
            return

        if key == 'aimed_shot':
            travel = parse_travel(params)
            release = AIMED_HITMARKS[0]
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(release + travel)]
                timing.snapshot_frame = float(release)
                timing.hit_applications = {0: AttachmentConfig(aura_units=0.0)}
            return

        if key == 'charged_attack':
            hold, travel, _ = parse_aim_params(params)
            if hold == 1 and cons >= 4 and ctx.state is not None and ctx.state.burst_field_active:
                release = AIMED_C4_HITMARK
                duration = AIMED_C4_DURATION
            else:
                release = AIMED_HITMARKS[hold]
                duration = AIMED_DURATIONS[hold]

            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(duration)
            timing.transition_frames = {'dash': float(release), 'jump': float(release)}
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(release + travel)]
                timing.snapshot_frame = float(release)
                if hold == 1:
                    timing.hit_applications = {
                        0: AttachmentConfig(
                            aura_units=1.0,
                            icd_group='diona.aimed',
                            icd_frames=150.0,
                            icd_hits=3,
                        )
                    }
                else:
                    timing.hit_applications = {0: AttachmentConfig(aura_units=0.0)}
            return

        if key in ('skill', 'skill_hold'):
            default_hold = 1 if key == 'skill_hold' else 0
            hold, travel = parse_skill_params(params, default_hold=default_hold)
            if hold:
                paw_count = SKILL_HOLD_PAWS
                release = SKILL_HOLD_HITMARK
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames = 49.0
                hold_transitions = {
                    'normal': 36.0,
                    'charged': 49.0,
                    'skill': 49.0,
                    'burst': 37.0,
                    'dash': 31.0,
                    'jump': 31.0,
                    'swap': 29.0,
                }
                for t, val in hold_transitions.items():
                    if origins.get(f'transition_frames.{t}', 'builtin') == 'builtin':
                        timing.transition_frames[t] = val
                if origins.get('cooldown_start_frame') == 'builtin':
                    timing.cooldown_start_frame = float(SKILL_HOLD_HITMARK)
                if origins.get('cooldown_frames') == 'builtin':
                    timing.cooldown_frames = SKILL_HOLD_CD_FRAMES
            else:
                paw_count = SKILL_TAP_PAWS
                release = SKILL_TAP_HITMARK
                if origins.get('cooldown_start_frame') == 'builtin':
                    timing.cooldown_start_frame = float(SKILL_TAP_HITMARK)
                if origins.get('cooldown_frames') == 'builtin':
                    timing.cooldown_frames = SKILL_TAP_CD_FRAMES
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(travel + release - 5 + i) for i in range(paw_count)]
            return

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        if key in ('skill', 'skill_hold'):
            params = dict(getattr(execution.action, 'params', {}) or {})
            default_hold = 1 if key == 'skill_hold' else 0
            hold, _ = parse_skill_params(params, default_hold=default_hold)
            base_skill = ctx.member.talents.skill if ctx.member.talents is not None else 10
            skill_level = DEFINITION.talent_level('combat2', base_skill, _cons(ctx), 'base')
            absorption = compute_shield_absorption(ctx.world, skill_level, hold)
            dur_per_paw = DEFINITION.named_parameter('shield_duration_per_paw', skill_level)
            skill_shields[execution.start] = (absorption, dur_per_paw)
            return

        if key == 'burst' and _cons(ctx) >= 6:
            cast_frame = execution.start

            def check_c6(offset: int):
                if ctx.state is None or not ctx.state.burst_field_active:
                    return
                eff = c6_applied_effect(ctx.world, ctx.world.active_index)
                ctx.run_effects(ActionEffects(applied_effects=[eff]), C6_NAME)
                next_offset = offset + C6_CHECK_INTERVAL_FRAMES
                if next_offset <= C6_CHECK_END_FRAME:
                    ctx.schedule(cast_frame + next_offset, lambda o=next_offset: check_c6(o))

            ctx.schedule(cast_frame + C6_CHECK_FIRST_FRAME, lambda: check_c6(C6_CHECK_FIRST_FRAME))

    def configure_period(ctx, execution, effect, period):
        if effect.effect_id == 'diona.field_tick':
            period.first = float(BURST_TICK_FIRST_FRAME)
            period.interval = float(BURST_TICK_INTERVAL_FRAMES)
            period.count = BURST_TICK_COUNT

    def expire_period(ctx, key):
        if key == 'diona.field_tick' and _cons(ctx) >= 1:
            ctx.run_effects(
                ActionEffects(
                    energy_events=[
                        EnergyEvent(
                            kind='direct_energy',
                            source_id=CHARACTER_ID,
                            target_id=CHARACTER_ID,
                            amount=C1_ENERGY,
                            reason=C1_NAME,
                        )
                    ]
                ),
                C1_NAME,
            )
            record_rule('c1', True, '一命爆发结束恢复元素能量', energy=C1_ENERGY)

    def resolved(ctx, execution, skill):
        nonlocal last_shield_src
        source = skill.source
        if source is None or source.character_id != CHARACTER_ID or source.key != 'icy_paw':
            return
        # 每只猫爪命中：80% 概率产 1 颗冰元素微粒
        if ctx.random() < SKILL_PARTICLE_CHANCE:
            ctx.particles(1, 'cryo')

        # 护盾生成与延长
        shd_hp, dur_per_paw = skill_shields.get(execution.start, (0.0, 2.4))
        existing = ctx.shield('diona.skill')
        if existing is None:
            hp = shd_hp
            duration_sec = dur_per_paw
        else:
            hp = existing.hp if last_shield_src == execution.start else shd_hp
            remaining_sec = max(0.0, (existing.expires - ctx.frame) / 60.0)
            duration_sec = min(5.0 * dur_per_paw, remaining_sec + dur_per_paw)
        last_shield_src = execution.start
        ctx.run_effects(
            ActionEffects(
                emitted_events=[
                    ShieldEvent(
                        source_id=CHARACTER_ID,
                        key='diona.skill',
                        element='cryo',
                        absorption=hp,
                        duration=duration_sec,
                    )
                ]
            ),
            SKILL_NAME,
        )
        ctx.apply_self_aura('cryo', SKILL_SELF_AURA_FRAMES)

    def expire_state(ctx, key, target):
        name = key.removeprefix('diona.')
        if not key.startswith('diona.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=5,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        configure_period=configure_period,
        expire_period=expire_period,
        resolved=resolved,
        expire_state=expire_state,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
    )

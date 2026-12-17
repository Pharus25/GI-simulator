"""绮良良的时间相关特例：长按猫箱急件、护盾叠加、突破一、猫草豆蔻与四命协同。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .actions import c4_cardamom, cardamom
from .definition import (
    A1_MAX_STACKS, A1_NAME, A1_STACK_ICD_FRAMES, BURST_DEFAULT_HITS, BURST_DEFAULT_MINE_DELAY,
    BURST_MINE_EXPIRE_FRAME, BURST_MINE_EXPIRE_INTERVAL, BURST_MINE_SNAPSHOT, BURST_PARAMS,
    C2_SHIELD_KEY, C4_ICD_FRAMES, C4_NAME, CHARACTER_ID, DEFINITION, SHIELD_KEY, SHIELD_NAME,
    SKILL_HOLD_BASE_CD, SKILL_HOLD_CD_OFFSET, SKILL_HOLD_KICK_OFFSET, SKILL_KICK_PARTICLE_ICD,
    SKILL_MAX_HOLD_FRAMES, SKILL_PARAMS, SKILL_PRESS_HITMARK, SKILL_PRESS_PARTICLES,
    SKILL_ROLL_PARTICLE_ICD, SKILL_ROLL_PARTICLES, SKILL_SELF_AURA_FRAMES, SKILL_SHIELD_DELAY_FRAMES,
    SKILL_SHIELD_FRAME, SKILL_SHORT_HOLD_CD_FRAMES, SKILL_SHORT_HOLD_CD_START,
    SKILL_SHORT_HOLD_KICK_FRAME, SKILL_SHORT_HOLD_PARCEL_FRAME,
)
from .mechanics import a1_shield_event, burst_cardamom_count, parcel_hit_frames, skill_shield_event
from .models import KiraraInputs, KiraraState

_SHORT_HOLD_TRANSITIONS = {
    'normal': 72.0,
    'charged': 79.0,
    'skill': 75.0,
    'burst': 74.0,
    'dash': 74.0,
    'jump': 74.0,
    'swap': 72.0,
}


def _skill_level(ctx) -> int:
    from gi_simulator.skills import team_skill_bonus
    base = ctx.member.talents.skill if ctx.member.talents is not None else 10
    return DEFINITION.talent_level(
        'combat2',
        base,
        constellation_level(ctx.member.character, ctx.member.constellation),
        'base',
        team_bonus=team_skill_bonus(ctx.world),
    )


def _burst_level(ctx) -> int:
    base = ctx.member.talents.burst if ctx.member.talents is not None else 10
    return DEFINITION.talent_level(
        'combat3',
        base,
        constellation_level(ctx.member.character, ctx.member.constellation),
        'base',
    )


def _parse_skill_hold(key: str, params: dict[str, int]) -> tuple[int, int]:
    """返回 (hold, short_hold)；均非零时 short_hold 优先（与 gcsim 一致）。"""
    short_hold = 1 if params.get('short_hold', 0) != 0 else 0
    hold = params.get('hold', 0)
    if key == 'skill_hold' and hold <= 0 and short_hold == 0:
        short_hold = 1
    if hold > SKILL_MAX_HOLD_FRAMES:
        hold = SKILL_MAX_HOLD_FRAMES
    return hold, short_hold


def _apply_short_hold_timing(timing, origins) -> None:
    if origins.get('duration_frames') == 'builtin':
        timing.duration_frames = 79.0
    if origins.get('hit_frames') == 'builtin':
        timing.hit_frames = [float(SKILL_SHORT_HOLD_PARCEL_FRAME), float(SKILL_SHORT_HOLD_KICK_FRAME)]
    if origins.get('snapshot_frame') in (None, 'builtin'):
        timing.snapshot_frame = 0.0
    if origins.get('cooldown_start_frame') == 'builtin':
        timing.cooldown_start_frame = float(SKILL_SHORT_HOLD_CD_START)
    if origins.get('cooldown_frames') == 'builtin':
        timing.cooldown_frames = float(SKILL_SHORT_HOLD_CD_FRAMES)
    for tr, val in _SHORT_HOLD_TRANSITIONS.items():
        if origins.get(f'transition_frames.{tr}') == 'builtin':
            timing.transition_frames[tr] = val
    timing.icd_group = 'skill_hold'
    timing.icd_frames = 150.0
    timing.icd_hits = 3
    timing.hit_applications = {1: AttachmentConfig(icd_frames=0), **timing.hit_applications}


def _apply_hold_timing(timing, origins, hold: int) -> None:
    hits = parcel_hit_frames(hold, 0) + [SKILL_HOLD_KICK_OFFSET + hold]
    if origins.get('duration_frames') == 'builtin':
        timing.duration_frames = float(68 + hold)
    if origins.get('hit_frames') == 'builtin':
        timing.hit_frames = [float(f) for f in hits]
    if origins.get('snapshot_frame') in (None, 'builtin'):
        timing.snapshot_frame = 0.0
    if origins.get('cooldown_start_frame') == 'builtin':
        timing.cooldown_start_frame = float(SKILL_HOLD_CD_OFFSET + hold)
    if origins.get('cooldown_frames') == 'builtin':
        timing.cooldown_frames = float(SKILL_HOLD_BASE_CD + (hold // 30) * 12)
    hold_transitions = {
        'normal': float(59 + hold),
        'charged': float(68 + hold),
        'skill': float(62 + hold),
        'burst': float(63 + hold),
        'dash': float(62 + hold),
        'jump': float(63 + hold),
        'swap': float(63 + hold),
    }
    for tr, val in hold_transitions.items():
        if origins.get(f'transition_frames.{tr}') == 'builtin':
            timing.transition_frames[tr] = val
    timing.icd_group = 'skill_hold'
    timing.icd_frames = 150.0
    timing.icd_hits = 3
    last_idx = len(hits) - 1
    timing.hit_applications = {last_idx: AttachmentConfig(icd_frames=0), **timing.hit_applications}


def adjust_timing(ctx, key, previous, timing, origins):
    del previous
    if key not in ('skill', 'skill_hold'):
        return
    hold, short_hold = _parse_skill_hold(key, ctx.action_params)
    if short_hold:
        _apply_short_hold_timing(timing, origins)
    elif hold > 0:
        _apply_hold_timing(timing, origins, hold)


def battle_adapter():
    burst_snap = None

    def initialize(ctx, provided):
        if not provided:
            ctx.world.character_states[CHARACTER_ID] = KiraraState()

    def prepare_inputs(ctx, execution):
        if execution.actor == CHARACTER_ID and getattr(execution.action, 'key', '') in ('skill', 'skill_hold'):
            ctx.world.character_inputs[CHARACTER_ID] = KiraraInputs(defer_shield=True)

    def _spawn_skill_shield(ctx, skill_level: int):
        current = ctx.shield(SHIELD_KEY)
        existing_hp = current.hp if current is not None else 0.0
        ev = skill_shield_event(ctx.world, skill_level, existing_hp=existing_hp)
        ctx.run_effects(ActionEffects(emitted_events=[ev]), SHIELD_NAME)

    def _spawn_a1_shield(ctx, skill_level: int):
        state = ctx.state
        if state is None:
            return
        state.parcel_active = False
        if ctx.member.character.ascension < 1 or state.a1_stacks <= 0:
            state.a1_stacks = 0
            return
        stacks = state.a1_stacks
        state.a1_stacks = 0
        current = ctx.shield(SHIELD_KEY)
        existing_hp = current.hp if current is not None else 0.0
        ev = a1_shield_event(ctx.world, skill_level, stacks, existing_hp=existing_hp)
        if ev is not None:
            ctx.run_effects(ActionEffects(emitted_events=[ev]), A1_NAME)

    def sample_cast(ctx, execution):
        nonlocal burst_snap
        if execution.actor != CHARACTER_ID:
            return
        key = getattr(execution.action, 'key', '')
        params = getattr(execution.action, 'params', {})
        start = execution.start

        if key in ('skill', 'skill_hold'):
            skill_level = _skill_level(ctx)
            hold, short_hold = _parse_skill_hold(key, params)
            if short_hold or hold > 0:
                if ctx.state is not None:
                    ctx.state.a1_stacks = 0
                    ctx.state.parcel_active = True
                ctx.schedule(
                    start + SKILL_SHIELD_FRAME,
                    lambda: ctx.apply_self_aura('dendro', SKILL_SELF_AURA_FRAMES, 1),
                )
                ctx.schedule(
                    start + SKILL_SHIELD_FRAME + SKILL_SHIELD_DELAY_FRAMES,
                    lambda lvl=skill_level: _spawn_skill_shield(ctx, lvl),
                )
                a1_frame = (SKILL_SHORT_HOLD_CD_START - 1) if short_hold else (SKILL_HOLD_CD_OFFSET + hold)
                ctx.schedule(
                    start + a1_frame + SKILL_SHIELD_DELAY_FRAMES,
                    lambda lvl=skill_level: _spawn_a1_shield(ctx, lvl),
                )
            else:
                ctx.schedule(
                    start + SKILL_PRESS_HITMARK,
                    lambda: ctx.apply_self_aura('dendro', SKILL_SELF_AURA_FRAMES, 1),
                )
                ctx.schedule(
                    start + SKILL_PRESS_HITMARK + SKILL_SHIELD_DELAY_FRAMES,
                    lambda lvl=skill_level: _spawn_skill_shield(ctx, lvl),
                )

        elif key == 'burst':
            burst_level = _burst_level(ctx)
            total = burst_cardamom_count(ctx.world)
            if ctx.state is not None:
                ctx.state.cardamoms = total
            hits = params.get('hits', BURST_DEFAULT_HITS)
            hits = max(0, min(hits, total))
            mine_delay = max(0, params.get('mine_delay', BURST_DEFAULT_MINE_DELAY))
            card_skill = cardamom(level=burst_level, level_mode='final')
            burst_snap = None
            version = ctx.version('burst')

            def take_snap():
                nonlocal burst_snap
                if ctx.current('burst', version):
                    burst_snap = ctx.freeze_stats(execution)

            ctx.schedule(start + BURST_MINE_SNAPSHOT, take_snap, priority=0)

            if hits > 0:
                def fire_hits():
                    if not ctx.current('burst', version):
                        return
                    for _ in range(hits):
                        ctx.start_action(card_skill, snapshot=burst_snap)
                    if ctx.state is not None:
                        ctx.state.cardamoms = max(0, ctx.state.cardamoms - hits)

                ctx.schedule(start + mine_delay, fire_hits)

            remaining = total - hits
            for i in range(remaining):
                def fire_expire():
                    if not ctx.current('burst', version):
                        return
                    ctx.start_action(card_skill, snapshot=burst_snap)
                    if ctx.state is not None:
                        ctx.state.cardamoms = max(0, ctx.state.cardamoms - 1)

                ctx.schedule(start + BURST_MINE_EXPIRE_FRAME + i * BURST_MINE_EXPIRE_INTERVAL, fire_expire)

    def resolved(ctx, execution, skill):
        del execution
        source = skill.source
        if source is None or source.character_id != CHARACTER_ID:
            return
        if source.key in ('skill_kick', 'skill_flipclaw'):
            if ctx.ready('kick_particle'):
                ctx.gate('kick_particle', SKILL_KICK_PARTICLE_ICD, inclusive=True)
                ctx.particles(SKILL_PRESS_PARTICLES, 'dendro')
        elif source.key == 'skill_parcel_hit':
            if ctx.ready('roll_particle'):
                ctx.gate('roll_particle', SKILL_ROLL_PARTICLE_ICD, inclusive=True)
                ctx.particles(SKILL_ROLL_PARTICLES, 'dendro')
            if (
                ctx.member.character.ascension >= 1
                and ctx.state is not None
                and ctx.state.a1_stacks < A1_MAX_STACKS
                and ctx.ready('a1_stack')
            ):
                ctx.gate('a1_stack', A1_STACK_ICD_FRAMES, inclusive=True)
                ctx.state.a1_stacks += 1

    def observe_hit(ctx, execution, skill):
        if constellation_level(ctx.member.character, ctx.member.constellation) < 4:
            return
        if execution.actor != ctx.active_id:
            return
        if skill.damage_type not in ('normal', 'charged', 'plunge'):
            return
        active = ctx.active_id
        s1 = ctx.shield(SHIELD_KEY)
        s2 = ctx.shield(C2_SHIELD_KEY)
        protected = (s1 is not None and s1.guards(active, active)) or (
            s2 is not None and s2.guards(active, active)
        )
        if not protected or not ctx.ready('c4_cardamom'):
            return
        ctx.gate('c4_cardamom', C4_ICD_FRAMES, inclusive=True)
        ctx.start_action(c4_cardamom())

    return BattleAdapter(
        normal_count=4,
        initialize=initialize,
        adjust_timing=adjust_timing,
        action_params={
            'skill': SKILL_PARAMS,
            'skill_hold': SKILL_PARAMS,
            'burst': BURST_PARAMS,
        },
        prepare_inputs=prepare_inputs,
        sample_cast=sample_cast,
        resolved=resolved,
        observe_hit=observe_hit,
    )

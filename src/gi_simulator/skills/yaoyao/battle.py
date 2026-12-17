"""瑶瑶的时间相关特例：月桂召唤与投掷节奏、桂子仙机退场解除、突破一/四、二命与六命大萝卜。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from .actions import cast_adeptal_radish, cast_mega_radish, cast_skill_radish
from .definition import (
    A1_TICK_INTERVAL_FRAMES,
    A4_DURATION_FRAMES,
    A4_NAME,
    A4_TICK_INTERVAL_FRAMES,
    BURST_DURATION_FRAMES,
    BURST_JUMP_SPAWN_FRAMES,
    BURST_MAX_JUMPING,
    C6_NAME,
    C6_THROW_INDICES,
    CHARACTER_ID,
    RADISH_TARGET_PLAYER_HP_RATIO,
    RADISH_TRAVEL_FRAMES,
    SKILL_DURATION_FRAMES,
    SKILL_FIRST_THROW_OFFSET,
    SKILL_MAX_THROWING,
    SKILL_PARTICLE_ICD_FRAMES,
    SKILL_SPAWN_FRAME,
    SKILL_THROW_INTERVAL_FRAMES,
)
from .models import YaoyaoInputs
from .mechanics import (
    EXPIRY_KEYS,
    a4_healing_effect,
    c6_mega_radish_healing_effect,
    expire_in_place,
)


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _ascension(ctx) -> int:
    return ctx.member.character.ascension


def _radish_inputs(ctx, *, toward_party: bool | None = None) -> dict:
    """投掷时决定萝卜落点（gcsim yuegui.go throw）：场上角色生命值不高于 70% 时砸向角色，否则砸向敌人。"""
    if toward_party is None:
        health = ctx.world.health_states.get(ctx.active_id)
        toward_party = health is None or health.current <= RADISH_TARGET_PLAYER_HP_RATIO * health.maximum
    return {CHARACTER_ID: YaoyaoInputs(radish_hits_party=toward_party)}


def battle_adapter() -> BattleAdapter:
    throwing_yueguis: list[dict] = []
    jumping_yueguis: list[dict] = []
    burst_version = 0
    a4_versions: dict[object, int] = {}
    a4_expires: dict[object, int] = {}

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def end_burst(ctx, expected_version: int) -> None:
        nonlocal burst_version
        if burst_version != expected_version:
            return
        burst_version += 1
        for yg in jumping_yueguis:
            yg['alive'] = False
        jumping_yueguis.clear()
        if ctx.state is not None:
            ctx.state.adeptal_legacy_active = False
            ctx.state.jumping_count = 0

    def adjust_timing(ctx, key, previous, timing, origins):
        if key == 'skill_radish' and ctx.state is not None and ctx.state.adeptal_legacy_active:
            timing.icd_group = 'yaoyao.burst_radish'
            timing.icd_frames = 90.0
            timing.icd_sequence = [1.0, 0.0, 0.0, 0.0, 0.0, 0.0]

    def sample_cast(ctx, execution):
        nonlocal burst_version
        key = getattr(execution.action, 'key', '')
        cast_frame = execution.start

        if key == 'skill':
            def spawn_throwing():
                if len(throwing_yueguis) >= SKILL_MAX_THROWING:
                    oldest = throwing_yueguis.pop(0)
                    oldest['alive'] = False
                snap = capture_stat_snapshot(ctx.world, ctx.index)
                expires = ctx.frame + SKILL_DURATION_FRAMES
                yg = {'alive': True, 'snap': snap, 'throws': 0, 'expires': expires}
                throwing_yueguis.append(yg)
                if ctx.state is not None:
                    ctx.state.throwing_count = len(throwing_yueguis)

                def expire_throwing():
                    if not yg['alive']:
                        return
                    yg['alive'] = False
                    if yg in throwing_yueguis:
                        throwing_yueguis.remove(yg)
                    if ctx.state is not None:
                        ctx.state.throwing_count = len(throwing_yueguis)

                def throw_once():
                    if not yg['alive'] or ctx.frame >= yg['expires']:
                        return
                    idx = yg['throws']
                    yg['throws'] += 1
                    next_frame = ctx.frame + SKILL_THROW_INTERVAL_FRAMES
                    if next_frame < yg['expires']:
                        ctx.schedule(next_frame, throw_once)

                    inputs = _radish_inputs(ctx)
                    ctx.schedule(
                        ctx.frame + RADISH_TRAVEL_FRAMES - 1,
                        lambda s=yg['snap'], i=inputs: ctx.start_action(cast_skill_radish(), snapshot=s, inputs=i),
                    )
                    if _cons(ctx) >= 6 and idx in C6_THROW_INDICES:
                        ctx.start_action(cast_mega_radish(), snapshot=yg['snap'])

                ctx.schedule(expires, expire_throwing)
                ctx.schedule(ctx.frame + SKILL_FIRST_THROW_OFFSET, throw_once)

            ctx.schedule(cast_frame + SKILL_SPAWN_FRAME, spawn_throwing)
            return

        if key == 'burst':
            burst_version += 1
            my_burst = burst_version
            ctx.schedule(cast_frame + BURST_DURATION_FRAMES, lambda v=my_burst: end_burst(ctx, v))

            for offset in BURST_JUMP_SPAWN_FRAMES:
                def spawn_jumping(v=my_burst):
                    if burst_version != v or ctx.state is None or not ctx.state.adeptal_legacy_active:
                        return
                    if len(jumping_yueguis) >= BURST_MAX_JUMPING:
                        return
                    snap = capture_stat_snapshot(ctx.world, ctx.index)
                    yg = {'alive': True, 'snap': snap}
                    jumping_yueguis.append(yg)
                    ctx.state.jumping_count = len(jumping_yueguis)

                    def throw_jump():
                        if not yg['alive'] or burst_version != v or ctx.state is None or not ctx.state.adeptal_legacy_active:
                            return
                        ctx.schedule(ctx.frame + SKILL_THROW_INTERVAL_FRAMES, throw_jump)
                        inputs = _radish_inputs(ctx)
                        ctx.schedule(
                            ctx.frame + RADISH_TRAVEL_FRAMES - 1,
                            lambda s=yg['snap'], i=inputs: ctx.start_action(cast_adeptal_radish(), snapshot=s, inputs=i),
                        )

                    ctx.schedule(ctx.frame + SKILL_FIRST_THROW_OFFSET, throw_jump)

                ctx.schedule(cast_frame + offset, spawn_jumping)

            if _ascension(ctx) >= 1:
                def a1_tick(v=my_burst):
                    if burst_version != v or ctx.state is None or not ctx.state.adeptal_legacy_active:
                        return
                    current = ctx.foreground
                    if current is not None and current.actor == ctx.owner and current.key in ('dash', 'jump') and ctx.frame <= current.end:
                        ctx.schedule(
                            ctx.frame + RADISH_TRAVEL_FRAMES - 1,
                            lambda: (
                                ctx.start_action(
                                    cast_adeptal_radish(),
                                    snapshot=capture_stat_snapshot(ctx.world, ctx.index),
                                    # 突破一的萝卜总砸向敌人（gcsim a1Throw）。
                                    inputs=_radish_inputs(ctx, toward_party=False),
                                )
                                if (ctx.state is not None and ctx.state.adeptal_legacy_active)
                                else None
                            ),
                        )
                    ctx.schedule(ctx.frame + A1_TICK_INTERVAL_FRAMES, lambda: a1_tick(v))

                ctx.schedule(cast_frame + A1_TICK_INTERVAL_FRAMES, lambda: a1_tick(my_burst))

    def before_switch(ctx):
        if ctx.state is not None and ctx.state.adeptal_legacy_active:
            end_burst(ctx, burst_version)

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != CHARACTER_ID:
            return
        action_key = getattr(execution.action, 'key', '')

        if action_key == 'skill_radish' and ctx.ready('skill_particles'):
            ctx.gate('skill_particles', SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
            ctx.particles(1, 'dendro')

        inputs = execution.inputs.get(CHARACTER_ID)
        hits_party = inputs.radish_hits_party if isinstance(inputs, YaoyaoInputs) else True
        if action_key in ('skill_radish', 'adeptal_radish') and _ascension(ctx) >= 4 and hits_party:
            target_id = ctx.active_id
            target_idx = ctx.world.active_index
            src_frame = ctx.frame
            a4_versions[target_id] = src_frame
            a4_expires[target_id] = src_frame + A4_DURATION_FRAMES

            def a4_tick():
                if a4_versions.get(target_id) != src_frame or ctx.frame > a4_expires.get(target_id, -1):
                    return
                ctx.run_effects(ActionEffects(healings=[a4_healing_effect(target_idx)]), A4_NAME)
                if ctx.frame + A4_TICK_INTERVAL_FRAMES <= a4_expires[target_id]:
                    ctx.schedule(ctx.frame + A4_TICK_INTERVAL_FRAMES, a4_tick)

            ctx.schedule(src_frame + A4_TICK_INTERVAL_FRAMES, a4_tick)

        if action_key == 'mega_radish':
            ctx.run_effects(ActionEffects(healings=[c6_mega_radish_healing_effect()]), C6_NAME)

    def expire_state(ctx, key, target):
        name = key.removeprefix('yaoyao.')
        if not key.startswith('yaoyao.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=4,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        before_switch=before_switch,
        resolved=resolved,
        expire_state=expire_state,
    )

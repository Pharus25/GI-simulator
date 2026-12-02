"""阿贝多的时间相关特例：阳华第 0 帧锁面板与第 25 帧生成/重置间隔、刹那之花 1 帧延迟与 67% 产球、
爆发第 75 帧突破四与生灭之花（单目标首朵必中 + 6 朵 11/40 命中，沿用阳华锁面板、二命重算防御力）、
四命 / 六命 18 帧周期施加 1 秒效果、下落碰撞参数。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .definition import (DEFINITION, A4_NAME, C4_NAME, C6_NAME, C2_DEF_RATIO,
                         SKILL_HITMARK, SKILL_DURATION_FRAMES, BLOSSOM_DELAY_FRAMES,
                         PARTICLE_CHANCE, PARTICLE_GATE_FRAMES, BURST_HITMARK,
                         FATAL_BLOSSOM_COUNT, FATAL_BLOSSOM_FIRST_FRAME, FATAL_BLOSSOM_INTERVAL,
                         FATAL_BLOSSOM_RANDOM_HIT, FIELD_BUFF_INTERVAL, FIELD_BUFF_DURATION,
                         PLUNGE_COLLISION_FRAME, PLUNGE_PARAMS)
from .mechanics import (ID, EXPIRY_KEYS, a4_effects, c4_effect, c6_effect,
                        expire_in_place, plunge_collision_enabled)

ACTION_PARAMS = {'low_plunge': PLUNGE_PARAMS, 'high_plunge': PLUNGE_PARAMS}
TALENT_CATEGORIES = {'transient_blossom': 'skill', 'fatal_blossom': 'burst'}


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _talent_level(ctx, slot: str) -> int:
    attr = {'combat1': 'normal', 'combat2': 'skill', 'combat3': 'burst'}[slot]
    base = getattr(ctx.member.talents, attr) if ctx.member.talents is not None else 10
    return DEFINITION.talent_level(slot, base, _cons(ctx), 'base')


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, 'key', '') or (act.source.key if getattr(act, 'source', None) else '')


def battle_adapter():
    skill_snap = None
    prior_isotoma = False
    prior_blossom_ready = True
    cast_start = 0

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def adjust_timing(ctx, key, previous, timing, origins):
        if key in ('low_plunge', 'high_plunge') and plunge_collision_enabled(ctx.action_params):
            if origins.get('hit_frames') == 'builtin':
                plunge_hit = timing.hit_frames[-1]
                timing.hit_frames = [float(PLUNGE_COLLISION_FRAME), plunge_hit]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0, icd_frames=0),
                    1: AttachmentConfig(aura_units=1, icd_frames=0, blunt=True),
                }

    def sample_cast(ctx, execution):
        nonlocal skill_snap, prior_isotoma, prior_blossom_ready, cast_start
        key = _action_key(execution)
        if key == 'skill':
            # gcsim：战技第 0 帧同时锁定初始、刹那之花与生灭之花面板；第 25 帧阳华成形前保留旧阳华与旧间隔。
            skill_snap = ctx.freeze_stats(execution)
            cast_start = execution.start
            if ctx.state is not None:
                prior_isotoma = ctx.state.isotoma_active
                prior_blossom_ready = ctx.state.blossom_ready
        elif key == 'transient_blossom':
            if skill_snap is not None and execution.snapshot is None:
                execution.snapshot = skill_snap
        elif key == 'burst':
            start = execution.start
            burst_level = _talent_level(ctx, 'combat3')
            version = ctx.version('burst_hitmark')

            def on_burst_hitmark():
                if not ctx.current('burst_hitmark', version):
                    return
                a4 = a4_effects(ctx.world)
                if a4:
                    ctx.run_effects(ActionEffects(applied_effects=a4), A4_NAME)
                state = ctx.state
                if state is None or not state.isotoma_active:
                    return
                if _cons(ctx) >= 2:
                    if state.c2_burst_stacks > 0:
                        live_def = resolve_member_stats(ctx.world, ctx.index)['defense']
                        state.c2_flat_damage = live_def * state.c2_burst_stacks * C2_DEF_RATIO
                    else:
                        state.c2_flat_damage = 0.0
                blossom_skill = DEFINITION.damage('fatal_blossom', burst_level, 'final')
                blossom_snap = skill_snap
                for i in range(FATAL_BLOSSOM_COUNT):
                    if i > 0 and ctx.random() >= FATAL_BLOSSOM_RANDOM_HIT:
                        ctx.log('miss', action='fatal_blossom', blossom_index=i)
                        continue
                    ctx.schedule(
                        start + FATAL_BLOSSOM_FIRST_FRAME + i * FATAL_BLOSSOM_INTERVAL,
                        lambda s=blossom_skill, snap=blossom_snap: ctx.start_action(s, snapshot=snap),
                    )

            # priority=2：排在同帧（第 75 帧）的爆发初始命中之后（同 gcsim QueueAttack 先于 Tasks.Add）。
            ctx.schedule(start + BURST_HITMARK, on_burst_hitmark, priority=2)

    def state_event(ctx, event):
        if event.source_id != ID:
            return False
        if event.key == 'albedo.blossom_icd' and event.operation == 'clear':
            # 刹那之花 2 秒间隔在第 25 帧阳华成形时才重置（同 gcsim）。
            return True
        if event.key != 'albedo.isotoma' or event.operation != 'refresh':
            return False
        state = ctx.state
        if state is not None:
            state.isotoma_active = prior_isotoma
            state.blossom_ready = prior_blossom_ready
        start = cast_start
        spawn_version = ctx.version('isotoma_spawn')

        def activate():
            if not ctx.current('isotoma_spawn', spawn_version) or ctx.state is None:
                return
            version = ctx.version('isotoma')
            ctx.state.isotoma_active = True
            ctx.state.blossom_ready = True
            ctx.invalidate_state('albedo.blossom_icd')

            def expire_isotoma():
                if not ctx.current('isotoma', version):
                    return
                expire_in_place(ctx.world, 'isotoma')
                ctx.log('state_expire', key='albedo.isotoma', target_id=None)

            ctx.schedule(ctx.frame + SKILL_DURATION_FRAMES, expire_isotoma, priority=0)

            cons = _cons(ctx)
            if cons >= 4:
                def tick_c4():
                    if not ctx.current('isotoma', version) or ctx.state is None or not ctx.state.isotoma_active:
                        return
                    ctx.run_effects(ActionEffects(applied_effects=[
                        c4_effect(ctx.world.active_index, FIELD_BUFF_DURATION)]), C4_NAME)
                    ctx.schedule(ctx.frame + FIELD_BUFF_INTERVAL, tick_c4)
                ctx.schedule(ctx.frame + FIELD_BUFF_INTERVAL, tick_c4)

            if cons >= 6:
                def tick_c6():
                    if not ctx.current('isotoma', version) or ctx.state is None or not ctx.state.isotoma_active:
                        return
                    if ctx.shield('crystallize') is not None or ctx.moondrift is not None:
                        ctx.run_effects(ActionEffects(applied_effects=[
                            c6_effect(ctx.world.active_index, FIELD_BUFF_DURATION)]), C6_NAME)
                    ctx.schedule(ctx.frame + FIELD_BUFF_INTERVAL, tick_c6)
                ctx.schedule(ctx.frame + FIELD_BUFF_INTERVAL, tick_c6)

        # priority=2：排在同帧（第 25 帧）战技初始命中之后，同 gcsim。
        ctx.schedule(start + SKILL_HITMARK, activate, priority=2)
        return True

    def followup_delay(ctx, followup, ordinal):
        key = followup.skill.source.key if followup.skill.source else ''
        if key == 'transient_blossom':
            return BLOSSOM_DELAY_FRAMES
        return None

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key != 'transient_blossom':
            return
        if not ctx.ready('particles'):
            return
        ctx.gate('particles', PARTICLE_GATE_FRAMES)
        if ctx.random() < PARTICLE_CHANCE:
            ctx.particles(1, 'geo')

    def expire_state(ctx, key, target):
        name = key.removeprefix('albedo.')
        if not key.startswith('albedo.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=5,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        state_event=state_event,
        followup_delay=followup_delay,
        resolved=resolved,
        expire_state=expire_state,
    )

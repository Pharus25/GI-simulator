"""嘉明的时间相关特例：战技升空转化踏云献瑞、产球、落地扣血、舞兽态势、文仔返场刷新冷却与一命治疗。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from .actions import parse_man_chai_delay
from .definition import (
    A1_INTERVAL_FRAMES,
    A1_TICK_COUNT,
    BURST_DURATION_FRAMES,
    BURST_MAN_CHAI_SPAWN_DELAY_FRAMES,
    BURST_PARAMS,
    BURST_SELF_AURA_FRAMES,
    BURST_STANCE_START_FRAME,
    C2_DURATION_FRAMES,
    C4_ICD_FRAMES,
    DEFAULT_MAN_CHAI_BURST_DELAY,
    DEFAULT_MAN_CHAI_PLUNGE_DELAY,
    MAN_CHAI_HP_THRESHOLD,
    PLUNGE_PARAMS,
    SKILL_PARTICLE_COUNT,
    SKILL_PARTICLE_ICD_FRAMES,
    SKILL_PLUNGE_EFFECT_DELAY_FRAMES,
    TALENT_NAMES,
)
from .mechanics import (
    EXPIRY_KEYS,
    ID,
    apply_plunge_drain,
    enter_burst_stance,
    expire_in_place,
    hp_ratio_of,
    link_man_chai,
    spawn_man_chai,
)

ACTION_PARAMS = {
    'low_plunge': PLUNGE_PARAMS,
    'high_plunge': PLUNGE_PARAMS,
    'charmed_cloudstrider': PLUNGE_PARAMS,
    'burst': BURST_PARAMS,
}


def resolve_action(state, key: str) -> str:
    if state is not None and state.skill_airborne and key in ('low_plunge', 'high_plunge'):
        return 'charmed_cloudstrider'
    return key


def battle_adapter() -> BattleAdapter:
    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def _schedule_man_chai_link(ctx, delay_frames: int) -> None:
        version = ctx.version('man_chai')

        def on_return():
            if not ctx.current('man_chai', version):
                return
            state = ctx.state
            if state is None or not state.man_chai_active:
                return
            effects = ActionEffects()
            linked = link_man_chai(ctx.world, state, effects)
            if linked:
                ctx.reset_cooldown('skill')
                ctx.log('cooldown_reset', key='skill', reason='gaming.man_chai')
            if effects.healings or effects.state_events or effects.energy_events or effects.applied_effects:
                ctx.run_effects(effects, TALENT_NAMES['combat3'])

        ctx.schedule(ctx.frame + delay_frames, on_return, priority=0)

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        state = ctx.state
        if state is None:
            return

        if key != 'skill' and key != 'charmed_cloudstrider' and state.skill_airborne:
            state.skill_airborne = False

        if key == 'charmed_cloudstrider':
            delay = parse_man_chai_delay(
                getattr(execution.action, 'params', None),
                default=DEFAULT_MAN_CHAI_PLUNGE_DELAY,
            )
            hit_frame = execution.timing.hit_frames[0] if execution.timing.hit_frames else 32

            def post_plunge():
                if ctx.state is None:
                    return
                effects = ActionEffects()
                if ctx.state.burst_active and hp_ratio_of(ctx.world) > MAN_CHAI_HP_THRESHOLD:
                    if spawn_man_chai(ctx.state, effects, delay):
                        _schedule_man_chai_link(ctx, delay)
                health_events = apply_plunge_drain(ctx.world, ctx.state, effects)
                for health_event in health_events:
                    ctx.log('health', **health_event.model_dump(exclude={'source_id'}))
                if effects.state_events or effects.energy_events or effects.applied_effects:
                    ctx.run_effects(effects, TALENT_NAMES['combat2'])

            ctx.schedule(execution.start + hit_frame + SKILL_PLUNGE_EFFECT_DELAY_FRAMES, post_plunge)

        elif key == 'burst':
            delay = parse_man_chai_delay(
                getattr(execution.action, 'params', None),
                default=DEFAULT_MAN_CHAI_BURST_DELAY,
            )
            hit_frame = execution.timing.hit_frames[0] if execution.timing.hit_frames else 60

            def on_burst_man_chai():
                if ctx.state is None:
                    return
                effects = ActionEffects()
                if spawn_man_chai(ctx.state, effects, delay):
                    _schedule_man_chai_link(ctx, delay)
                if effects.state_events:
                    ctx.run_effects(effects, TALENT_NAMES['combat3'])

            # sample_cast 在 effect_frame（第 36 帧）被调用；通过同帧 schedule 立即结算舞兽态势与治疗
            # （不直接调用 ctx.run_effects 以免覆盖 world.action），使第 60 帧砸击能吃到二命加攻。
            def on_burst_start():
                if ctx.state is None:
                    return
                effects = ActionEffects()
                enter_burst_stance(ctx.world, ctx.state, effects)
                ctx.run_effects(effects, TALENT_NAMES['combat3'])

            ctx.apply_self_aura('pyro', BURST_SELF_AURA_FRAMES)
            ctx.schedule(ctx.frame, on_burst_start)
            ctx.schedule(execution.start + hit_frame + BURST_MAN_CHAI_SPAWN_DELAY_FRAMES, on_burst_man_chai)

    def resolved(ctx, execution, skill):
        source = getattr(skill, 'source', None)
        if source is None or source.character_id != ID or source.key != 'charmed_cloudstrider':
            return
        if not ctx.ready('gaming.particle_icd'):
            return
        ctx.gate('gaming.particle_icd', SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
        ctx.particles(SKILL_PARTICLE_COUNT, 'pyro')

    def state_event(ctx, event):
        if event.source_id != ID:
            return False
        if event.key == 'gaming.man_chai':
            # 文仔返场与消失由 _schedule_man_chai_link 管理，此处接管以避免重复调度。
            return True
        if event.key == 'gaming.burst' and event.operation in ('activate', 'refresh'):
            version = ctx.version('burst')

            def expire_burst():
                if not ctx.current('burst', version):
                    return
                expire_in_place(ctx.world, 'burst')
                ctx.log('state_expire', key='gaming.burst', target_id=None)

            ctx.schedule(ctx.frame + BURST_DURATION_FRAMES, expire_burst, priority=0)
            return True
        if event.key == 'gaming.c2' and event.operation in ('activate', 'refresh'):
            version = ctx.version('c2')

            def expire_c2():
                if not ctx.current('c2', version):
                    return
                expire_in_place(ctx.world, 'c2')
                ctx.log('state_expire', key='gaming.c2', target_id=None)

            ctx.schedule(ctx.frame + C2_DURATION_FRAMES, expire_c2, priority=0)
            return True
        if event.key == 'gaming.c4_icd' and event.operation in ('activate', 'refresh'):
            version = ctx.version('c4_icd')

            def expire_c4():
                if not ctx.current('c4_icd', version):
                    return
                expire_in_place(ctx.world, 'c4_icd')

            ctx.schedule(ctx.frame + C4_ICD_FRAMES, expire_c4, priority=0)
            return True
        return False

    def configure_period(ctx, execution, effect, period):
        if effect.effect_id == 'gaming.a1_heal':
            period.first = float(A1_INTERVAL_FRAMES)
            period.interval = float(A1_INTERVAL_FRAMES)
            period.count = A1_TICK_COUNT

    def expire_period(ctx, key):
        if key == 'gaming.a1_heal':
            expire_in_place(ctx.world, 'a1')

    def before_switch(ctx):
        if ctx.active_id != ctx.owner or ctx.state is None:
            return
        if ctx.state.skill_airborne:
            ctx.state.skill_airborne = False
        if ctx.state.burst_active:
            expire_in_place(ctx.world, 'burst')
            ctx.version('burst')
            ctx.invalidate_state('gaming.burst')
            ctx.log('state_expire', key='gaming.burst', target_id=None, reason='switch')

    def expire_state(ctx, key, target):
        name = key.removeprefix('gaming.')
        if not key.startswith('gaming.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=4,
        action_params=ACTION_PARAMS,
        resolve_action=resolve_action,
        initialize=initialize,
        sample_cast=sample_cast,
        resolved=resolved,
        state_event=state_event,
        configure_period=configure_period,
        expire_period=expire_period,
        before_switch=before_switch,
        expire_state=expire_state,
    )

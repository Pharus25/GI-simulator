"""旅行者（火）的时间相关特例：延迟进入夜魂加持、每 6 帧消耗、焰烈/灼火之槛时序、爆发回夜魂、产球与荧六命重击独立附着。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.catalog.travelers import LUMINE
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.skills.traveler import NORMAL_COUNT, variant_of
from .definition import (
    BLAZING_FIRST_HIT_FRAME,
    BLAZING_INTERVAL_FRAMES,
    BURST_NIGHTSOUL_DELAYS,
    BURST_NIGHTSOUL_GAIN,
    CHARACTER_ID,
    DEFINITION,
    NIGHTSOUL_DRAIN_INTERVAL_FRAMES,
    NIGHTSOUL_DRAIN_PER_TICK,
    PARTICLE_ICD_FRAMES,
    SCORCHING_HIT_DELAY_FRAMES,
    SKILL_HOLD_NIGHTSOUL_DELAY,
    SKILL_PARTICLES,
    SKILL_TAP_NIGHTSOUL_DELAY,
)
from .mechanics import (
    EXPIRY_KEYS,
    consume_nightsoul,
    enter_blessing,
    exit_blessing,
    expire_in_place,
    generate_nightsoul,
)
from .models import TravelerPyroState

TALENT_CATEGORIES = {
    'blazing_threshold': 'skill',
    'scorching_threshold': 'skill',
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def battle_adapter() -> BattleAdapter:
    def run(ctx, effects: ActionEffects, name: str) -> None:
        if (
            effects.emitted_events
            or effects.state_events
            or effects.energy_events
            or effects.healings
        ):
            ctx.run_effects(effects, name)

    def initialize(ctx, supplied) -> None:
        if ctx.state is None:
            ctx.world.character_states[CHARACTER_ID] = TravelerPyroState(battle_managed=True)
        else:
            ctx.state.battle_managed = True

    def start_drain_timer(ctx) -> None:
        version = ctx.version('blessing')

        def drain() -> None:
            if not ctx.current('blessing', version) or ctx.state is None or not ctx.state.blessing:
                return
            effects = ActionEffects()
            consume_nightsoul(ctx.state, effects, NIGHTSOUL_DRAIN_PER_TICK)
            run(ctx, effects, '旅行者（火）夜魂值消耗')
            if ctx.state.blessing:
                ctx.schedule(ctx.frame + NIGHTSOUL_DRAIN_INTERVAL_FRAMES, drain)
            else:
                ctx.version('blessing')
                ctx.version('blazing')
                ctx.invalidate_state('travelerpyro.blessing')

        ctx.schedule(ctx.frame + NIGHTSOUL_DRAIN_INTERVAL_FRAMES, drain)

    def adjust_timing(ctx, key, previous, timing, origins) -> None:
        # gcsim charge.go: 荧（gender == 1）在六命夜魂加持下的重击使用独立附着标签 ICDTagTravelerEnhancedCA
        if (
            key == 'charged_attack'
            and ctx.state is not None
            and ctx.state.blessing
            and _cons(ctx) >= 6
            and variant_of(ctx.member) == LUMINE
        ):
            timing.icd_group = 'travelerpyro.enhanced_ca'

    def sample_cast(ctx, execution) -> None:
        if execution.actor != ctx.owner or ctx.state is None:
            return
        key = getattr(execution.action, 'key', '')

        if key == 'skill':
            skill_level = DEFINITION.action_level(ctx.world, 'combat2')
            cast_ver = ctx.version('skill_enter')
            blazing_ver = ctx.version('blazing')

            def enter_tap() -> None:
                if not ctx.current('skill_enter', cast_ver) or ctx.state is None:
                    return
                effects = ActionEffects()
                enter_blessing(ctx.state, effects, 'blazing', skill_level)
                run(ctx, effects, '流火剑·点按进入夜魂加持')

            def blazing_tick() -> None:
                if (
                    not ctx.current('blazing', blazing_ver)
                    or ctx.state is None
                    or not ctx.state.blessing
                    or ctx.state.threshold != 'blazing'
                ):
                    return
                ctx.start_action('blazing_threshold')
                ctx.schedule(ctx.frame + BLAZING_INTERVAL_FRAMES, blazing_tick)

            ctx.schedule(execution.start + SKILL_TAP_NIGHTSOUL_DELAY, enter_tap)
            ctx.schedule(execution.start + BLAZING_FIRST_HIT_FRAME, blazing_tick)

        elif key == 'skill_hold':
            skill_level = DEFINITION.action_level(ctx.world, 'combat2')
            cast_ver = ctx.version('skill_enter')

            def enter_hold() -> None:
                if not ctx.current('skill_enter', cast_ver) or ctx.state is None:
                    return
                ctx.version('blazing')
                effects = ActionEffects()
                enter_blessing(ctx.state, effects, 'scorching', skill_level)
                run(ctx, effects, '流火剑·长按进入夜魂加持')

            ctx.schedule(execution.start + SKILL_HOLD_NIGHTSOUL_DELAY, enter_hold)

        elif key == 'burst':
            delay = 0
            for step in BURST_NIGHTSOUL_DELAYS:
                delay += step

                def gain_points() -> None:
                    if ctx.state is None:
                        return
                    effects = ActionEffects()
                    generate_nightsoul(ctx.state, effects, BURST_NIGHTSOUL_GAIN, level=ctx.state.skill_level)
                    run(ctx, effects, '灼火燎原·夜魂值恢复')

                ctx.schedule(execution.start + delay, gain_points)

    def resolved(ctx, execution, skill) -> None:
        source = skill.source
        if (
            source is None
            or source.character_id != ctx.owner
            or source.key not in ('blazing_threshold', 'scorching_threshold')
        ):
            return
        if ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_ICD_FRAMES, inclusive=True)
            ctx.particles(SKILL_PARTICLES, 'pyro')

    def followup_delay(ctx, followup, ordinal):
        source = followup.skill.source
        if source is not None and source.character_id == ctx.owner and source.key == 'scorching_threshold':
            return SCORCHING_HIT_DELAY_FRAMES
        return None

    def state_event(ctx, event) -> bool:
        if event.key == 'travelerpyro.blessing':
            if event.operation in ('activate', 'refresh'):
                start_drain_timer(ctx)
                return False
            if event.operation == 'clear':
                ctx.version('blessing')
                ctx.version('blazing')
                return False
        return False

    def expire_state(ctx, key, target) -> bool:
        name = key.removeprefix('travelerpyro.')
        if not key.startswith('travelerpyro.') or name not in EXPIRY_KEYS:
            return False
        if name == 'blessing':
            ctx.version('blessing')
            ctx.version('blazing')
            if ctx.state is not None:
                exit_blessing(ctx.state)
            return True
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=NORMAL_COUNT,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        followup_delay=followup_delay,
        state_event=state_event,
        expire_state=expire_state,
    )

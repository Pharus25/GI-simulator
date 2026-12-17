"""希格雯的时间相关特例：蓄力战技与激愈水球弹跳、流涌之刃 10 秒间隔、源水之滴生成/吸收、爆发波次与提前取消。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import category
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .definition import (
    AIM_PARAMS,
    AIMED_DURATIONS,
    AIMED_HITMARKS,
    BUBBLE_HIT_INTERVAL,
    BURST_CHARGE_FRAMES,
    BURST_END_LAG,
    BURST_MAX_DURATION_BASE,
    BURST_MAX_DURATION_C4,
    BURST_PARAMS,
    BURST_TICK_INTERVAL,
    DASH_PARAMS,
    DEFAULT_TRAVEL,
    DROPLET_SPAWN_OFFSET,
    NORMAL_HITMARKS,
    NORMAL_PARAMS,
    SKILL_CD_STARTS,
    SKILL_DURATIONS,
    SKILL_HITMARKS,
    SKILL_PARAMS,
    SKILL_PARTICLES,
    SURGING_BLADE_HITMARK,
    SURGING_BLADE_ICD_FRAMES,
)
from .mechanics import (
    EXPIRY_KEYS,
    NORMALS,
    consume_droplets,
    expire_in_place,
    max_bounces,
    parse_aim_params,
    parse_burst_ticks,
    parse_skill_hold,
    parse_travel,
    spawn_skill_droplets,
)
from .models import SigewinneInputs

ACTION_PARAMS = {
    **{k: NORMAL_PARAMS for k in NORMALS},
    'aimed_shot': NORMAL_PARAMS,
    'charged_attack_1': NORMAL_PARAMS,
    'charged_attack': AIM_PARAMS,
    'skill': SKILL_PARAMS,
    'burst': BURST_PARAMS,
    'dash': DASH_PARAMS,
}
TALENT_CATEGORIES = {
    'aimed_shot': 'normal',
    'charged_attack_1': 'normal',
    'skill_hold': 'skill',
    'bubble_bounce': 'skill',
    'surging_blade': 'skill',
}
EARLY_CANCEL_NEXT = frozenset({'dash', 'jump', 'swap'})


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _burst_waves(cons: int, params: dict[str, int]) -> tuple[list[float], int, bool]:
    max_dur = BURST_MAX_DURATION_C4 if cons >= 4 else BURST_MAX_DURATION_BASE
    max_waves = 1 + max_dur // BURST_TICK_INTERVAL
    ticks = parse_burst_ticks(params, max_waves)
    if ticks is None or ticks >= max_waves:
        waves = max_waves
        end = BURST_CHARGE_FRAMES + max_dur
        early = False
    else:
        waves = ticks
        end = BURST_CHARGE_FRAMES + (waves - 1) * BURST_TICK_INTERVAL
        early = True
    hit_frames = [float(BURST_CHARGE_FRAMES + i * BURST_TICK_INTERVAL) for i in range(waves)]
    return hit_frames, end, early


def battle_adapter() -> BattleAdapter:
    memory = {'early': False, 'skill_particle_sent': False, 'skill_snapshot': None}

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def adjust_timing(ctx, key, previous, timing, origins):
        kind = category(key)
        if key not in ('bubble_bounce', 'surging_blade'):
            if memory['early'] and kind not in EARLY_CANCEL_NEXT:
                raise ValueError(
                    f'sigewinne.{key}: cannot early cancel Super Saturated Syringing with {key}; '
                    'use dash, jump or swap first'
                )
            if kind in EARLY_CANCEL_NEXT:
                memory['early'] = False

        params = ctx.action_params
        if key in NORMALS:
            idx = NORMALS.index(key)
            delta = parse_travel(params) - DEFAULT_TRAVEL
            if delta and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f + delta for f in timing.hit_frames]
                timing.snapshot_frame = float(NORMAL_HITMARKS[idx])
            return

        if key in ('aimed_shot', 'charged_attack_1'):
            delta = parse_travel(params) - DEFAULT_TRAVEL
            if delta and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f + delta for f in timing.hit_frames]
            return

        if key == 'charged_attack':
            hold, travel, _ = parse_aim_params(params)
            release = AIMED_HITMARKS[hold]
            duration = AIMED_DURATIONS[hold]
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(duration)
            timing.transition_frames = {'dash': float(release), 'jump': float(release)}
            if hold == 0:
                if origins.get('snapshot_frame') == 'builtin':
                    timing.snapshot_frame = float(release)
                timing.hit_snapshot_frames = {}
                if origins.get('hit_frames') == 'builtin':
                    timing.hit_frames = [float(release + travel)]
                    timing.hit_applications = {0: AttachmentConfig(aura_units=0.0)}
            elif hold == 1:
                if origins.get('snapshot_frame') == 'builtin':
                    timing.snapshot_frame = float(release)
                timing.hit_snapshot_frames = {}
                if origins.get('hit_frames') == 'builtin':
                    timing.hit_frames = [float(release + travel)]
                    timing.hit_applications = {
                        0: AttachmentConfig(
                            aura_units=1.0,
                            icd_group='sigewinne.charged',
                            icd_frames=150.0,
                            icd_hits=3,
                        )
                    }
            else:
                if origins.get('hit_frames') == 'builtin':
                    timing.hit_frames = [float(release + travel), float(release + 1 + 7 * travel)]
                    timing.hit_snapshot_frames = {0: float(release), 1: float(release + 1)}
                    app = AttachmentConfig(
                        aura_units=1.0,
                        icd_group='sigewinne.charged',
                        icd_frames=150.0,
                        icd_hits=3,
                    )
                    timing.hit_applications = {0: app, 1: app}
            return

        if key in ('skill', 'skill_hold'):
            hold = parse_skill_hold(key, params)
            cd_start = SKILL_CD_STARTS[hold]
            dur = SKILL_DURATIONS[hold]
            if origins.get('cooldown_start_frame') == 'builtin':
                timing.cooldown_start_frame = float(cd_start)
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(dur)
            if hold == 0:
                timing.transition_frames = {
                    'normal': 39.0, 'charged': 40.0, 'walk': 40.0,
                    'skill': 41.0, 'burst': 41.0, 'dash': 41.0, 'jump': 41.0, 'swap': 41.0,
                }
            elif hold == 1:
                timing.transition_frames = {
                    k: 56.0 for k in ('normal', 'charged', 'skill', 'burst', 'dash', 'jump', 'swap', 'walk')
                }
            else:
                timing.transition_frames = {
                    'normal': 89.0, 'charged': 89.0, 'skill': 89.0, 'burst': 89.0,
                    'dash': 89.0, 'jump': 89.0, 'swap': 89.0, 'walk': 86.0,
                }
            return

        if key == 'burst':
            hit_frames, end, early = _burst_waves(_cons(ctx), params)
            memory['early'] = early
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = hit_frames
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(end + BURST_END_LAG['skill'])
            timing.transition_frames = {k: float(end + v) for k, v in BURST_END_LAG.items()}

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        if key == 'dash':
            pickup = ctx.action_params.get('pickup_droplets', 0)
            if pickup > 0:
                effects = ActionEffects()
                consume_droplets(ctx.world, effects, pickup)
                ctx.run_effects(effects, 'sigewinne.dash_droplets')
            return

        if key in ('skill', 'skill_hold'):
            hold = parse_skill_hold(key, ctx.action_params)
            cd_start = SKILL_CD_STARTS[hold]
            hitmark = SKILL_HITMARKS[hold]
            cons = _cons(ctx)
            bounces = max_bounces(cons)

            execution.inputs[ctx.owner] = ctx.world.character_inputs[ctx.owner] = SigewinneInputs(
                shield_duration=execution.timing.duration_frames / 60.0
            )
            memory['skill_particle_sent'] = False
            memory['skill_snapshot'] = None
            version = ctx.version('bubble')

            def freeze_skill():
                memory['skill_snapshot'] = ctx.freeze_stats(execution)

            ctx.schedule(execution.start, freeze_skill)

            def spawn_droplets():
                eff = ActionEffects()
                spawn_skill_droplets(ctx.world, eff)
                ctx.run_effects(eff, 'sigewinne.spawn_droplets')

            ctx.schedule(execution.start + cd_start + DROPLET_SPAWN_OFFSET, spawn_droplets)

            for tick in range(bounces):
                is_final = tick == bounces - 1

                def do_bounce(final=is_final):
                    if not ctx.current('bubble', version):
                        return
                    ctx.world.character_inputs[ctx.owner] = SigewinneInputs(is_final_bounce=final)
                    ctx.start_action('bubble_bounce', snapshot=memory['skill_snapshot'])

                ctx.schedule(execution.start + hitmark + tick * BUBBLE_HIT_INTERVAL, do_bounce)
            return

        if key == 'bubble_bounce':
            if ctx.ready('surging_blade'):
                ctx.gate('surging_blade', SURGING_BLADE_ICD_FRAMES, inclusive=True)
                ctx.schedule(execution.start + SURGING_BLADE_HITMARK, lambda: ctx.start_action('surging_blade'))
            return

        if key == 'burst':
            execution.inputs[ctx.owner] = ctx.world.character_inputs[ctx.owner] = SigewinneInputs(
                shield_duration=execution.timing.duration_frames / 60.0
            )

            def absorb():
                eff = ActionEffects()
                consume_droplets(ctx.world, eff, 20)
                ctx.run_effects(eff, 'sigewinne.burst_droplets')

            ctx.schedule(execution.start + BURST_CHARGE_FRAMES, absorb)

    def resolved(ctx, execution, skill):
        src = skill.source
        if src is not None and src.character_id == ctx.owner and src.key == 'bubblebalm':
            if not memory['skill_particle_sent']:
                memory['skill_particle_sent'] = True
                ctx.particles(SKILL_PARTICLES, 'hydro')

    def before_switch(ctx):
        if memory['early']:
            memory['early'] = False

    def expire_state(ctx, key, target):
        name = key.removeprefix('sigewinne.')
        if not key.startswith('sigewinne.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=3,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        before_switch=before_switch,
        expire_state=expire_state,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
    )

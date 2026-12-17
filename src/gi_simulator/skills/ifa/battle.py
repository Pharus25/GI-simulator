"""伊法的时间相关特例：夜魂加持动作映射、持续消耗、下落窗口、秘药弹治疗/产球/一命、镇静标记与六命。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import attack_speed_adjust, shift_snapshot
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent
from gi_simulator.skills.nightsoul import emit_consumed
from .definition import (BURST_HITMARK, C1_ENERGY, C1_ICD_FRAMES, C1_NAME, C6_CHANCE, C6_EXTENSION_FRAMES,
                         C6_FOLLOWUP_DELAY, DEFINITION, DRAIN_FIRST_DELAY, DRAIN_INTERVAL, DRAIN_PER_TICK,
                         EXIT_EPSILON, HEAL_ICD_FRAMES, PARTICLES_HIGH, PARTICLES_HIGH_CHANCE, PARTICLES_LOW,
                         PLUNGE_WINDOW, SEDATION_ELEMENTS, SKILL_PLUNGE_HITMARK)
from .mechanics import EXPIRY_KEYS, exit_blessing, expire_in_place, tonic_shot_healing
from .models import IfaInputs

TALENT_CATEGORIES = {
    'tonic_normal_tap': 'normal',
    'tonic_normal_hold': 'normal',
    'c6_tonic_shot': 'normal',
    'skill_exit': 'skill',
    'skill_low_plunge': 'normal',
    'blessing_dash': 'skill',
    'burst_blessing': 'burst',
    'sedation_mark': 'burst',
}
ACTION_PARAMS = {
    'normal': frozenset({'travel'}),
    'normal_attack_1': frozenset({'travel'}),
    'normal_attack_2': frozenset({'travel'}),
    'normal_attack_3': frozenset({'travel'}),
    'charged_attack': frozenset({'travel'}),
    'skill_hold': frozenset({'collision'}),
}
C6_HOLD_BASE_TRANSITIONS = {
    'normal': 54,
    'charged': 42,
    'skill': 0,
    'burst': 0,
    'dash': 0,
    'jump': 0,
    'swap': 0,
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def resolve_action(state, key):
    blessing = state is not None and state.blessing
    if blessing:
        if key.startswith('normal_attack_'):
            return 'tonic_normal_tap'
        if key == 'charged_attack':
            return 'tonic_normal_hold'
        if key == 'skill':
            return 'skill_exit'
        if key == 'skill_hold':
            return 'skill_low_plunge'
        if key == 'dash':
            return 'blessing_dash'
        if key == 'jump':
            raise ValueError("Ifa cannot jump during Nightsoul's Blessing (not implemented in gcsim)")
        return key
    if key == 'skill_hold':
        return 'skill'
    return key


def timing_key(state, key):
    if key == 'burst' and state is not None and state.blessing:
        return 'burst_blessing'
    return key


def battle_adapter():
    plunge = {'until': -1}
    c6_pending: dict[int, bool] = {}

    def end_blessing(ctx, *, allow_plunge: bool) -> None:
        if exit_blessing(ctx.world):
            ctx.version('blessing')
            cd = round(DEFINITION.named_parameter('skill_cooldown', ctx.state.skill_level) * 60)
            ctx.start_cooldown('skill', cd)
            plunge['until'] = ctx.frame + PLUNGE_WINDOW if allow_plunge else -1

    def start_blessing(ctx, cast_frame: int) -> None:
        version = ctx.version('blessing')

        def alive() -> bool:
            return ctx.current('blessing', version) and ctx.state is not None and ctx.state.blessing

        def drain() -> None:
            if not alive():
                return
            before = ctx.state.nightsoul
            ctx.state.nightsoul = max(0.0, before - DRAIN_PER_TICK)
            emit_consumed(ctx, before - ctx.state.nightsoul)  # gcsim ConsumePoints(0.8)：每次都发事件
            if ctx.state.nightsoul < EXIT_EPSILON:
                end_blessing(ctx, allow_plunge=True)
                return
            ctx.schedule(ctx.frame + DRAIN_INTERVAL, drain)

        ctx.schedule(cast_frame + DRAIN_FIRST_DELAY, drain)

    def adjust_timing(ctx, key, previous, timing, origins):
        if 'travel' in ctx.action_params:
            travel = ctx.action_params['travel']
            if travel < 0:
                raise ValueError(f'ifa.{key}: travel must be non-negative, got {travel}')
            if travel > 0:
                timing.hit_frames = [f + travel for f in timing.hit_frames]
                shift_snapshot(timing, travel)
        if key == 'tonic_normal_hold' and _cons(ctx) >= 6:
            if ctx.random() <= C6_CHANCE:
                c6_pending[ctx.frame] = True
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames = 54 + C6_EXTENSION_FRAMES
                transitions = dict(timing.transition_frames)
                for trans, base in C6_HOLD_BASE_TRANSITIONS.items():
                    if origins.get('transition_frames.' + trans) == 'builtin':
                        transitions[trans] = base + C6_EXTENSION_FRAMES
                timing.transition_frames = transitions
                attack_speed_adjust(timing, origins, ctx.attack_speed())

    def sample_cast(ctx, execution):
        if execution.actor != ctx.owner or execution.background:
            return
        key = getattr(execution.action, 'key', '')
        if key == 'skill':
            start_blessing(ctx, execution.start)
        elif key == 'skill_exit':
            end_blessing(ctx, allow_plunge=True)
        elif key == 'blessing_dash':
            if ctx.state is not None and not ctx.state.blessing:
                ctx.version('blessing')
                cd = round(DEFINITION.named_parameter('skill_cooldown', ctx.state.skill_level) * 60)
                ctx.start_cooldown('skill', cd)
                plunge['until'] = ctx.frame + PLUNGE_WINDOW
        elif key == 'skill_low_plunge':
            plunge['until'] = -1
            ctx.schedule(execution.start + SKILL_PLUNGE_HITMARK, lambda: end_blessing(ctx, allow_plunge=False),
                         priority=2)
        elif key == 'low_plunge':
            if ctx.frame > plunge['until']:
                raise ValueError('Ifa can only low_plunge within 26 frames after exiting Nightsoul\'s Blessing')
            plunge['until'] = -1
        elif key == 'tonic_normal_hold':
            if c6_pending.pop(execution.start, False):
                def fire_c6():
                    if ctx.state is not None and ctx.state.blessing:
                        ctx.start_action('c6_tonic_shot')
                ctx.schedule(execution.start + C6_FOLLOWUP_DELAY, fire_c6)
        elif key in ('burst', 'burst_blessing'):
            def check_sedation():
                auras = ctx.enemy_auras
                for elem in SEDATION_ELEMENTS:
                    if elem in auras:
                        ctx.start_action('sedation_mark', inputs={ctx.owner: IfaInputs(sedation_element=elem)})
                        return
            ctx.schedule(execution.start + BURST_HITMARK, check_sedation, priority=0)

    def prepare_hit(ctx, execution, context):
        key = getattr(execution.action, 'key', '')
        if key in ('tonic_normal_tap', 'tonic_normal_hold'):
            if ctx.state is None or not ctx.state.blessing:
                context.hit = False

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key != 'tonic_shot':
            return
        if ctx.state is not None and not ctx.state.skill_particles_done:
            ctx.state.skill_particles_done = True
            count = PARTICLES_HIGH if ctx.random() < PARTICLES_HIGH_CHANCE else PARTICLES_LOW
            ctx.particles(count, 'anemo')
        gate_key = 'heal_tap' if getattr(execution.action, 'key', '') == 'tonic_normal_tap' else 'heal_hold'
        if ctx.ready(gate_key):
            ctx.gate(gate_key, HEAL_ICD_FRAMES, inclusive=True)
            ctx.run_effects(ActionEffects(healings=[tonic_shot_healing(ctx.world)]), '援护射击治疗')
        if _cons(ctx) >= 1 and ctx.ready('c1_energy'):
            ctx.gate('c1_energy', C1_ICD_FRAMES, inclusive=True)
            ctx.run_effects(
                ActionEffects(energy_events=[EnergyEvent(
                    kind='direct_energy',
                    source_id=ctx.owner,
                    target_id=ctx.owner,
                    amount=C1_ENERGY,
                    reason=C1_NAME,
                )]),
                C1_NAME,
            )

    def before_switch(ctx):
        if ctx.state is not None and ctx.state.blessing and ctx.active_id == ctx.owner:
            end_blessing(ctx, allow_plunge=False)

    def expire_state(ctx, key, target):
        name = key.removeprefix('ifa.')
        if not key.startswith('ifa.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=3,
        resolve_action=resolve_action,
        timing_key=timing_key,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        prepare_hit=prepare_hit,
        resolved=resolved,
        before_switch=before_switch,
        expire_state=expire_state,
        uncounted_keys={'tonic_normal_tap', 'tonic_normal_hold'},
        cooldown_keys={'skill_exit': 'skill_exit', 'skill_low_plunge': 'skill_low_plunge', 'blessing_dash': 'dash'},
        talent_categories=TALENT_CATEGORIES,
        action_params=ACTION_PARAMS,
    )

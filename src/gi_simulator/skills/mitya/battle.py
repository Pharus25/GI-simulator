"""米提亚的时间相关特例：递变聚爆动态帧、星超导定期生成信标、状态切换周期、产球与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects, PeriodicEffect
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from .definition import (
    A1_OVERLOAD_BEACON_WINDOW, C4_DELAY_FRAMES, C6_OVERLOAD_REFUND_PROB, CORE_DURATION,
    CORE_INTERVAL_FRAMES, CORE_NAME, DEFINITION, IMPLOSION_CONDUCT_INTERVAL,
    IMPLOSION_FIRST_CONDUCT_DELAY, PARTICLE_COUNT, PARTICLE_GATE_FRAMES,
    STELLAR_BEACON_INTERVAL_FRAMES, STELLAR_BEACON_WINDOW,
)
from .mechanics import (
    CHARGE_PARAMS, EXPIRY_KEYS, expire_in_place, grant_beacons, plan_implosion,
)
from .models import MityaInputs

TALENT_CATEGORIES = {
    'skill_recast': 'skill',
    'core_tick': 'skill',
}

CORE_PERIOD_ID = 'mitya.core_steady'


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def sync_radiance(ctx):
    current = ctx.radiance
    value = 'stellar_conduct' if current and current['reaction'] == Reaction.STELLAR_CONDUCT else 'none'
    if ctx.state is not None and ctx.state.radiance != value:
        ctx.state.radiance = value


def resolve_action(state, key):
    """施放战技后 6 秒内且炉心存在时，再次点按战技切换炉心状态。"""
    if state is not None and key == 'skill' and state.core_mode != 'none' and state.recast_ready:
        return 'skill_recast'
    return key


def battle_adapter():
    running = {
        'core_end': 0,
        'beacon_end': 0,
        'beacon_active': False,
    }

    def adjust_timing(ctx, key, previous, timing, origins):
        state = ctx.state
        if state is None:
            return
        sync_radiance(ctx)
        if key == 'charged_attack' and state.core_mode == 'overload' and state.beacons >= 1:
            count = plan_implosion(state, ctx.action_params)
            first = timing.hit_frames[0] if timing.hit_frames else 30.0
            hits = [float(first)]
            for i in range(count):
                hits.append(float(first + IMPLOSION_FIRST_CONDUCT_DELAY + i * IMPLOSION_CONDUCT_INTERVAL))
            timing.hit_frames = hits
            last = hits[-1]
            timing.duration_frames = float(max(timing.duration_frames, last + 15.0))
            timing.transition_frames = {
                k: float(max(v, last)) for k, v in timing.transition_frames.items()
            }
            timing.hit_applications = {
                i: AttachmentConfig(aura_units=0.0) for i in range(1, len(hits))
            }

    def prepare_inputs(ctx, execution):
        sync_radiance(ctx)

    def prepare_hit(ctx, execution, hit_context):
        sync_radiance(ctx)

    def state_event(ctx, event):
        # 每次创造递变信标时变换极星辉域；返回 False 保留默认到期调度。
        if event.key == 'mitya.beacons' and event.operation == 'refresh':
            ctx.start_polestar_field()
        return False

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        state = ctx.state
        if key == 'charged_attack' and state is not None and state.core_mode == 'overload' and state.beacons >= 1:
            if _cons(ctx) >= 6:
                count = plan_implosion(state, execution.action.params)
                rolls = [ctx.random() < C6_OVERLOAD_REFUND_PROB for _ in range(count)]
                ctx.world.character_inputs[ctx.owner] = MityaInputs(c6_refund_rolls=rolls)
        if key in ('skill', 'skill_hold'):
            running['core_end'] = ctx.frame + int(CORE_DURATION * 60)
        elif key == 'skill_recast' and state is not None and state.core_mode == 'steady':
            remaining = running['core_end'] - ctx.frame
            if remaining > 0:
                ctx.start_period(PeriodicEffect(
                    effect_id=CORE_PERIOD_ID, source_id=ctx.owner, name=f'{CORE_NAME}·稳态',
                    target='enemy', duration=(remaining - 0.01) / 60,
                    interval=CORE_INTERVAL_FRAMES / 60, snapshot=False,
                    action=DEFINITION.action('core_tick', state.skill_level, 'final'),
                ))

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key in ('skill_tap', 'skill_hold') and ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=False)
            ctx.particles(PARTICLE_COUNT, 'electro')

    def on_event(ctx, event):
        if not isinstance(event, ReactionEvent) or event.reaction != Reaction.STELLAR_CONDUCT:
            return
        state = ctx.state
        if state is None:
            return
        window = (
            A1_OVERLOAD_BEACON_WINDOW
            if ctx.member.character.ascension >= 1 and state.core_mode == 'overload'
            else STELLAR_BEACON_WINDOW
        )
        running['beacon_end'] = ctx.frame + int(window * 60)
        if not running['beacon_active']:
            running['beacon_active'] = True

            def tick():
                if ctx.frame > running['beacon_end']:
                    running['beacon_active'] = False
                    return
                effects = ActionEffects()
                grant_beacons(ctx.world, ctx.state, ctx.member, 1, effects)
                ctx.run_effects(effects, '星超导·递变信标')
                if ctx.frame + STELLAR_BEACON_INTERVAL_FRAMES <= running['beacon_end']:
                    ctx.schedule(ctx.frame + STELLAR_BEACON_INTERVAL_FRAMES, tick)
                else:
                    running['beacon_active'] = False

            ctx.schedule(ctx.frame + STELLAR_BEACON_INTERVAL_FRAMES, tick)

    def followup_delay(ctx, followup, ordinal):
        key = followup.skill.source.key if followup.skill.source else ''
        if key in ('c4_conduct', 'core_consume', 'core_detonate'):
            return C4_DELAY_FRAMES
        return None

    def expire_state(ctx, key, target):
        name = key.removeprefix('mitya.')
        if not key.startswith('mitya.') or name not in EXPIRY_KEYS:
            return False
        effects = ActionEffects()
        expire_in_place(ctx.world, name, effects)
        if effects.followups or effects.state_events:
            ctx.run_effects(effects, f'米提亚·{name}到期')
        return True

    return BattleAdapter(
        normal_count=3,
        talent_categories=TALENT_CATEGORIES,
        action_params={'charged_attack': CHARGE_PARAMS},
        resolve_action=resolve_action,
        adjust_timing=adjust_timing,
        prepare_inputs=prepare_inputs,
        prepare_hit=prepare_hit,
        sample_cast=sample_cast,
        resolved=resolved,
        on_event=on_event,
        followup_delay=followup_delay,
        state_event=state_event,
        expire_state=expire_state,
    )

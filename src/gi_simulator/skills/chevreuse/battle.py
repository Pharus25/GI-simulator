"""夏沃蕾的时间相关特例：产球、流涌之刃与二命殉爆的限频和延迟、四命免冷却长按、治疗节奏与六命全队治疗。"""
import math
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from .definition import (SKILL_COOLDOWN_START, HEAL_FIRST, HEAL_INTERVAL, ARKHE_DELAY, PARTICLES, PARTICLE_GATE_FRAMES,
                         C2_DELAY, C2_INTERVAL)
from .mechanics import EXPIRY_KEYS, expire_in_place, record_rule

SKILL_HITS = {'skill_press': 'skill', 'skill_hold': 'skill_hold', 'skill_overcharged': 'skill_hold'}
ARKHE_GATE = 600
C6_HEAL_DELAY = 720


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def battle_adapter():
    queued = {'c6': False}

    def adjust_timing(ctx, key, previous, timing, origins):
        """四命：施放元素爆发后，长按施放不进入冷却（至多两次）。"""
        if key == 'skill_hold' and ctx.state is not None and ctx.state.c4_shots:
            timing.cooldown_frames = 0

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key not in SKILL_HITS:
            return
        cast = SKILL_HITS[source.key]
        if ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
            ctx.particles(PARTICLES, 'pyro')
        if ctx.ready('arkhe'):
            ctx.gate('arkhe', ARKHE_GATE, inclusive=True)
            ctx.schedule(ctx.frame + ARKHE_DELAY[cast], lambda: ctx.start_action('arkhe'))
        if cast == 'skill_hold' and _cons(ctx) >= 2 and ctx.ready('c2'):
            ctx.gate('c2', C2_INTERVAL * 60, inclusive=True)
            record_rule('c2', True, '长按施放命中，引发连锁殉爆')
            low, high = C2_DELAY
            for _ in range(2):
                delay = int(60 * (low + ctx.random() * (high - low)))
                ctx.schedule(ctx.frame + delay, lambda: ctx.start_action('c2_explosion'))

    def configure_period(ctx, execution, effect, period):
        if effect.effect_id != 'chevreuse.heal':
            return
        start = SKILL_COOLDOWN_START[execution.action.key]
        period.first, period.interval = start + HEAL_FIRST, HEAL_INTERVAL
        if _cons(ctx) >= 6 and not queued['c6']:
            queued['c6'] = True

            def team_heal():
                queued['c6'] = False
                ctx.start_action('c6_heal')
            ctx.schedule(execution.start + start + C6_HEAL_DELAY, team_heal)

    def refresh_period(ctx, effect, previous):
        """治疗仍在持续时再次施放（四命）：只延长持续时间，不重新开始治疗节奏（gcsim）。"""
        if effect.effect_id != 'chevreuse.heal' or previous is None or ctx.frame > previous['end']:
            return False
        previous['end'] = ctx.frame + math.ceil(effect.duration * 60)
        return True

    def expire_state(ctx, key, target):
        name = key.removeprefix('chevreuse.')
        if not key.startswith('chevreuse.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(normal_count=4, adjust_timing=adjust_timing, resolved=resolved,
                         configure_period=configure_period, refresh_period=refresh_period, expire_state=expire_state,
                         talent_categories={'arkhe': 'skill', 'c2_explosion': 'skill', 'heal_tick': 'skill',
                                            'c6_heal': 'skill'})

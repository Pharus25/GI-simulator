"""塔利雅的时间相关特例：西风之眷延后生效、祝颂计数与冻结触发、护盾重新唤出、攻击速度、产球与到期。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.watchers import normal_attack_ongoing
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, ShieldEndEvent
from .definition import (A1_INTERVAL, A1_STACKS, A4_MAX_SPEED, A4_PER_1000_HP, BENISON_HIT_GATE_FRAMES, BENISON_LIMIT,
                         C6_SPEED, REGEN_AFTER_BREAK_FRAMES, REGEN_AFTER_STACK_FRAMES, SHIELD_NAME, SKILL_PARTICLES,
                         SKILL_PARTICLE_GATE_FRAMES, BURST_NAME)
from .mechanics import (EXPIRY_KEYS, SHIELD_KEY, cons_of, count_normal_hit, expire_in_place, gain_benison,
                        regenerate_shield)
from .models import DahliaInputs

# gcsim：施放爆发 31 帧后进入西风之眷并唤出第一面护盾（伤害在第 30 帧命中）。
FAVOR_DELAY = 31


def battle_adapter():
    # 每场战斗独立：西风之眷的结束帧（护盾重新唤出时的剩余时间）与是否已安排重新唤出。
    timers = {'favor_end': None, 'regen_pending': False}

    def prepare_inputs(ctx, execution):
        if execution.actor != ctx.owner or getattr(execution.action, 'key', '') != 'burst':
            return
        ctx.world.character_inputs[ctx.owner] = DahliaInputs(defer_favor=True)

    def sample_cast(ctx, execution):
        if execution.actor == ctx.owner and getattr(execution.action, 'key', '') == 'burst':
            ctx.schedule(ctx.frame + FAVOR_DELAY, lambda: ctx.start_action('favor'))

    def state_event(ctx, event):
        if event.key == 'dahlia.favor' and event.operation == 'refresh' and event.duration is not None:
            timers['favor_end'] = ctx.frame + math.ceil(event.duration * 60)
        return False

    def remaining(ctx):
        end = timers['favor_end']
        return 0 if end is None or ctx.state is None or not ctx.state.favor else end - ctx.frame

    def try_regen(ctx, delay):
        """有祝颂且西风之眷剩余时间不少于延迟时，``delay`` 帧后消耗一层重新唤出护盾（gcsim tryRegenShield）。

        已安排时不再重复安排（gcsim 会重复排队并多消耗一层，这里视为同一次唤出）。"""
        state = ctx.state
        if state is None or state.benison <= 0 or timers['regen_pending'] or remaining(ctx) < delay:
            return
        timers['regen_pending'] = True

        def regen():
            timers['regen_pending'] = False
            left = remaining(ctx)
            if left <= 0:
                return
            effects = ActionEffects()
            # 护盾持续到西风之眷结束：按帧换算时向上取整，减去极小量避免多出一帧。
            if regenerate_shield(ctx.world, effects, ctx.state, ctx.member, (left - 1e-6) / 60):
                ctx.run_effects(effects, SHIELD_NAME)
        ctx.schedule(ctx.frame + delay, regen)

    def gained(ctx, effects, count):
        if effects.energy_events or effects.state_events or effects.emitted_events:
            ctx.run_effects(effects, BURST_NAME)
        if count and not ctx.state.shield_active:
            try_regen(ctx, REGEN_AFTER_STACK_FRAMES)

    def observe_hit(ctx, execution, skill):
        """西风之眷期间当前场上角色的普通攻击命中：每四次获得一层祝颂（命中计数间隔 0.05 秒）。"""
        state = ctx.state
        if (state is None or not state.favor or execution.actor != ctx.active_id or skill.damage_type != 'normal'
                or state.benison_generated >= BENISON_LIMIT or not ctx.ready('benison_hit')):
            return
        ctx.gate('benison_hit', BENISON_HIT_GATE_FRAMES, inclusive=True)
        effects = ActionEffects()
        gained(ctx, effects, count_normal_hit(ctx.world, effects, state, ctx.member))

    def on_event(ctx, event):
        state = ctx.state
        if state is None:
            return
        if isinstance(event, ShieldEndEvent) and event.key == SHIELD_KEY and event.reason == 'broken':
            try_regen(ctx, REGEN_AFTER_BREAK_FRAMES)
        elif (isinstance(event, ReactionEvent) and event.reaction == Reaction.FREEZE and state.favor
              and ctx.member.character.ascension >= 1 and ctx.ready('a1')):
            ctx.gate('a1', A1_INTERVAL * 60, inclusive=True)
            effects = ActionEffects()
            count = gain_benison(ctx.world, effects, state, ctx.member, A1_STACKS)
            gained(ctx, effects, count)

    def resolved(ctx, execution, skill):
        """雾雨秘迹命中：3 个水元素微粒（0.5 秒一次）。"""
        source = skill.source
        if (source is None or source.character_id != ctx.owner or source.key != 'skill'
                or not ctx.ready('particles')):
            return
        ctx.gate('particles', SKILL_PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(SKILL_PARTICLES, 'hydro')

    def party_attack_speed(ctx, actor):
        """突破四与六命：西风之眷期间当前场上角色的普通攻击攻击速度提升。

        gcsim 只在普通攻击状态中生效：在该角色上一段普攻动画内开始的下一段普攻（首段不加速）。
        """
        state = ctx.state
        if state is None or not state.favor or actor != ctx.active_id:
            return 0
        if not normal_attack_ongoing(ctx) or ctx.foreground.actor != actor:
            return 0
        speed = 0.0
        if ctx.member.character.ascension >= 4:
            hp = resolve_member_stats(ctx.world, ctx.index)['hp']
            speed += min(hp / 1000 * A4_PER_1000_HP, A4_MAX_SPEED) / 100
        if cons_of(ctx.member) >= 6:
            speed += C6_SPEED / 100
        return speed

    def expire_state(ctx, key, target):
        name = key.removeprefix('dahlia.')
        if not key.startswith('dahlia.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(normal_count=4, prepare_inputs=prepare_inputs, sample_cast=sample_cast, state_event=state_event,
                         observe_hit=observe_hit, on_event=on_event, resolved=resolved,
                         party_attack_speed=party_attack_speed, expire_state=expire_state)

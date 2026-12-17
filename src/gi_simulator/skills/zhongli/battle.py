"""钟离的时间相关特例：岩脊共鸣节奏、长按时的岩脊伤害附着、产球、岩脊消失、玉璋护盾受击（突破一、六命）与击破。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from .definition import (CHARACTER_ID, DEFINITION, HOLD_FRAME, HOLD_PARAMS, PRESS_STELE_FRAME, SHIELD_NAME, RESONANCE_INTERVAL, RESONANCE_TICKS, PARTICLE_GATE_FRAMES,
                         PARTICLE_CHANCE)
from .mechanics import STELE_EFFECTS, STELE_FRAMES, jade_shield, owner, stele_expired


def adjust_timing(ctx, key, previous, timing, origins):
    """长按：长按伤害（1U）与新岩脊（2U）同帧；岩脊已达上限或 ``nostele`` 时只有长按伤害。"""
    if key != 'skill_hold' or origins.get('hit_frames') != 'builtin':
        return
    from .mechanics import creates_stele
    if ctx.state is not None and not creates_stele(ctx.action_params, ctx.state, ctx.member):
        timing.hit_frames = timing.hit_frames[:1]
        timing.hit_applications = {}
    else:
        timing.hit_applications = {1: AttachmentConfig(aura_units=2)}


def configure_period(ctx, execution, effect, period):
    if effect.effect_id in STELE_EFFECTS:
        # 周期锚点是施放起点（长按的生效帧为第 0 帧，以便长按伤害在施放时锁面板，同 gcsim）；首跳在创造岩脊后 2 秒。
        hold = getattr(execution.action, 'key', '') == 'skill_hold'
        period.first = (HOLD_FRAME if hold else PRESS_STELE_FRAME) + RESONANCE_INTERVAL
        period.interval, period.count = RESONANCE_INTERVAL, RESONANCE_TICKS
        key = effect.effect_id

        def destroy():
            period = ctx.get_period(key)
            if period is not None:
                period['end'] = ctx.frame
                ctx.expire_period(key, period)
                period['end'] = math.inf  # 原定的到期不再生效

        created = execution.start + (HOLD_FRAME if hold else PRESS_STELE_FRAME)
        # 优先级 2：排在岩脊的初始伤害之后。
        ctx.schedule(created, lambda: ctx.spawn_construct(key, STELE_FRAMES, destroy), priority=2)


def resolved(ctx, execution, skill):
    """岩脊创造与共鸣命中：1.5 秒内一次，50% 概率 1 个岩元素微粒（gcsim）。"""
    source = skill.source
    if (source is None or source.character_id != ctx.owner or source.key not in ('stele', 'resonance')
            or not ctx.ready('particles')):
        return
    ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
    if ctx.random() < PARTICLE_CHANCE:
        ctx.particles(1, 'geo')


def expire_period(ctx, key):
    if key in STELE_EFFECTS:
        stele_expired(ctx.world)


def initialize(ctx, supplied):
    if ctx.state is not None:
        ctx.state.defer_shield = True


def resonate(ctx, execution):
    """原岩共鸣：场上每个其他岩元素创造物（钟离的岩脊之间不共鸣）各再造成一次同面板的共鸣伤害（gcsim ``resonance``）。

    gcsim 只计岩脊 8 米内的造物；本项目不模拟站位，视为都在范围内。"""
    from .models import ZhongliInputs
    others = sum(1 for owner_id, key in ctx.construct_owners if not (owner_id == ctx.owner and key in STELE_EFFECTS))
    execution.inputs[ctx.owner] = ctx.world.character_inputs[ctx.owner] = ZhongliInputs(resonating=others)
    execution.timing.hit_frames = execution.timing.hit_frames[:1] * (1 + others)


def sample_cast(ctx, execution):
    """长按：gcsim 在第 48 帧先结算长按伤害与岩脊初始伤害，再形成玉璋护盾，两段都吃不到护盾减抗与岩共鸣。"""
    key = getattr(execution.action, 'key', '')
    if execution.actor == ctx.owner and key in ('resonance', 'resonance_2'):
        resonate(ctx, execution)
        return
    if execution.actor != ctx.owner or execution.background or key != 'skill_hold':
        return
    level = DEFINITION.action_level(ctx.world, 'combat2')

    def shield():
        effects = ActionEffects()
        index, _ = owner(ctx.world)
        jade_shield(ctx.world, effects, level, index)
        ctx.run_effects(effects, SHIELD_NAME)
        # gcsim 的伤害事件（OnEnemyDamage）在帧末派发，此时玉璋护盾已形成：长按命中本身吃不到坚定之岩，
        # 却会触发坚定之岩的岩抗降低（敌人岩元素抗性 -20%，15 秒）。
        from gi_simulator.engine.resonance import geo_shred
        shred = geo_shred(ctx.world, ctx.owner)
        if shred is not None:
            ctx.run_effects(ActionEffects(applied_effects=[shred]), '坚定之岩')
    # 优先级 2：排在同帧的两段命中与动作收尾之后。
    ctx.schedule(execution.start + HOLD_FRAME, shield, priority=2)



SHIELD_KEY = f'character:{CHARACTER_ID}'


def shield_damaged(ctx, key, damage):
    """玉璋护盾受到伤害：六命为当前场上角色恢复伤害 40% 的生命值（至多其生命值上限的 8%），突破一叠加坚璧。"""
    from gi_simulator.engine.member_stats import resolve_member_stats
    from gi_simulator.models.actions import HealingEffect
    from gi_simulator.models.constellations import constellation_level
    from gi_simulator.models.enums import ScalingStat
    from gi_simulator.models.healing import Healing
    from .definition import A1_MAX_STACKS, C6_NAME, C6_HEAL_RATIO, C6_HEAL_CAP
    from .mechanics import record_rule
    state, member = ctx.state, ctx.member
    if key != SHIELD_KEY or state is None:
        return
    if constellation_level(member.character, member.constellation) >= 6:
        cap = resolve_member_stats(ctx.world, ctx.world.active_index)['hp'] * C6_HEAL_CAP / 100
        heal = min(damage * C6_HEAL_RATIO / 100, cap)
        record_rule('c6', True, '玉璋护盾受到伤害，治疗当前场上角色', amount=heal)
        ctx.run_effects(ActionEffects(healings=[HealingEffect(target='active', healing=Healing(
            name=C6_NAME, scaling_stat=ScalingStat.HP, multiplier=0, flat=heal))]), C6_NAME)
    if member.character.ascension >= 1 and state.fortify_stacks < A1_MAX_STACKS:
        state.fortify_stacks += 1
        record_rule('a1', True, '玉璋护盾受到伤害，获得坚璧', stacks=state.fortify_stacks)


def on_event(ctx, event, created):
    """记录玉璋护盾生成帧；护盾消失时坚璧清零，被击破时最后一次减抗保留 60 帧后结束（gcsim 每 18 帧施加 1 秒）。"""
    from gi_simulator.models.events import ShieldEndEvent, ShieldEvent
    from .definition import SHRED_TICK_FRAMES, SHRED_HOLD_FRAMES
    from .mechanics import record_rule, shield_shred
    if isinstance(event, ShieldEvent) and event.shield_key == SHIELD_KEY:
        created['frame'] = ctx.frame
        return
    if not isinstance(event, ShieldEndEvent) or event.key != SHIELD_KEY or ctx.state is None:
        return
    ctx.state.fortify_stacks = 0
    if event.reason != 'broken' or 'frame' not in created:
        return
    last = created['frame'] + (ctx.frame - created['frame']) // SHRED_TICK_FRAMES * SHRED_TICK_FRAMES
    remaining = last + SHRED_HOLD_FRAMES - ctx.frame
    record_rule('shield', True, '玉璋护盾被击破，减抗不再刷新', remaining_frames=remaining)
    ctx.run_effects(ActionEffects(applied_effects=[shield_shred(remaining / 60)]), SHIELD_NAME)


def battle_adapter():
    created = {}  # 每场战斗一份：最近一面玉璋护盾的生成帧
    return BattleAdapter(shield_damaged=shield_damaged, on_event=lambda ctx, event: on_event(ctx, event, created),
                         normal_count=6, action_params={'skill_hold': HOLD_PARAMS}, adjust_timing=adjust_timing, configure_period=configure_period,
                         initialize=initialize, sample_cast=sample_cast, resolved=resolved,
                         expire_period=expire_period)

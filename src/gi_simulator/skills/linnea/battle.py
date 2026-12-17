"""莉奈娅的时间相关特例：露米形态与周期切换、投喂窗口与暂停、产球冷却、满辉二命谐奏与到期。"""
import math
from enka.enums.gi import Element
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects, PeriodicEffect
from gi_simulator.models.constellations import constellation_level
from .definition import (
    DEFINITION, LUMI_AFTER_HEAVY_FRAMES, LUMI_ATTACKS_PER_CYCLE, LUMI_FIRST_ATTACK_FRAMES, LUMI_HEAVY_DELAY_FRAMES,
    LUMI_NAME, LUMI_NORMAL_FIRST_FRAMES, LUMI_NORMAL_INTERVAL_FRAMES,
    LUMI_PUMMEL_SECOND_HIT_FRAMES, LUMI_SUPER_INTERVAL_FRAMES,
    PARTICLE_COUNT, PARTICLE_GATE_FRAMES, SKILL_FEED_WINDOW_FRAMES,
)
from .mechanics import EXPIRY_KEYS, apply_lumi_shred, expire_in_place, gleam

TALENT_CATEGORIES = {
    'aimed_shot': 'normal',
    'skill_feed': 'skill',
    'lumi_tick': 'skill',
    'heal_tick': 'burst',
}

LUMI_PERIOD = 'linnea.lumi'
# 第三次攻击的时刻按加力重锤排（第二次后 109 帧）；没有月笼、仍是捶捶乱打时，命中顺延到第二次后 141 帧。
LUMI_LATE_PUMMEL_FRAMES = LUMI_SUPER_INTERVAL_FRAMES - LUMI_HEAVY_DELAY_FRAMES
LAST_SLOT = LUMI_ATTACKS_PER_CYCLE - 1


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _pause_for_feed(ctx, execution):
    """连续点按期间不消耗露米持续时间：露米与突破一减抗的结束时刻各顺延点按的帧数。

    在投喂动作生效（露米转为究极厉害形态）之后的同一帧执行，不在 prepare_inputs 中结算，以免替换当前动作上下文。
    """
    state = ctx.state
    period = ctx.get_period(LUMI_PERIOD)
    if state is None or state.lumi_form != 'ultimate' or period is None or ctx.frame > period['end']:
        return
    period['end'] += math.ceil(execution.timing.duration_frames)
    ctx.schedule(period['end'], lambda: ctx.expire_period(LUMI_PERIOD, period), priority=2)
    effects = ActionEffects()
    apply_lumi_shred(ctx.world, effects, ctx.member, (period['end'] - ctx.frame) / 60)
    ctx.run_effects(effects, LUMI_NAME)


def battle_adapter():
    def prepare_inputs(ctx, execution):
        state = ctx.state
        if state is None:
            return
        key = getattr(execution.action, 'key', '')
        if not execution.background:
            if not (execution.actor == ctx.owner and key in ('skill', 'skill_feed')):
                state.can_feed = False
        own = execution.actor == ctx.owner
        starting = ctx.frame == execution.start
        if own and key == 'skill' and starting:
            # 投喂须在战技动作结束后 SKILL_FEED_WINDOW_FRAMES 帧内（含）开始。
            ctx.gate('feed_window', execution.timing.duration_frames + SKILL_FEED_WINDOW_FRAMES, inclusive=True)
        if own and key == 'skill_feed' and starting:
            if ctx.ready('feed_window'):
                state.can_feed = False
            elif ctx.ready('feed_pause'):
                # 同一动作开始帧可能多次调用 prepare_inputs，只顺延一次。
                ctx.gate('feed_pause', 1, inclusive=False)
                ctx.schedule(ctx.frame, lambda: _pause_for_feed(ctx, execution), priority=2)
        if own and key == 'lumi_tick':
            state.moondrift = ctx.moondrift is not None

    def party_switch(ctx, previous, current):
        if ctx.state is not None:
            ctx.state.can_feed = False

    def adjust_timing(ctx, key, previous, timing, origins):
        state = ctx.state
        if key != 'lumi_tick' or state is None:
            return
        last_slot = state.lumi_form == 'super' and state.lumi_attack_index == LAST_SLOT
        if last_slot and ctx.moondrift is not None:
            # 加力重锤是直接月结晶：0U、不计 ICD（引擎对直接月伤害默认不附着，不继承动作级 aura_units）。
            timing.hit_frames = [0.0]
        else:
            offset = float(LUMI_LATE_PUMMEL_FRAMES) if last_slot else 0.0
            timing.hit_frames = [offset, offset + LUMI_PUMMEL_SECOND_HIT_FRAMES]

    def allow_tick(ctx, effect):
        """究极厉害形态（投喂中、百万吨重锤命中前）露米不进行周期攻击；命中后由 after_hit 重排周期。"""
        state = ctx.state
        return effect.effect_id != LUMI_PERIOD or state is None or state.lumi_form != 'ultimate'

    def configure_period(ctx, execution, effect, period):
        if effect.effect_id != LUMI_PERIOD or ctx.state is None:
            return
        if ctx.state.lumi_form == 'normal':
            period.first = float(LUMI_NORMAL_FIRST_FRAMES)
            period.interval = float(LUMI_NORMAL_INTERVAL_FRAMES)
        else:
            period.first = float(LUMI_FIRST_ATTACK_FRAMES)
            period.interval = float(LUMI_SUPER_INTERVAL_FRAMES)

    def next_tick(ctx, effect, index):
        """超厉害形态三次一轮：捶捶乱打后 141 帧、第二次后 109 帧接第三次，加力重锤后 61 帧开始下一轮。

        在本次攻击开始的同一帧询问，此时机制尚未推进，``lumi_attack_index`` 仍是本次攻击的序号，
        与 adjust_timing 用同一条件判断本次是否为加力重锤。
        """
        state = ctx.state
        if effect.effect_id != LUMI_PERIOD or state is None or state.lumi_form != 'super':
            return None
        slot = state.lumi_attack_index
        if slot == LAST_SLOT:
            heavy = ctx.moondrift is not None
            return LUMI_AFTER_HEAVY_FRAMES if heavy else LUMI_LATE_PUMMEL_FRAMES + LUMI_SUPER_INTERVAL_FRAMES
        return LUMI_HEAVY_DELAY_FRAMES if slot == LAST_SLOT - 1 else LUMI_SUPER_INTERVAL_FRAMES

    def refresh_period(ctx, effect, previous):
        """元素爆发在露米已出击时仅重置持续时间，不改变当前形态与攻击节奏。"""
        if effect.effect_id != LUMI_PERIOD or previous is None or ctx.frame > previous['end']:
            return False
        if getattr(ctx.world.action, 'key', '') != 'burst':
            return False
        previous['end'] = ctx.frame + math.ceil(effect.duration * 60)
        ctx.schedule(previous['end'], lambda: ctx.expire_period(effect.effect_id, previous), priority=2)
        return True

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key in ('lumi_pummel', 'lumi_heavy', 'lumi_megaton') and ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=False)
            ctx.particles(PARTICLE_COUNT, 'geo')
        if source.key in ('lumi_heavy', 'lumi_megaton') and _cons(ctx) >= 2 and gleam(ctx.world):
            contributors = {m.character.id for m in ctx.world.party if m.character.element in (Element.HYDRO, Element.GEO)}
            ctx.moondrift_harmony(contributors)

    def after_hit(ctx, execution):
        """百万吨重锤命中后（after_direct_hit 已切至普通厉害形态），按剩余持续时间重排露米周期（132 帧后首次、321 帧间隔）。"""
        if execution.actor != ctx.owner or getattr(execution.action, 'key', '') != 'skill_feed':
            return
        state = ctx.state
        if state is None or not state.lumi_active or state.lumi_form != 'normal':
            return
        period = ctx.get_period(LUMI_PERIOD)
        if period is None or ctx.frame >= period['end']:
            return
        remaining_frames = period['end'] - ctx.frame
        ctx.start_period(PeriodicEffect(
            effect_id=LUMI_PERIOD, source_id=ctx.owner, name=LUMI_NAME, target='enemy',
            duration=(remaining_frames - 0.01) / 60,
            action=DEFINITION.action('lumi_tick', state.skill_level, 'final')))

    def expire_period(ctx, key):
        if key == LUMI_PERIOD:
            expire_in_place(ctx.world, 'lumi')

    def expire_state(ctx, key, target):
        name = key.removeprefix('linnea.')
        if not key.startswith('linnea.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=3,
        talent_categories=TALENT_CATEGORIES,
        prepare_inputs=prepare_inputs,
        party_switch=party_switch,
        adjust_timing=adjust_timing,
        allow_tick=allow_tick,
        configure_period=configure_period,
        next_tick=next_tick,
        refresh_period=refresh_period,
        resolved=resolved,
        after_hit=after_hit,
        expire_period=expire_period,
        expire_state=expire_state,
    )

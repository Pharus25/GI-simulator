"""莉奈娅的时间相关特例：露米形态与周期切换、投喂前置校验、产球冷却、满辉二命谐奏与到期。"""
import math
from enka.enums.gi import Element
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import PeriodicEffect
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .definition import (
    DEFINITION, LUMI_FIRST_ATTACK_FRAMES, LUMI_ICD_FRAMES, LUMI_ICD_HITS, LUMI_NAME,
    LUMI_NORMAL_INTERVAL_FRAMES, LUMI_PUMMEL_SECOND_HIT_FRAMES, LUMI_SUPER_INTERVAL_FRAMES,
    PARTICLE_COUNT, PARTICLE_GATE_FRAMES,
)
from .mechanics import EXPIRY_KEYS, expire_in_place, gleam

TALENT_CATEGORIES = {
    'aimed_shot': 'normal',
    'skill_feed': 'skill',
    'lumi_tick': 'skill',
    'heal_tick': 'burst',
}

LUMI_PERIOD = 'linnea.lumi'


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def battle_adapter():
    def prepare_inputs(ctx, execution):
        state = ctx.state
        if state is None:
            return
        key = getattr(execution.action, 'key', '')
        if not execution.background:
            if not (execution.actor == ctx.owner and key in ('skill', 'skill_feed')):
                state.can_feed = False
        if execution.actor == ctx.owner and key == 'lumi_tick':
            state.moondrift = ctx.moondrift is not None

    def party_switch(ctx, previous, current):
        if ctx.state is not None:
            ctx.state.can_feed = False

    def adjust_timing(ctx, key, previous, timing, origins):
        state = ctx.state
        if key != 'lumi_tick' or state is None:
            return
        will_heavy = state.lumi_form == 'super' and ctx.moondrift is not None and state.lumi_next_heavy
        if will_heavy:
            timing.hit_frames = [0.0]
            timing.hit_applications = {
                0: AttachmentConfig(aura_units=1.0, icd_group='linnea.lumi',
                                    icd_frames=float(LUMI_ICD_FRAMES), icd_hits=LUMI_ICD_HITS),
            }
        else:
            timing.hit_frames = [0.0, float(LUMI_PUMMEL_SECOND_HIT_FRAMES)]

    def configure_period(ctx, execution, effect, period):
        if effect.effect_id != LUMI_PERIOD or ctx.state is None:
            return
        if ctx.state.lumi_form == 'normal':
            period.first = float(LUMI_NORMAL_INTERVAL_FRAMES)
            period.interval = float(LUMI_NORMAL_INTERVAL_FRAMES)
        else:
            period.first = float(LUMI_FIRST_ATTACK_FRAMES)
            period.interval = float(LUMI_SUPER_INTERVAL_FRAMES)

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
            ctx.gate('particles', PARTICLE_GATE_FRAMES)
            ctx.particles(PARTICLE_COUNT, 'geo')
        if source.key in ('lumi_heavy', 'lumi_megaton') and _cons(ctx) >= 2 and gleam(ctx.world):
            contributors = {m.character.id for m in ctx.world.party if m.character.element in (Element.HYDRO, Element.GEO)}
            ctx.moondrift_harmony(contributors)

    def after_hit(ctx, execution):
        """百万吨重锤命中后（after_direct_hit 已切至普通厉害形态），按剩余持续时间重排露米周期为 300 帧间隔。"""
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
        configure_period=configure_period,
        refresh_period=refresh_period,
        resolved=resolved,
        after_hit=after_hit,
        expire_period=expire_period,
        expire_state=expire_state,
    )

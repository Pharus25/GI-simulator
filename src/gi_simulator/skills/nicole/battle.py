"""尼可的时间相关特例：突破一的观测、二命减抗刷新、产球、奥迹造影延迟与触发间隔、普攻起手与到期。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.catalog.affiliations import is_hexerei
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from .definition import (A1_NAME, A1_OBSERVE_SECONDS, C2_NAME, C2_TICK_FRAMES, PROJECTION_NAME, C1_PROJECTION_NAME,
                         PROJECTION_DELAY_FRAMES, SKILL_PARTICLES, SKILL_PARTICLE_GATE_FRAMES, NORMAL_LOOP_WINDUP,
                         AFTER_CHARGED_WINDUP, IDLE_CHARGED_SAVING)
from .mechanics import EXPIRY_KEYS, c2_effect, expire_in_place, observe, on_switch

# gcsim internal/characters/nicole/burst.go:145,149、cons.go:38,42,190,193（AddStatus + StatusIsActive）：
# 冷却状态在到期当帧仍有效，与显式模式共用 StateEvent，故在到期帧 +1 帧（priority=0）清除。
ICD_KEYS = ('nicole.projection_icd', 'nicole.c1_icd', 'nicole.c4_icd')


def _shift(timing, frames):
    timing.duration_frames += frames
    timing.hit_frames = [f + frames for f in timing.hit_frames]
    timing.transition_frames = {k: v + frames for k, v in timing.transition_frames.items()}


def adjust_timing(ctx, key, previous, timing, origins):
    """gcsim：普攻循环回到第一段时起手多 7 帧；重击后接普攻多 3 帧；待机（含切人后）起手的重击少 2 帧。"""
    if key.startswith('normal_attack_'):
        if previous == 'charged':
            _shift(timing, AFTER_CHARGED_WINDUP)
        elif previous == 'normal' and key == 'normal_attack_1':
            _shift(timing, NORMAL_LOOP_WINDUP)
    elif key == 'charged_attack' and previous == '':
        # 命中帧不变（gcsim 只缩短动作帧）。
        timing.duration_frames -= IDLE_CHARGED_SAVING
        timing.transition_frames = {k: v - IDLE_CHARGED_SAVING for k, v in timing.transition_frames.items()}


def resolved(ctx, execution, skill):
    """战技命中产生 5 个火元素微粒（0.5 秒一次，gcsim）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key != 'skill' or execution.actor != ctx.owner:
        return
    if ctx.ready('particles'):
        ctx.gate('particles', SKILL_PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(SKILL_PARTICLES, 'pyro')


def followup_delay(ctx, followup, ordinal):
    return PROJECTION_DELAY_FRAMES if followup.reason in (PROJECTION_NAME, C1_PROJECTION_NAME) else None


def party_switch(ctx, previous, current):
    """突破一：退场还原圣祝之引；切入尼可以外的角色后观测 3 秒（魔导角色立即）再升变，期间再次切人则取消。"""
    if ctx.state is None:
        return
    on_switch(ctx.world, previous, current)
    version = ctx.version('a1')
    if current == ctx.owner or ctx.member.character.ascension < 1:
        return
    target = next(m.character for m in ctx.world.party if m.character.id == current)
    delay = 0 if is_hexerei(target) else A1_OBSERVE_SECONDS * 60

    def upgrade_observed():
        if ctx.current('a1', version):
            ctx.run_effects(observe(ctx.world, current), A1_NAME)

    ctx.schedule(ctx.frame + delay, upgrade_observed)


def _icd_event(ctx, event):
    """触发间隔：到期当帧仍算冷却中，下一帧（先于该帧的命中）才结束。"""
    if event.operation != 'refresh' or event.duration is None:
        return False
    slot = f'{event.key}:{event.target_id}'
    version = ctx.version(slot)
    key, target = event.key, event.target_id

    def expire():
        if ctx.current(slot, version):
            expire_state(ctx, key, target)

    ctx.schedule(ctx.frame + math.ceil(event.duration * 60) + 1, expire, priority=0)
    return True


def state_event(ctx, event):
    """二命：升变后每 0.3 秒刷新一次 1 秒的减抗，直到圣祝之引结束（gcsim c2Ticker，每次升变重新计时）。"""
    if event.key in ICD_KEYS:
        return _icd_event(ctx, event)
    if event.key != 'nicole.theosis' or event.operation != 'activate':
        return False
    member = ctx.member
    holder = event.target_id
    if constellation_level(member.character, member.constellation) < 2:
        return True
    version = ctx.version(f'c2:{holder}')

    def tick():
        state = ctx.state
        if not ctx.current(f'c2:{holder}', version) or state is None or not state.holds_theosis(holder):
            return
        ctx.run_effects(ActionEffects(applied_effects=[c2_effect(ctx.world, holder)]), C2_NAME)
        ctx.schedule(ctx.frame + C2_TICK_FRAMES, tick)

    ctx.schedule(ctx.frame + C2_TICK_FRAMES, tick)
    return True


def expire_state(ctx, key, target):
    name = key.removeprefix('nicole.')
    if not key.startswith('nicole.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name, target)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=3, adjust_timing=adjust_timing, resolved=resolved,
                         followup_delay=followup_delay, party_switch=party_switch, state_event=state_event,
                         expire_state=expire_state)

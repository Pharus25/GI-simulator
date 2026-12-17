"""纳西妲的时间相关特例：蕴种印生效时刻、灭净三业延迟、触发间隔与产球、六命延迟与状态到期。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from .definition import KARMA_DELAY_FRAMES, C6_DELAY_FRAMES, PARTICLE_GATE_FRAMES, PARTICLE_COUNT
from .mechanics import EXPIRY_KEYS, expire_in_place

# gcsim internal/characters/nahida/skill.go:185,191、cons.go:151,154（AddStatus + StatusIsActive）：
# 冷却状态在到期当帧仍有效，与显式模式共用 StateEvent，故在到期帧 +1 帧（priority=0）清除。
ICD_KEYS = ('nahida.karma_icd', 'nahida.c6_icd')


def resolved(ctx, execution, skill):
    """战技命中：蕴种印从下一帧起生效（已有蕴种印时不影响）；灭净三业命中：7 秒一次，3 个草元素微粒（gcsim）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner:
        return
    if source.key in ('skill_press', 'skill_hold') and ctx.state is not None and not ctx.state.seed:
        ctx.state.seed_pending = True
        ctx.schedule(ctx.frame + 1, lambda: _seed_active(ctx), priority=0)
    if source.key != 'tri_karma' or not ctx.ready('particles'):
        return
    ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
    ctx.particles(PARTICLE_COUNT, 'dendro')


def _seed_active(ctx):
    if ctx.state is not None:
        ctx.state.seed_pending = False


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return {'tri_karma': KARMA_DELAY_FRAMES, 'c6_karma': C6_DELAY_FRAMES}.get(key)


def expire_state(ctx, key, target):
    name = key.removeprefix('nahida.')
    if not key.startswith('nahida.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def state_event(ctx, event):
    """触发间隔：到期当帧仍算冷却中，下一帧（先于该帧的命中）才结束。"""
    if event.key not in ICD_KEYS or event.operation != 'refresh' or event.duration is None:
        return False
    key, version = event.key, ctx.version(event.key)

    def expire():
        if ctx.current(key, version):
            expire_state(ctx, key, None)

    ctx.schedule(ctx.frame + math.ceil(event.duration * 60) + 1, expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=4, resolved=resolved, followup_delay=followup_delay, state_event=state_event,
                         expire_state=expire_state)

"""纳西妲的时间相关特例：灭净三业延迟与产球、六命延迟与状态到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import KARMA_DELAY_FRAMES, C6_DELAY_FRAMES, PARTICLE_GATE_FRAMES, PARTICLE_COUNT
from .mechanics import EXPIRY_KEYS, expire_in_place


def resolved(ctx, execution, skill):
    """灭净三业命中：7 秒一次，3 个草元素微粒（gcsim）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key != 'tri_karma' or not ctx.ready('particles'):
        return
    ctx.gate('particles', PARTICLE_GATE_FRAMES)
    ctx.particles(PARTICLE_COUNT, 'dendro')


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return {'tri_karma': KARMA_DELAY_FRAMES, 'c6_karma': C6_DELAY_FRAMES}.get(key)


def expire_state(ctx, key, target):
    name = key.removeprefix('nahida.')
    if not key.startswith('nahida.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=4, resolved=resolved, followup_delay=followup_delay, expire_state=expire_state)

"""申鹤的时间相关特例：领域持续伤害次数、状态到期与一命战技充能；伤害规则留在 mechanics。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from .definition import BURST_TICKS, C2_EXTRA_TICKS, C1_SKILL_CHARGES
from .mechanics import expire_in_place, record_rule


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def charges(ctx, key):
    """一命：元素战技（点按与长按共用）可使用次数增加一次。"""
    if key != 'skill':
        return 1
    if _cons(ctx) >= 1:
        record_rule('c1_charges', True, '一命战技拥有两次可使用次数', charges=C1_SKILL_CHARGES)
        return C1_SKILL_CHARGES
    return 1


# gcsim burst.go：领域伤害成对结算，第 i 对首跳在 82 + 117i 帧（自第 47 帧起算），同对第二跳再隔 30 + 偏移帧。
BURST_PAIR_PERIOD = 117
BURST_PAIR_GAP = 30
BURST_TICK_OFFSETS = (0, 2, 4, 0, 2, 4, 0, 2, 4)


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'shenhe.burst_field' and period.count is None:
        period.count = BURST_TICKS + (C2_EXTRA_TICKS if _cons(ctx) >= 2 else 0)
        # 实际跳帧由 next_tick 给出；平均间隔按 gcsim 末跳反推，使引擎按次数算出的结束帧覆盖最后一跳。
        pairs = period.count // 2
        last = (pairs - 1) * BURST_PAIR_PERIOD + BURST_PAIR_GAP + BURST_TICK_OFFSETS[(pairs - 1) % len(BURST_TICK_OFFSETS)]
        period.interval = last / (period.count - 1)


def next_tick(ctx, effect, index):
    """领域持续伤害的不等间隔：同对两跳相隔 30/32/34 帧，对与对之间补足 117 帧。"""
    if effect.effect_id != 'shenhe.burst_field':
        return None
    pair, second = divmod(index, 2)
    gap = BURST_PAIR_GAP + BURST_TICK_OFFSETS[pair % len(BURST_TICK_OFFSETS)]
    return float(BURST_PAIR_PERIOD - gap if second else gap)


def expire_state(ctx, key, target):
    if key not in ('shenhe.quill', 'shenhe.field', 'shenhe.c4'):
        return False
    expire_in_place(ctx.world, key.split('.', 1)[1])
    return True


def battle_adapter():
    return BattleAdapter(normal_count=5, charges=charges, configure_period=configure_period,
                         expire_state=expire_state, next_tick=next_tick)

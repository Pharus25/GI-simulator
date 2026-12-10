"""幽谷祝祀的按帧抽样与窗口 / 判定间隔到期。

判定结果须在本次伤害结算前给出（gcsim ``OnEnemyHit``），因此在 ``prepare_hit`` 抽样；只在装备者在场、本动作含普通攻击
伤害且需要判定时抽取随机数，避免其他命中消耗随机序列。
"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import WINDOW_KEY, ICD_KEY
from .mechanics import expire_in_place, needs_roll
from .models import EchoesOfAnOfferingInputs


def prepare_hit(ctx, execution, hit):
    if execution.actor != ctx.owner or ctx.active_id != ctx.owner or not hit.hit:
        return
    if not any(d.damage_type == 'normal' for d in execution.effects.damages):
        return
    state = ctx.equipment_state()
    if not needs_roll(state) or state.chance >= 1:
        return
    # gcsim：Float64() > prob 时失败。
    hit.equipment_inputs.setdefault(ctx.owner, {})[ctx.extension] = EchoesOfAnOfferingInputs(
        proc=ctx.random() <= state.chance)


def expire_state(ctx, key, target):
    if key not in (WINDOW_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(prepare_hit=prepare_hit, expire_state=expire_state)

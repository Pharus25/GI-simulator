"""碧落之珑：激活/刷新「定土玉圭」后的延迟回能与 3 秒窗口到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from ...explanation import explain
from .definition import ENERGY_DELAY_FRAMES, SOURCE, WINDOW_KEY
from .mechanics import energy_tick_effects, expire_in_place


def state_event(ctx, event):
    if event.key != WINDOW_KEY or event.source_id != ctx.owner:
        return False
    src = ctx.version('energy')

    def restore():
        if not ctx.current('energy', src):
            return
        effects = energy_tick_effects(ctx.member.weapon, ctx.owner)
        explain(SOURCE, 'energy', owner_id=ctx.owner, amount=effects.energy_events[0].amount)
        ctx.run_effects(effects, '碧落之珑')

    ctx.schedule(ctx.frame + ENERGY_DELAY_FRAMES, restore)
    # 返回 False，让引擎继续按默认流程调度 3 秒窗口到期
    return False


def expire_state(ctx, window_key, target):
    if window_key != WINDOW_KEY:
        return False
    expire_in_place(ctx.equipment_state(), window_key)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event, expire_state=expire_state)

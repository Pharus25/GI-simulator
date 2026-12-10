"""圆顿每秒叠层与到期；伤害规则留在 mechanics。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import STACK_INTERVAL
from .mechanics import WINDOW_KEY, add_stacks_in_place, expire_in_place


def battle_adapter():
    # 每场战斗、每名装备者一个实例；一条每秒叠层的计时链，刷新圆顿时不重复启动。
    running = {'version': None}

    def tick(ctx, version):
        if not ctx.current('stacks', version):
            return
        if add_stacks_in_place(ctx.equipment_state(), 1) or not ctx.equipment_state().active:
            running['version'] = None
            return
        ctx.schedule(ctx.frame + STACK_INTERVAL * 60, lambda: tick(ctx, version))

    def state_event(ctx, event):
        if event.key == WINDOW_KEY and event.operation == 'refresh' and running['version'] is None:
            version = running['version'] = ctx.version('stacks')
            ctx.schedule(ctx.frame + STACK_INTERVAL * 60, lambda: tick(ctx, version))
        return False  # 到期仍由通用时间线安排

    def expire_state(ctx, key, target):
        if key != WINDOW_KEY:
            return False
        expire_in_place(ctx.equipment_state())
        ctx.version('stacks')
        running['version'] = None
        return True

    return BattleAdapter(state_event=state_event, expire_state=expire_state)

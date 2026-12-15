"""金律铸影：战斗开始奏响攻击力乐章、每 10 秒轮换以及 12 秒复调到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from ...explanation import explain
from .definition import CONTRA_BUFF_KEY, CONTRA_ICD_KEY, MOVEMENT_DURATION, MOVEMENT_ORDER, SOURCE
from .mechanics import expire_in_place

INTERVAL_FRAMES = MOVEMENT_DURATION * 60


def initialize(ctx, has_user_state):
    def start():
        state = ctx.equipment_state()
        if state.movement is None:
            state.movement = MOVEMENT_ORDER[0]
        explain(SOURCE, 'movement', owner_id=ctx.owner, movement=state.movement, frame=ctx.frame)
        ctx.schedule(ctx.frame + INTERVAL_FRAMES, switch)

    def switch():
        current = ctx.equipment_state()
        idx = (MOVEMENT_ORDER.index(current.movement) + 1) % len(MOVEMENT_ORDER)
        current.movement = MOVEMENT_ORDER[idx]
        explain(SOURCE, 'movement', owner_id=ctx.owner, movement=current.movement, frame=ctx.frame)
        ctx.schedule(ctx.frame + INTERVAL_FRAMES, switch)

    ctx.schedule(ctx.frame, start, priority=0)


def expire_state(ctx, key, target):
    if key not in (CONTRA_BUFF_KEY, CONTRA_ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(initialize=initialize, expire_state=expire_state)

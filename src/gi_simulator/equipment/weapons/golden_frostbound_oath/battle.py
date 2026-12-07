"""霜结的誓金枝：6 秒自身持续、每秒检测一次月笼（ctx.moondrift）并授予队友 2 秒增益。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import CHECK_INTERVAL, SELF_KEY, TEAM_DURATION, TEAM_KEY
from .mechanics import expire_in_place

CHECK_FRAMES = CHECK_INTERVAL * 60
TEAM_FRAMES = TEAM_DURATION * 60


def battle_adapter():
    ticker_src = None
    team_src = None

    def _expire_team(ctx, src):
        if team_src != src:
            return
        expire_in_place(ctx.equipment_state(), TEAM_KEY)

    def _ticker(ctx, src):
        nonlocal team_src
        if ticker_src != src or not ctx.equipment_state().self_active:
            return
        if ctx.moondrift is not None:
            ctx.equipment_state().team_active = True
            team_src = ctx.frame
            ctx.schedule(ctx.frame + TEAM_FRAMES, lambda s=team_src: _expire_team(ctx, s))
        ctx.schedule(ctx.frame + CHECK_FRAMES, lambda: _ticker(ctx, src))

    def state_event(ctx, event):
        nonlocal ticker_src
        if event.key == SELF_KEY and event.operation == 'refresh':
            ticker_src = ctx.frame
            _ticker(ctx, ctx.frame)
            return False  # 仍由引擎处理 SELF_KEY 的 6 秒到期
        return False

    def expire_state(ctx, window_key, target):
        if window_key not in (SELF_KEY, TEAM_KEY):
            return False
        expire_in_place(ctx.equipment_state(), window_key)
        return True

    return BattleAdapter(state_event=state_event, expire_state=expire_state)

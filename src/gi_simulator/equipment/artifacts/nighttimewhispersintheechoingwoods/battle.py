"""回声之林夜话的按帧强化判定（gcsim lastF）：

- 装备者在场获得结晶护盾：强化至护盾结束；护盾在装备者在场时结束：再保留 1 秒。
- 装备者退场时结晶护盾仍在：保留 1 秒；带着结晶护盾切入：强化至 max(护盾结束, 月笼状态结束)，并启动月笼检查。
- 月笼检查（施放元素战技时启动，但 gcsim 在本次窗口生效前检查，因此只有窗口已在时才会继续）：每 2 秒，装备者在场且
  窗口仍在时，附近有月笼则强化 2 秒，否则若上次检查的月笼状态仍在则强化 1 秒。
- 新的结晶护盾覆盖旧护盾（不触发旧护盾结束）。
"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.events import ShieldEvent
from .definition import LINGER, MOONDRIFT_TICK
from .mechanics import WINDOW_KEY, ENHANCED_KEY, expire_in_place

LINGER_FRAMES = LINGER * 60
TICK_FRAMES = MOONDRIFT_TICK * 60


def battle_adapter():
    track = {'last': -1, 'shield': None, 'moondrift_until': -1, 'ticker': None}

    def refresh(ctx):
        state = ctx.equipment_state()
        state.enhanced = ctx.frame <= track['last']
        if state.enhanced:
            last = track['last']
            ctx.schedule(last + 1, lambda: track['last'] == last and refresh(ctx), priority=0)

    def set_last(ctx, frame):
        track['last'] = frame
        refresh(ctx)

    def on_field(ctx):
        return ctx.active_id == ctx.owner

    def ticker(ctx, source):
        if track['ticker'] != source or not on_field(ctx) or not ctx.equipment_state().active:
            return
        if ctx.moondrift is not None:
            track['moondrift_until'] = ctx.frame + TICK_FRAMES
            set_last(ctx, ctx.frame + TICK_FRAMES)
        elif track['moondrift_until'] > ctx.frame:
            track['moondrift_until'] = ctx.frame + LINGER_FRAMES
            set_last(ctx, ctx.frame + LINGER_FRAMES)
        ctx.schedule(ctx.frame + TICK_FRAMES, lambda: ticker(ctx, source))

    def start_ticker(ctx):
        track['ticker'] = ctx.frame
        ticker(ctx, ctx.frame)

    def on_event(ctx, event):
        if not (isinstance(event, ShieldEvent) and event.shield_type == 'crystallize' and event.duration):
            return
        expiry = ctx.frame + round(event.duration * 60)
        track['shield'] = expiry

        def expire():
            if track['shield'] != expiry:
                return  # 已被新的结晶护盾覆盖
            track['shield'] = None
            if on_field(ctx):
                set_last(ctx, ctx.frame + LINGER_FRAMES)
        ctx.schedule(expiry, expire, priority=0)
        if on_field(ctx):
            set_last(ctx, expiry)
        else:
            refresh(ctx)  # 显式接口的 on_event 只在在场时强化，这里保持按 lastF 的结果

    def before_switch(ctx):
        if track['shield'] is not None:
            set_last(ctx, ctx.frame + LINGER_FRAMES)

    def after_switch(ctx):
        if track['shield'] is None:
            return
        moondrift = max(track['moondrift_until'], ctx.frame)
        start_ticker(ctx)
        set_last(ctx, max(track['shield'], moondrift))

    def prepare_inputs(ctx, execution):
        # gcsim OnSkill：施放开始时（窗口生效之前）启动月笼检查。
        if (execution.actor == ctx.owner and not execution.background and on_field(ctx)
                and getattr(execution.action, 'key', '') in ('skill', 'skill_hold')):
            start_ticker(ctx)

    def expire_state(ctx, key, target):
        if key not in (WINDOW_KEY, ENHANCED_KEY):
            return False
        expire_in_place(ctx.equipment_state(), key)
        return True

    return BattleAdapter(on_event=on_event, before_switch=before_switch, after_switch=after_switch,
                         prepare_inputs=prepare_inputs, expire_state=expire_state)

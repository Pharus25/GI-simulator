"""问答的后台叠层、损失与冷却的按帧推进（gcsim huskofopulentdreams.go）。

- 装备者退场时记下这一帧，3 秒后若仍在后台且之后没有再次退场，获得一层并继续每 3 秒检查；开场就在后台时从第 0 帧
  （gcsim lastSwap=-1）起同样计时。
- 每次获得层数（在场或后台）都刷新 6 秒损失计时；到期失去一层，仍有层数时再计 6 秒。
"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import MAX_STACKS, OFF_FIELD_INTERVAL, ICD_KEY, DECAY_KEY
from .mechanics import decay_event, expire_in_place

OFF_FIELD_FRAMES = OFF_FIELD_INTERVAL * 60


def battle_adapter():
    track = {'swap': None}

    def off_field_gain(ctx, source):
        if ctx.active_id == ctx.owner or track['swap'] != source:
            return
        state = ctx.equipment_state()
        state.stacks = min(MAX_STACKS, state.stacks + 1)
        ctx.log('artifact_effect', effect='huskofopulentdreams.off_field_stack', stacks=state.stacks)
        ctx.state_event(decay_event(ctx.owner))
        ctx.schedule(ctx.frame + OFF_FIELD_FRAMES, lambda: off_field_gain(ctx, source))

    def start(ctx, source):
        track['swap'] = source
        ctx.schedule(ctx.frame + OFF_FIELD_FRAMES, lambda: off_field_gain(ctx, source))

    def initialize(ctx, _supplied):
        if ctx.active_id != ctx.owner:
            start(ctx, -1)

    def before_switch(ctx):
        start(ctx, ctx.frame)

    def expire_state(ctx, key, target):
        if key not in (ICD_KEY, DECAY_KEY):
            return False
        if expire_in_place(ctx.equipment_state(), key):
            ctx.state_event(decay_event(ctx.owner))
        return True

    return BattleAdapter(initialize=initialize, before_switch=before_switch, expire_state=expire_state)

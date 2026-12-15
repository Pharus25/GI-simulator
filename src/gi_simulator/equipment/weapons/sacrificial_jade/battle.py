"""遗祀玉珑：切出 5 秒获得增益与切入 10 秒失去增益的按帧推进（gcsim catalyst/sacrificialjade）。"""
from gi_simulator.battle.hooks import BattleAdapter
from ...explanation import explain
from .definition import OFF_FIELD_FRAMES, ON_FIELD_FRAMES, SOURCE


def battle_adapter():
    track = {'last_swap': None}

    def gain_buff(ctx, source):
        if track['last_swap'] != source or ctx.active_id == ctx.owner:
            return
        ctx.equipment_state().active = True
        ctx.log('weapon_effect', effect='sacrificialjade.gain', active=True)
        explain(SOURCE, 'jade', owner_id=ctx.owner, active=True)

    def lose_buff(ctx, source):
        if track['last_swap'] != source or ctx.active_id != ctx.owner:
            return
        ctx.equipment_state().active = False
        ctx.log('weapon_effect', effect='sacrificialjade.lose', active=False)
        explain(SOURCE, 'expiry', owner_id=ctx.owner, active=False)

    def initialize(ctx, _supplied):
        if ctx.active_id != ctx.owner:
            source = ctx.frame
            track['last_swap'] = source
            ctx.schedule(ctx.frame + OFF_FIELD_FRAMES, lambda src=source: gain_buff(ctx, src))

    def party_switch(ctx, previous_id, new_id):
        if previous_id == ctx.owner:
            source = ctx.frame
            track['last_swap'] = source
            ctx.schedule(ctx.frame + OFF_FIELD_FRAMES, lambda src=source: gain_buff(ctx, src))
        elif new_id == ctx.owner:
            source = ctx.frame
            track['last_swap'] = source
            ctx.schedule(ctx.frame + ON_FIELD_FRAMES, lambda src=source: lose_buff(ctx, src))

    return BattleAdapter(initialize=initialize, party_switch=party_switch)

"""暗巷猎手：后台叠层与前台超时衰减的按帧推进（gcsim bow/alley/alley.go）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import DECAY_STACKS, INTERVAL_FRAMES, MAX_STACKS, ON_FIELD_DELAY_FRAMES


def battle_adapter():
    track = {'last_change': None}

    def inc_stack(ctx, source):
        if ctx.active_id == ctx.owner or track['last_change'] != source:
            return
        state = ctx.equipment_state()
        if state.stacks >= MAX_STACKS:
            return
        state.stacks += 1
        ctx.log('weapon_effect', effect='alleyhunter.gain_stack', stacks=state.stacks)
        if state.stacks < MAX_STACKS:
            ctx.schedule(ctx.frame + INTERVAL_FRAMES, lambda src=source: inc_stack(ctx, src))

    def dec_stack(ctx, source):
        if ctx.active_id != ctx.owner or track['last_change'] != source:
            return
        state = ctx.equipment_state()
        if state.stacks <= 0:
            return
        state.stacks = max(0, state.stacks - DECAY_STACKS)
        ctx.log('weapon_effect', effect='alleyhunter.lose_stack', stacks=state.stacks)
        if state.stacks > 0:
            ctx.schedule(ctx.frame + INTERVAL_FRAMES, lambda src=source: dec_stack(ctx, src))

    def initialize(ctx, _supplied):
        source = ctx.frame
        track['last_change'] = source
        if ctx.active_id != ctx.owner:
            ctx.schedule(ctx.frame + 1, lambda src=source: inc_stack(ctx, src))

    def party_switch(ctx, previous_id, new_id):
        if new_id == ctx.owner:
            source = ctx.frame
            track['last_change'] = source
            ctx.schedule(ctx.frame + ON_FIELD_DELAY_FRAMES, lambda src=source: dec_stack(ctx, src))
        elif previous_id == ctx.owner:
            source = ctx.frame
            track['last_change'] = source
            ctx.schedule(ctx.frame + INTERVAL_FRAMES, lambda src=source: inc_stack(ctx, src))

    return BattleAdapter(initialize=initialize, party_switch=party_switch)

"""未竟的遐思的燃烧检查（gcsim enemyCheck）：开场后每 30 帧一次，单目标时敌人总在 8 米内。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import CHECK_INTERVAL, STEP_INTERVAL, NO_BURNING_FRAMES, MAX_STACKS


def battle_adapter():
    track = {'last': -1, 'icd': -1}

    def check(ctx):
        frame = ctx.frame
        if 'burning' in ctx.absorbable_elements:
            track['last'] = frame
        state = ctx.equipment_state()
        if frame - track['last'] > NO_BURNING_FRAMES and frame > track['icd'] and state.stacks > 0:
            state.stacks -= 1
            track['icd'] = frame + STEP_INTERVAL
            ctx.log('artifact_effect', effect='unfinishedreverie.stacks', stacks=state.stacks)
        elif frame == track['last'] and frame > track['icd'] and state.stacks < MAX_STACKS:
            state.stacks += 1
            track['icd'] = frame + STEP_INTERVAL
            ctx.log('artifact_effect', effect='unfinishedreverie.stacks', stacks=state.stacks)
        ctx.schedule(frame + CHECK_INTERVAL, lambda: check(ctx))

    def initialize(ctx, supplied):
        ctx.schedule(ctx.frame + CHECK_INTERVAL, lambda: check(ctx))

    return BattleAdapter(initialize=initialize)

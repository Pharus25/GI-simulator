"""白昼之刃的按帧周期刷新与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.catalog.affiliations import secret_rite
from gi_simulator.models.actions import ActionEffects
from .definition import RITE_TEAM_DURATION, TEAM_DURATION, TEAM_REFRESH_FRAMES, WINDOW_KEY
from .mechanics import expire_in_place, team_buff_effect


def battle_adapter():
    running = {'version': None}

    def tick(ctx, version):
        if not ctx.current('team_buff', version):
            return
        if not ctx.equipment_state().active:
            running['version'] = None
            return
        ctx.schedule(ctx.frame + TEAM_REFRESH_FRAMES, lambda: tick(ctx, version))
        if ctx.active_id == ctx.owner:
            return
        duration = RITE_TEAM_DURATION if secret_rite(ctx.world.party) else TEAM_DURATION
        effect = team_buff_effect(ctx.world.party, ctx.owner, ctx.member.weapon, ctx.world.active_index,
                                  duration=duration)
        ctx.run_effects(ActionEffects(applied_effects=[effect]), '黑蚀·白昼之刃')

    def state_event(ctx, event):
        if event.key == WINDOW_KEY and event.operation == 'refresh' and running['version'] is None:
            version = running['version'] = ctx.version('team_buff')
            ctx.schedule(ctx.frame, lambda: tick(ctx, version))
        return False

    def expire_state(ctx, key, target):
        if key != WINDOW_KEY:
            return False
        expire_in_place(ctx.equipment_state(), key)
        ctx.version('team_buff')
        running['version'] = None
        return True

    return BattleAdapter(state_event=state_event, expire_state=expire_state)

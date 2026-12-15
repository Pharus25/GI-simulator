"""流月针：在场拾取微粒/晶球开启 5 秒状态，普攻/重击命中入队锁面板 1 帧物理伤害。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from .definition import BUFF_KEY, DAMAGE_DELAY_FRAMES, DURATION_FRAMES, PROC_KEY
from .mechanics import proc_damage


def on_particles(ctx, count, element):
    if ctx.world.active_index != ctx.index:
        return
    state = ctx.equipment_state()
    state.active = True
    version = ctx.version(BUFF_KEY)
    ctx.log('state', key=BUFF_KEY, operation='refresh', duration=DURATION_FRAMES / 60)

    def expire():
        if not ctx.current(BUFF_KEY, version):
            return
        ctx.equipment_state().active = False
        ctx.log('state_expire', key=BUFF_KEY)

    # gcsim Expiry() < f 才失效，即持续满 300 帧到第 frame + 300 帧仍有效，frame + 301 帧失效。
    ctx.schedule(ctx.frame + DURATION_FRAMES + 1, expire, priority=0)


def state_event(ctx, event):
    if event.key == PROC_KEY:
        skill = proc_damage(ctx.member.weapon)
        snapshot = capture_stat_snapshot(ctx.world, ctx.index)
        ctx.schedule(ctx.frame + DAMAGE_DELAY_FRAMES, lambda: ctx.start_action(skill, snapshot=snapshot))
        return True
    return False


def battle_adapter():
    return BattleAdapter(on_particles=on_particles, state_event=state_event)

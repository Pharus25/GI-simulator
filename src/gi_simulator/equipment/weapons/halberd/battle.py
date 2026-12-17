"""钺矛：10 秒冷却、触发帧锁面板与 1 帧延迟物理伤害。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from .definition import COOLDOWN_KEY, DAMAGE_DELAY_FRAMES
from .mechanics import proc_damage
from .models import HalberdInputs


def roll_hit(ctx, execution, skill, hit):
    if skill.damage_type != 'normal':
        return
    ready = ctx.ready(COOLDOWN_KEY)
    hit.equipment_inputs.setdefault(ctx.owner, {})[ctx.extension] = HalberdInputs(ready=ready)


def state_event(ctx, event):
    if event.key == COOLDOWN_KEY and event.operation in ('activate', 'refresh'):
        # gcsim AddStatus 10 秒，StatusIsActive 判断（不模拟卡肉延长）。
        ctx.gate(event.key, event.duration * 60, inclusive=True)
        damage = proc_damage(ctx.member.weapon)
        snapshot = capture_stat_snapshot(ctx.world, ctx.index)
        ctx.schedule(ctx.frame + DAMAGE_DELAY_FRAMES, lambda: ctx.start_action(damage, snapshot=snapshot))
    return False


def expire_state(ctx, key, target):
    return key == COOLDOWN_KEY


def battle_adapter():
    return BattleAdapter(roll_hit=roll_hit, state_event=state_event, expire_state=expire_state)

"""吃虎鱼刀：概率判定、精炼冷却与 1 帧延迟物理伤害（触发当帧锁面板）。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from .definition import (
    COOLDOWN_KEY,
    DAMAGE_DELAY_FRAMES,
    PROBABILITY_PERCENT,
    PROC_EVENT_KEY,
    REROLL_KEY,
)
from .mechanics import expire_in_place, fillet_proc_damage
from .models import FilletBladeInputs


def roll_reaction(ctx, state):
    """为下一次反应伤害预抽 50% 判定（gcsim 在冷却就绪且在场时才抽，这里提前抽、用掉再抽，同样每次判定一次）。"""
    if not ctx.member.weapon.always_proc:
        state.reaction_roll = ctx.random() < PROBABILITY_PERCENT / 100


def initialize(ctx, supplied):
    from gi_simulator.equipment.models import EquipmentState
    roll_reaction(ctx, ctx.world.equipment_states.setdefault(ctx.owner, EquipmentState()).effect(ctx.extension))


def roll_hit(ctx, execution, skill, hit):
    if not hit.hit:
        return
    ready = ctx.equipment_state().icd_ready
    on_field = ctx.world.caster_index == ctx.world.active_index
    if ctx.member.weapon.always_proc:
        proc = ready and on_field
    else:
        proc = ctx.random() < (PROBABILITY_PERCENT / 100) if ready and on_field else False
    hit.equipment_inputs.setdefault(ctx.owner, {})[ctx.extension] = FilletBladeInputs(proc=proc)


def state_event(ctx, event):
    if event.key == REROLL_KEY:
        roll_reaction(ctx, ctx.equipment_state())
        return True

    if event.key == PROC_EVENT_KEY:
        snapshot = capture_stat_snapshot(ctx.world, ctx.index)
        damage = fillet_proc_damage(ctx.member.weapon)
        ctx.schedule(
            ctx.frame + DAMAGE_DELAY_FRAMES,
            lambda dmg=damage, snap=snapshot: ctx.start_action(dmg, snapshot=snap),
        )
        return True

    if event.key == COOLDOWN_KEY and event.operation in ('activate', 'refresh'):
        if event.operation == 'clear':
            ctx.version(COOLDOWN_KEY)
            return True
        version = ctx.version(COOLDOWN_KEY)
        cooldown_frames = math.ceil(event.duration * 60)

        def on_icd_end(ver=version):
            if not ctx.current(COOLDOWN_KEY, ver):
                return
            expire_in_place(ctx.equipment_state(), COOLDOWN_KEY)
            ctx.log('state_expire', key=COOLDOWN_KEY)

        # gcsim Expiry() < f：到期帧仍在冷却，下一帧就绪（不模拟卡肉延长）。
        ctx.schedule(ctx.frame + cooldown_frames + 1, on_icd_end, priority=0)
        return True

    return False


def battle_adapter():
    return BattleAdapter(initialize=initialize, roll_hit=roll_hit, state_event=state_event)

"""图莱杜拉的回忆：普攻速度、战技后每秒叠层、退场与到期。"""
import math
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.watchers import normal_attack_ongoing
from ...explanation import explain
from ..builds import resolve_weapon_properties
from .definition import ICD_KEY, MAX_STACKS, SOURCE, TICK_INTERVAL_SECONDS, WINDOW_KEY
from .mechanics import expire_in_place

TICK_FRAMES = TICK_INTERVAL_SECONDS * 60


def attack_speed(ctx):
    """gcsim 只在普通攻击状态中生效：在装备者上一段普攻动画内开始的下一段普攻（首段不加速）。"""
    if not normal_attack_ongoing(ctx) or ctx.foreground.actor != ctx.owner:
        return 0.0
    _, _, _, (atk_speed, _, _, _) = resolve_weapon_properties(ctx.member.weapon)
    return atk_speed / 100.0


def sample_cast(ctx, execution):
    key = getattr(execution.action, 'key', '')
    if execution.actor != ctx.owner or execution.background or key not in ('skill', 'skill_hold'):
        return
    if ctx.active_id != ctx.owner:
        return
    src = ctx.version('timer')

    def tick():
        if not ctx.current('timer', src):
            return
        state = ctx.equipment_state()
        if not state.active or state.stacks >= MAX_STACKS:
            return
        state.stacks += 1
        explain(SOURCE, 'timer', owner_id=ctx.owner, stacks=state.stacks)
        if state.stacks < MAX_STACKS:
            ctx.schedule(ctx.frame + TICK_FRAMES, tick)

    ctx.schedule(ctx.frame + TICK_FRAMES, tick)


def before_switch(ctx):
    ctx.version('timer')


def state_event(ctx, event):
    if event.key == ICD_KEY and event.operation == 'refresh' and event.duration is not None:
        # gcsim internal/weapons/catalyst/tulaytullahsremembrance/tulaytullahsremembrance.go:95,98
        # （AddStatus 0.3 秒 + StatusIsActive）：到期当帧仍处于冷却，与显式模式共用 StateEvent，故在到期帧 +1 帧（priority=0）清除。
        version = ctx.version(ICD_KEY)

        def expire():
            if ctx.current(ICD_KEY, version):
                expire_in_place(ctx.equipment_state(), ICD_KEY)

        ctx.schedule(ctx.frame + math.ceil(event.duration * 60) + 1, expire, priority=0)
        return True
    return False


def expire_state(ctx, window_key, target):
    if window_key not in (WINDOW_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), window_key)
    return True


def battle_adapter():
    return BattleAdapter(
        attack_speed=attack_speed,
        sample_cast=sample_cast,
        before_switch=before_switch,
        state_event=state_event,
        expire_state=expire_state,
    )

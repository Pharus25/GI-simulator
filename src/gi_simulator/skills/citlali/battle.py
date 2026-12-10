"""茜特菈莉的时间相关特例：白燧的夜魂值消耗与霜陨风暴、追击延迟、状态到期；伤害规则留在 mechanics。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from .definition import (DEFINITION, OPAL_DRAIN_INTERVAL_FRAMES, FROSTFALL_INTERVAL_FRAMES,
                         C4_SKULL_DELAY_FRAMES, BURST_SKULL_DELAY_FRAMES, SHIELD_FRAME)
from .mechanics import cons_of, drain_points, expire_in_place, owner, raise_shield, EXPIRY_KEYS


def start_opal_fire(ctx):
    """白燧开始：每 6 帧消耗夜魂值，每 59 帧卷起一次霜陨风暴；重新进入时旧计时失效。"""
    version = ctx.version('opal_fire')
    rate = DEFINITION.named_parameter('opal_drain_per_second', ctx.state.skill_level)
    amount = rate * OPAL_DRAIN_INTERVAL_FRAMES / 60

    def alive():
        return ctx.current('opal_fire', version) and ctx.state.opal_fire

    def drain():
        if not alive():
            return
        before = ctx.state.nightsoul
        drain_points(ctx.state, amount, cons_of(ctx.member))
        used = before - ctx.state.nightsoul
        if used > 0:
            from gi_simulator.models.events import NightsoulConsumeEvent
            ctx.run_effects(ActionEffects(emitted_events=[NightsoulConsumeEvent(source_id=ctx.owner, amount=used)]),
                            '夜魂值消耗')
        if ctx.state.opal_fire:
            ctx.schedule(ctx.frame + OPAL_DRAIN_INTERVAL_FRAMES, drain)

    def storm():
        if not alive():
            return
        ctx.start_action('frostfall_tick')
        ctx.schedule(ctx.frame + FROSTFALL_INTERVAL_FRAMES, storm)

    ctx.schedule(ctx.frame + OPAL_DRAIN_INTERVAL_FRAMES, drain)
    ctx.schedule(ctx.frame + FROSTFALL_INTERVAL_FRAMES, storm)


def state_event(ctx, event):
    if event.key == 'citlali.opal_fire' and event.operation == 'activate':
        start_opal_fire(ctx)
        return True
    return False


def expire_state(ctx, key, target):
    name = key.removeprefix('citlali.')
    if not key.startswith('citlali.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    if name == 'blessing':
        ctx.version('opal_fire')
    return True


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    if key == 'c4_skull':
        return C4_SKULL_DELAY_FRAMES
    if key == 'burst_skull':
        low, high = BURST_SKULL_DELAY_FRAMES
        return low + math.floor(ctx.random() * (high - low + 1))
    return None


def initialize(ctx, supplied):
    if ctx.state is not None:
        ctx.state.defer_shield = True


def sample_cast(ctx, execution):
    """gcsim 在战技第 37 帧才展开白曜护盾，晚于黑曜星魔的命中（第 20 帧）；按此时的元素精通计算吸收量。"""
    if execution.actor != ctx.owner or execution.background or getattr(execution.action, 'key', '') != 'skill':
        return

    def shield():
        effects = ActionEffects()
        index, _ = owner(ctx.world)
        raise_shield(ctx.world, effects, index, ctx.state, ctx.state.skill_level)
        ctx.run_effects(effects, '白曜护盾')
    ctx.schedule(execution.start + SHIELD_FRAME, shield)



def on_event(ctx, event):
    """护盾被击破：提前结束护盾状态（原定的到期随之作废）。"""
    from gi_simulator.models.events import ShieldEndEvent
    if (isinstance(event, ShieldEndEvent) and event.reason == 'broken' and event.source_id == ctx.owner
            and ctx.state is not None and ctx.state.shield_active):
        expire_in_place(ctx.world, 'shield')
        ctx.invalidate_state('citlali.shield')


def battle_adapter():
    return BattleAdapter(on_event=on_event, normal_count=3, initialize=initialize, sample_cast=sample_cast, state_event=state_event,
                         expire_state=expire_state, followup_delay=followup_delay)

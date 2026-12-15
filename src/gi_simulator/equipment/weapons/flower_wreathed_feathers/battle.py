"""缀花之翎：30 帧叠层间隔、瞄准动画自然结束与 600 帧离开瞄准清空。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.catalog.characters import TARTAGLIA
from gi_simulator.models import SkillAction
from .definition import (
    AIM_END_KEY,
    ICD_FRAMES,
    ICD_KEY,
    LEAVE_FRAMES,
    LEAVE_KEY,
)
from .mechanics import expire_in_place


def _is_aim_execution(ctx, execution):
    if execution.actor != ctx.owner or execution.background:
        return False
    if ctx.owner == TARTAGLIA.character_id and ctx.state is not None and getattr(ctx.state, 'melee', False):
        return False
    if isinstance(execution.action, SkillAction):
        key = execution.action.key.split('[', 1)[0]
        return 'charged' in key or key == 'aimed_shot'
    return False


def _schedule_clear_task(ctx, state):
    if state.leave_src is not None:
        return
    new_seq = state.leave_seq + 1
    state.leave_src = new_seq
    state.leave_seq = new_seq
    version = ctx.version(LEAVE_KEY)

    def clear_buff(seq=new_seq, ver=version):
        if not ctx.current(LEAVE_KEY, ver):
            return
        cur = ctx.equipment_state()
        if cur.leave_src != seq:
            return
        if ctx.active_id == ctx.owner and cur.aiming:
            return
        expire_in_place(cur, LEAVE_KEY)
        ctx.log('state_expire', key=LEAVE_KEY)

    ctx.schedule(ctx.frame + LEAVE_FRAMES, clear_buff, priority=0)


def prepare_inputs(ctx, execution):
    if execution.actor != ctx.owner or execution.background:
        return
    if not _is_aim_execution(ctx, execution):
        ctx.version(AIM_END_KEY)
        return
    ver = ctx.version(AIM_END_KEY)
    anim_end = execution.start + execution.timing.duration_frames

    def on_aim_end(expected_ver=ver):
        if not ctx.current(AIM_END_KEY, expected_ver):
            return
        state = ctx.equipment_state()
        if ctx.active_id == ctx.owner and state.aiming:
            state.aiming = False
            _schedule_clear_task(ctx, state)

    ctx.schedule(anim_end, on_aim_end, priority=0)


def before_switch(ctx):
    ctx.version(AIM_END_KEY)
    state = ctx.equipment_state()
    if state.aiming:
        state.aiming = False
        _schedule_clear_task(ctx, state)
    elif state.stacks > 0 and state.leave_src is None:
        _schedule_clear_task(ctx, state)


def state_event(ctx, event):
    if event.key == ICD_KEY:
        if event.operation == 'clear':
            ctx.version(ICD_KEY)
            return True
        version = ctx.version(ICD_KEY)

        def on_icd_end(ver=version):
            if not ctx.current(ICD_KEY, ver):
                return
            expire_in_place(ctx.equipment_state(), ICD_KEY)
            ctx.log('state_expire', key=ICD_KEY)

        # gcsim StatusIsActive：第 30 帧仍在间隔中，第 31 帧就绪。
        ctx.schedule(ctx.frame + ICD_FRAMES + 1, on_icd_end, priority=0)
        return True

    if event.key == LEAVE_KEY:
        if event.operation == 'clear':
            ctx.version(LEAVE_KEY)
            return True
        state = ctx.equipment_state()
        seq = state.leave_src
        version = ctx.version(LEAVE_KEY)

        def on_leave_end(expected_seq=seq, ver=version):
            if not ctx.current(LEAVE_KEY, ver):
                return
            cur = ctx.equipment_state()
            if cur.leave_src != expected_seq:
                return
            if ctx.active_id == ctx.owner and cur.aiming:
                return
            expire_in_place(cur, LEAVE_KEY)
            ctx.log('state_expire', key=LEAVE_KEY)

        ctx.schedule(ctx.frame + LEAVE_FRAMES, on_leave_end, priority=0)
        return True

    return False


def battle_adapter():
    return BattleAdapter(
        prepare_inputs=prepare_inputs,
        before_switch=before_switch,
        state_event=state_event,
    )

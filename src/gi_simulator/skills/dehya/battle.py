"""迪希雅的时间相关特例：净焰剑狱拾起与重放、2.5 秒协同攻击与产球、
炎啸狮子咬（105 帧前摇、自动挥拳、炎咆连打加速、焚落踢与退场重放领域）、六命延长与冲刺跳跃取消。
"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.models.constellations import constellation_level
from .definition import (
    BURST_DASH_FRAMES,
    BURST_DURATION_FRAMES,
    BURST_KICK_HITMARK,
    BURST_PUNCH_HITMARKS,
    BURST_PUNCH_SLOW_FRAMES,
    BURST_WINDUP_FRAMES,
    C2_EXTEND_FRAMES,
    C6_EXTEND_FRAMES,
    CHARACTER_ID,
    DEFINITION,
    FIELD_DELAY_FRAMES,
    FIELD_PARTICLE_COUNT,
    JUMP_KICK_WINDOW_FRAMES,
    SANCTUM_PICKUP_EXT_FRAMES,
    SKILL_DURATION_FRAMES,
    SKILL_HITMARK,
    SKILL_RECAST_HITMARK,
)
from .mechanics import EXPIRY_KEYS, expire_in_place, trigger_a1_reduction
from .models import DehyaState

TALENT_CATEGORIES = {
    'skill_recast': 'skill',
    'skill_field': 'skill',
    'flame_manes_fist': 'burst',
    'incineration_drive': 'burst',
}
UNCOUNTED_KEYS = frozenset(('flame_manes_fist', 'incineration_drive'))
COOLDOWN_KEYS = {
    'skill_recast': 'skill_recast',
    'flame_manes_fist': 'flame_manes_fist',
    'incineration_drive': 'incineration_drive',
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _talent_level(ctx, slot: str) -> int:
    attr = {'combat1': 'normal', 'combat2': 'skill', 'combat3': 'burst'}[slot]
    base = getattr(ctx.member.talents, attr) if ctx.member.talents is not None else 10
    return DEFINITION.talent_level(slot, base, _cons(ctx), 'base')


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, 'key', '') or (act.source.key if getattr(act, 'source', None) else '')


def resolve_action(state, key: str) -> str:
    if state is None:
        return key
    if state.kick_active and (key in ('normal', 'skill') or key.startswith('normal_attack_')):
        return 'incineration_drive'
    if state.burst_active:
        if key == 'jump' and state.jump_kick_window:
            return 'incineration_drive'
        if key in ('normal', 'skill') or key.startswith('normal_attack_'):
            return 'flame_manes_fist'
    if state.field_active and not state.has_recast_skill and key == 'skill':
        return 'skill_recast'
    return key


def battle_adapter():
    skill_snap = None
    sanctum_saved_dur = 0
    sanctum_icd = 0
    field_expiry_frame = 0
    field_icd_expiry_frame = 0
    burst_hit_src = 0
    burst_expiry_frame = 0

    def initialize(ctx, supplied):
        if ctx.state is None:
            ctx.world.character_states[CHARACTER_ID] = DehyaState(battle_managed=True)
        else:
            ctx.state.battle_managed = True

    def close_jump_kick_window(ctx, win_ver: int):
        if ctx.current('jump_kick_window', win_ver) and ctx.state is not None:
            ctx.state.jump_kick_window = False

    def schedule_burst_expiry(ctx):
        ver = ctx.version('burst_expiry')

        def on_expire():
            if ctx.current('burst_expiry', ver) and ctx.state is not None:
                ctx.state.burst_active = False

        ctx.schedule(burst_expiry_frame, on_expire, priority=0)

    def prepare_inputs(ctx, execution):
        nonlocal burst_hit_src
        if execution.actor != ctx.owner or ctx.state is None:
            return
        key = _action_key(execution)
        if key == 'dash' and ctx.state.burst_active:
            ctx.state.jump_kick_window = True
            win_ver = ctx.version('jump_kick_window')
            ctx.schedule(
                ctx.frame + JUMP_KICK_WINDOW_FRAMES,
                lambda v=win_ver: close_jump_kick_window(ctx, v),
                priority=0,
            )
        elif key == 'jump' and ctx.state.burst_active:
            # 窗口内的 jump 已被 resolve_action 解析为 incineration_drive，此处为窗口外跳跃取消爆发。
            burst_hit_src += 1
            ctx.state.burst_active = False
            ctx.state.jump_kick_window = False
            ctx.version('burst_expiry')
            ctx.version('jump_kick_window')
            schedule_restore_field(ctx, 0)

    def set_field_icd(ctx, frames: int):
        nonlocal field_icd_expiry_frame
        if ctx.state is None:
            return
        if frames <= 0:
            ctx.state.field_icd_ready = True
            field_icd_expiry_frame = ctx.frame
            return
        ctx.state.field_icd_ready = False
        field_icd_expiry_frame = ctx.frame + frames
        icd_ver = ctx.version('field_icd')

        def clear_icd():
            if ctx.current('field_icd', icd_ver) and ctx.state is not None:
                ctx.state.field_icd_ready = True

        ctx.schedule(ctx.frame + frames, clear_icd, priority=0)

    def pick_up_field(ctx):
        nonlocal sanctum_saved_dur, sanctum_icd
        if ctx.state is None:
            return
        trigger_a1_reduction(ctx.world)
        sanctum_icd = max(0, field_icd_expiry_frame - ctx.frame)
        rem = max(0, field_expiry_frame - ctx.frame)
        sanctum_saved_dur = rem + SANCTUM_PICKUP_EXT_FRAMES if rem > 0 else 0
        ctx.version('field')
        ctx.schedule(ctx.frame + 1, lambda: _deactivate_field(ctx), priority=0)

    def _deactivate_field(ctx):
        if ctx.state is not None:
            ctx.state.field_active = False

    def add_field(ctx, dur_frames: int, icd_frames: int = 0):
        nonlocal skill_snap, field_expiry_frame
        if ctx.state is None or dur_frames <= 0:
            return
        ctx.state.field_active = True
        ctx.state.skill_level = _talent_level(ctx, 'combat2')
        field_expiry_frame = ctx.frame + dur_frames
        field_ver = ctx.version('field')
        if icd_frames > 0:
            set_field_icd(ctx, icd_frames)
        skill_snap = capture_stat_snapshot(ctx.world, ctx.index)

        def expire_field():
            if not ctx.current('field', field_ver) or ctx.state is None:
                return
            ctx.state.field_active = False
            ctx.state.has_recast_skill = False
            ctx.log('state_expire', key='dehya.field', target_id=None)

        ctx.schedule(ctx.frame + dur_frames, expire_field, priority=0)

    def schedule_auto_kick(ctx, src: int):
        nonlocal burst_hit_src
        if ctx.state is None:
            return
        ctx.state.burst_active = False
        ctx.state.kick_active = True

        def do_auto_kick():
            if burst_hit_src != src or ctx.state is None:
                return
            if ctx.world.active_index != ctx.index:
                return
            ctx.state.kick_active = False
            kick_skill = DEFINITION.damage('incineration_drive', _talent_level(ctx, 'combat3'), 'final')
            ctx.start_action(kick_skill)
            schedule_restore_field(ctx, 1)

        ctx.schedule(ctx.frame + BURST_KICK_HITMARK, do_auto_kick, priority=1)

    def schedule_restore_field(ctx, delay: int):
        nonlocal sanctum_saved_dur, sanctum_icd
        if sanctum_saved_dur <= 0:
            return
        dur = sanctum_saved_dur
        icd = sanctum_icd
        sanctum_saved_dur = 0
        sanctum_icd = 0
        ctx.schedule(ctx.frame + delay, lambda: add_field(ctx, dur, icd), priority=2)

    def do_burst_punch(ctx, src: int, immediate: bool = False):
        if burst_hit_src != src or ctx.state is None:
            return
        if ctx.world.active_index != ctx.index:
            return
        punch_skill = DEFINITION.damage('flame_manes_fist', _talent_level(ctx, 'combat3'), 'final')
        ctx.start_action(punch_skill)
        ctx.schedule(ctx.frame, lambda: after_punch(ctx, src, advance=True), priority=5)

    def after_punch(ctx, src: int, advance: bool):
        nonlocal burst_hit_src
        if burst_hit_src != src or ctx.state is None:
            return
        if advance:
            ctx.state.burst_counter += 1
        if ctx.frame >= burst_expiry_frame:
            burst_hit_src += 1
            schedule_auto_kick(ctx, burst_hit_src)
            return
        ctx.schedule(ctx.frame + BURST_PUNCH_SLOW_FRAMES, lambda: do_burst_punch(ctx, src), priority=1)

    def adjust_timing(ctx, key, previous, timing, origins):
        if key == 'flame_manes_fist' and ctx.state is not None and origins.get('hit_frames') == 'builtin':
            idx = min(ctx.state.burst_counter, len(BURST_PUNCH_HITMARKS) - 1)
            hm = float(BURST_PUNCH_HITMARKS[idx])
            timing.duration_frames = hm
            timing.hit_frames = [hm]
            timing.transition_frames = {
                t: hm for t in ('normal', 'charged', 'skill', 'burst', 'dash', 'jump', 'swap')
            }
        elif key == 'dash' and ctx.state is not None and ctx.state.burst_active:
            if origins.get('transition_frames.jump') == 'builtin':
                timing.transition_frames['jump'] = float(BURST_DASH_FRAMES)

    def sample_cast(ctx, execution):
        nonlocal skill_snap, sanctum_saved_dur, burst_hit_src, burst_expiry_frame
        if execution.actor != ctx.owner:
            return
        key = _action_key(execution)
        state = ctx.state
        if state is None:
            return

        if key == 'skill':
            need_pickup = state.field_active and state.has_recast_skill
            state.has_recast_skill = False
            state.has_c2_damage_buff = False
            skill_snap = ctx.freeze_stats(execution)
            set_field_icd(ctx, SKILL_HITMARK + 1)
            if need_pickup:
                ctx.schedule(ctx.frame + SKILL_HITMARK - 1, lambda: pick_up_field(ctx), priority=0)
            ctx.schedule(ctx.frame + SKILL_HITMARK + 1, lambda: add_field(ctx, SKILL_DURATION_FRAMES), priority=2)

        elif key == 'skill_recast':
            state.has_recast_skill = True
            if skill_snap is not None:
                execution.snapshot = skill_snap
            pick_up_field(ctx)
            set_field_icd(ctx, SKILL_RECAST_HITMARK + sanctum_icd)

            def on_recast_place():
                nonlocal sanctum_saved_dur
                if _cons(ctx) >= 2:
                    sanctum_saved_dur += C2_EXTEND_FRAMES
                dur = sanctum_saved_dur
                sanctum_saved_dur = 0
                add_field(ctx, dur)

            ctx.schedule(ctx.frame + SKILL_RECAST_HITMARK + 1, on_recast_place, priority=2)

        elif key == 'skill_field':
            if skill_snap is not None and execution.snapshot is None:
                execution.snapshot = skill_snap

        elif key == 'burst':
            sanctum_saved_dur = 0
            if state.field_active:
                pick_up_field(ctx)

            def on_burst_start():
                nonlocal burst_hit_src, burst_expiry_frame
                if ctx.world.active_index != ctx.index or ctx.state is None:
                    return
                burst_hit_src += 1
                src = burst_hit_src
                ctx.state.burst_counter = 0
                ctx.state.burst_active = True
                ctx.state.kick_active = False
                ctx.state.jump_kick_window = False
                burst_expiry_frame = ctx.frame + BURST_DURATION_FRAMES
                schedule_burst_expiry(ctx)
                do_burst_punch(ctx, src, immediate=True)

            ctx.schedule(ctx.frame + BURST_WINDUP_FRAMES, on_burst_start, priority=2)

        elif key == 'flame_manes_fist' and not execution.background:
            burst_hit_src += 1
            src = burst_hit_src
            hit_frame = int(execution.timing.hit_frames[0]) if execution.timing.hit_frames else 27
            ctx.schedule(ctx.frame + hit_frame, lambda: after_punch(ctx, src, advance=True), priority=5)

        elif key == 'incineration_drive' and not execution.background:
            burst_hit_src += 1
            state.kick_active = False
            if state.jump_kick_window:
                state.jump_kick_window = False
                ctx.version('jump_kick_window')
            hit_frame = int(execution.timing.hit_frames[0]) if execution.timing.hit_frames else BURST_KICK_HITMARK
            ctx.schedule(ctx.frame + hit_frame + 1, lambda: schedule_restore_field(ctx, 0), priority=2)

    def state_event(ctx, event):
        nonlocal burst_expiry_frame
        if event.source_id != CHARACTER_ID:
            return False
        if event.key == 'dehya.field_icd' and event.operation == 'refresh':
            set_field_icd(ctx, round((event.duration or 0.0) * 60))
            return True
        if event.key in ('dehya.field', 'dehya.field_icd') and event.operation in ('refresh', 'clear'):
            return True
        if event.key == 'dehya.burst' and event.operation == 'extend':
            burst_expiry_frame += C6_EXTEND_FRAMES
            schedule_burst_expiry(ctx)
            return True
        return False

    def followup_delay(ctx, followup, ordinal):
        key = followup.skill.source.key if followup.skill.source else ''
        if key == 'skill_field':
            return FIELD_DELAY_FRAMES
        return None

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is not None and source.character_id == CHARACTER_ID and source.key == 'skill_field':
            ctx.particles(FIELD_PARTICLE_COUNT, 'pyro')

    def before_switch(ctx):
        nonlocal burst_hit_src
        if ctx.state is None:
            return
        if not ctx.state.burst_active and not ctx.state.kick_active:
            return
        ctx.state.burst_active = False
        ctx.state.kick_active = False
        burst_hit_src += 1
        schedule_restore_field(ctx, BURST_KICK_HITMARK)

    def expire_state(ctx, key, target):
        name = key.removeprefix('dehya.')
        if not key.startswith('dehya.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=4,
        talent_categories=TALENT_CATEGORIES,
        uncounted_keys=UNCOUNTED_KEYS,
        cooldown_keys=COOLDOWN_KEYS,
        resolve_action=resolve_action,
        initialize=initialize,
        adjust_timing=adjust_timing,
        prepare_inputs=prepare_inputs,
        sample_cast=sample_cast,
        state_event=state_event,
        followup_delay=followup_delay,
        resolved=resolved,
        before_switch=before_switch,
        expire_state=expire_state,
    )

"""夏洛蒂的时间相关特例：重击前摇缩短、灵息之刺、长按战技、印记跳伤、爆发相机与命座时序。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from .definition import (
    ARKHE_DELAY_FRAMES,
    BURST_TICK_FRAMES,
    C1_DURATION,
    C1_INTERVAL,
    C1_NAME,
    C4_WINDOW_SECONDS,
    C6_COOLDOWN_SECONDS,
    C6_DELAY_FRAMES,
    CHARGE_WINDUP,
    DEFINITION,
    SKILL_HOLD_PARTICLES,
    SKILL_PARAMS,
    SKILL_PRESS_PARTICLES,
)
from .mechanics import (
    ID,
    c1_healing,
    clamp_hold,
    cons_of,
    record_rule,
)

SKILL_HOLD_BASE_DURATION = 137.0
SKILL_HOLD_BASE_HITMARK = 111.0
SKILL_HOLD_BASE_COOLDOWN = 1080.0
SKILL_HOLD_BASE_CD_START = 109.0
SKILL_HOLD_BASE_TRANSITIONS = {
    'normal': 132.0,
    'charged': 132.0,
    'skill': 130.0,
    'burst': 130.0,
    'dash': 137.0,
    'jump': 137.0,
    'walk': 136.0,
    'swap': 134.0,
}

TALENT_CATEGORIES = {
    'spiritbreath_thorn': 'normal',
    'snappy_mark': 'skill',
    'focused_mark': 'skill',
    'kamera_tick': 'burst',
    'c6_coordinated': 'burst',
}


def _apply_hold_timing(timing, origins, hold: int) -> None:
    """长按：时长、命中、冷却开始与衔接帧整体推迟 N 帧。"""
    if origins.get('duration_frames') == 'builtin':
        timing.duration_frames = SKILL_HOLD_BASE_DURATION + hold
    if origins.get('hit_frames') == 'builtin':
        timing.hit_frames = [SKILL_HOLD_BASE_HITMARK + hold]
    timing.cooldown_frames = SKILL_HOLD_BASE_COOLDOWN
    timing.cooldown_start_frame = SKILL_HOLD_BASE_CD_START + hold
    for transition, base_val in SKILL_HOLD_BASE_TRANSITIONS.items():
        if origins.get(f'transition_frames.{transition}') in (None, 'builtin'):
            timing.transition_frames[transition] = base_val + hold


def _shift_charged_windup(timing, origins, windup: int) -> None:
    if origins.get('duration_frames') == 'builtin':
        timing.duration_frames -= windup
    if origins.get('hit_frames') == 'builtin':
        timing.hit_frames = [f - windup for f in timing.hit_frames]
    for transition, value in list(timing.transition_frames.items()):
        if origins.get(f'transition_frames.{transition}') == 'builtin':
            timing.transition_frames[transition] = value - windup


def battle_adapter():
    timers = {
        'last_skill_hold': False,
        'mark_token': 0,
        'mark_expires': -1,
        'c4_window_active': False,
        'c1_token': {},
    }

    def adjust_timing(ctx, key, previous, timing, origins):
        if key == 'charged_attack':
            if previous == 'normal':
                windup = CHARGE_WINDUP['normal']
            elif previous == 'burst':
                windup = CHARGE_WINDUP['burst']
            elif previous == 'skill' and not timers['last_skill_hold']:
                windup = CHARGE_WINDUP['skill']
            else:
                windup = 0
            if windup:
                _shift_charged_windup(timing, origins, windup)
        elif key == 'skill':
            hold = clamp_hold(ctx.action_params)
            if hold > 0:
                _apply_hold_timing(timing, origins, hold)
        elif key == 'skill_hold':
            hold = clamp_hold(ctx.action_params, default=1)
            _apply_hold_timing(timing, origins, hold)

    def sample_cast(ctx, execution):
        if execution.actor != ctx.owner:
            return
        key = getattr(execution.action, 'key', '')
        if key == 'skill':
            timers['last_skill_hold'] = clamp_hold(getattr(execution.action, 'params', {})) > 0
        elif key == 'skill_hold':
            timers['last_skill_hold'] = True
        elif key == 'burst':
            snap = execution.frozen() or ctx.freeze_stats(execution)
            for tick_frame in BURST_TICK_FRAMES:
                ctx.schedule(
                    execution.start + tick_frame,
                    lambda s=snap: ctx.start_action('kamera_tick', snapshot=s),
                )

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key in ('skill_press', 'skill_hold'):
            is_hold = source.key == 'skill_hold'
            ctx.particles(SKILL_HOLD_PARTICLES if is_hold else SKILL_PRESS_PARTICLES, 'cryo')
            if ctx.state is None:
                return
            timers['mark_token'] += 1
            token = timers['mark_token']
            mark_type = 'focused' if is_hold else 'snappy'
            duration_s = DEFINITION.named_parameter('focused_duration' if is_hold else 'snappy_duration', 1)
            duration_f = round(duration_s * 60)
            interval_s = DEFINITION.named_parameter('focused_interval' if is_hold else 'snappy_interval', 1)
            interval_f = round(interval_s * 60)
            tick_count = 8 if is_hold else 4
            tick_key = 'focused_mark' if is_hold else 'snappy_mark'

            ctx.state.mark = mark_type
            timers['mark_expires'] = ctx.frame + duration_f + 1

            for step in range(1, tick_count + 1):
                def run_tick(t=token, mt=mark_type, tk=tick_key):
                    if t == timers['mark_token'] and ctx.state is not None and ctx.state.mark == mt:
                        ctx.start_action(tk)
                ctx.schedule(ctx.frame + interval_f * step, run_tick)

            def expire_mark(t=token):
                if t == timers['mark_token'] and ctx.state is not None:
                    ctx.state.mark = None
            ctx.schedule(ctx.frame + duration_f + 1, expire_mark)
            return

        if source.key == 'charged_attack':
            def trigger_arkhe():
                # gcsim AddStatus 6 秒，StatusIsActive 判断。
                if ctx.ready('arkhe'):
                    interval_f = round(DEFINITION.named_parameter('spiritbreath_interval', 1) * 60)
                    ctx.gate('arkhe', interval_f, inclusive=True)
                    ctx.start_action('spiritbreath_thorn')
            ctx.schedule(ctx.frame + ARKHE_DELAY_FRAMES, trigger_arkhe)

    def observe_hit(ctx, execution, skill):
        if cons_of(ctx.member) < 6 or ctx.state is None or ctx.state.mark != 'focused':
            return
        if execution.actor != ctx.active_id or skill.damage_type not in ('normal', 'charged'):
            return
        if not ctx.ready('c6'):
            return
        # gcsim AddStatus 6 秒，StatusIsActive 判断。
        ctx.gate('c6', round(C6_COOLDOWN_SECONDS * 60), inclusive=True)
        ctx.schedule(ctx.frame + C6_DELAY_FRAMES, lambda: ctx.start_action('c6_coordinated'))

    def finish(ctx, execution):
        if execution.actor != ctx.owner:
            return
        key = getattr(execution.action, 'key', '')
        if key in ('burst', 'kamera_tick') and ctx.state is not None and ctx.state.c4_energy_count > 0:
            if not timers['c4_window_active']:
                timers['c4_window_active'] = True
                def reset_c4():
                    timers['c4_window_active'] = False
                    if ctx.state is not None:
                        ctx.state.c4_energy_count = 0
                ctx.schedule(ctx.frame + round(C4_WINDOW_SECONDS * 60), reset_c4)

        if key in ('burst', 'kamera_tick', 'c6_coordinated') and cons_of(ctx.member) >= 1:
            if key == 'burst':
                targets = list(enumerate(ctx.world.party))
            else:
                targets = [(i, m) for i, m in enumerate(ctx.world.party) if m.character.id == ctx.active_id]
            duration_f = round(C1_DURATION * 60)
            interval_f = round(C1_INTERVAL * 60)
            for idx, member in targets:
                target_id = member.character.id
                c1_gate = f'c1_{target_id}'
                if not ctx.ready(c1_gate):
                    continue
                # gcsim internal/characters/charlotte/cons.go:24-55（AddStatus 6 秒 + StatusIsActive）：
                # 到期当帧仍有效，既阻挡重施也允许第 6 秒第 4 跳治疗结算。
                ctx.gate(c1_gate, duration_f, inclusive=True)
                token = timers['c1_token'].get(target_id, 0) + 1
                timers['c1_token'][target_id] = token
                if ctx.state is not None and target_id not in ctx.state.verification_targets:
                    ctx.state.verification_targets.append(target_id)
                record_rule('c1', True, f'{C1_NAME}：施加「核实」印记', target_id=target_id)

                def run_c1_tick(t_idx=idx, tid=target_id, tok=token, gate=c1_gate):
                    if timers['c1_token'].get(tid) != tok or ctx.ready(gate):
                        return
                    # 匹配目标当前在队伍中的索引（索引不变，直接传递）。
                    ctx.run_effects(ActionEffects(healings=[c1_healing(t_idx)]), C1_NAME)

                # gcsim 在施加当帧立即治疗一次，之后每 2 秒一次，第 6 秒仍有效，共 4 次。
                run_c1_tick()
                for step in (1, 2, 3):
                    ctx.schedule(ctx.frame + interval_f * step, run_c1_tick)

                def expire_c1(tid=target_id, tok=token):
                    if timers['c1_token'].get(tid) == tok and ctx.state is not None:
                        ctx.state.verification_targets = [x for x in ctx.state.verification_targets if x != tid]
                ctx.schedule(ctx.frame + duration_f + 1, expire_c1)

    def expire_state(ctx, key, target):
        if key == 'charlotte.mark':
            # gcsim internal/characters/charlotte/skill.go:175,197,206,230（StatusIsActive 检查印记状态）：
            # 本地持续 6/12 秒，到期当帧仍需结算第 4/8 跳，由内部定时器在 duration_f + 1 帧清除。
            if timers['mark_expires'] > ctx.frame:
                return True
            if ctx.state is not None:
                ctx.state.mark = None
            return True
        if key == 'charlotte.c2':
            return True
        return False

    return BattleAdapter(
        normal_count=3,
        action_params={'skill': SKILL_PARAMS, 'skill_hold': SKILL_PARAMS},
        talent_categories=TALENT_CATEGORIES,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        observe_hit=observe_hit,
        finish=finish,
        expire_state=expire_state,
    )

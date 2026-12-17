"""荒泷一斗的时间相关特例：
- 普攻连击在战技与冲刺后保留段数（按 gcsim：仅前一次为普攻或战技时保留），无怪力层数时调整 N1/N3 重击衔接帧；
- 重击左一文字斩与荒泷逆袈裟（左/右/终结）按上一动作减去前摇（windup），并按突破一连续斩击攻速缩短衔接帧；
- 战技按 skill[travel,ushihit] 调整命中帧与阿丑受击产层，命中产 3～4 颗岩微粒（0.2 秒 ICD），阿丑 6 秒后离开加 1 层；
- 爆发持续 795 帧（退场解除并触发四命全队 10 秒攻防加成），支持 burst[prestack=1]；
- 一命于第 75、135、165、195 帧依次叠层，二命于第 9 帧按岩角色数回能与减冷却，六命每刀重击前 50% 抽样不消耗层数。
"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import category
from gi_simulator.battle.watchers import normal_attack_ongoing
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent
from .definition import (
    A1_MAX_STACKS,
    A1_STEP_SPEED,
    BURST_ATTACK_SPEED,
    BURST_DURATION_FRAMES,
    BURST_PARAMS,
    C1_INITIAL_DELAY_FRAMES,
    C1_INITIAL_STACKS,
    C1_NAME,
    C1_TICK_OFFSETS,
    C2_CD_FRAMES_PER_GEO,
    C2_DELAY_FRAMES,
    C2_ENERGY_PER_GEO,
    C2_NAME,
    C4_NAME,
    C6_PRESERVE_CHANCE,
    CHARGE_DURATIONS,
    CHARGE_HITMARKS,
    CHARGE_TO_FINAL_FRAMES,
    CHARGE_TRANSITIONS,
    DEFAULT_SKILL_TRAVEL,
    NORMAL_0_STACK_CHARGED,
    NORMAL_0_STACK_DURATIONS,
    SKILL_PARAMS,
    SKILL_PARTICLE_BONUS_CHANCE,
    SKILL_PARTICLE_ICD_FRAMES,
    SKILL_PARTICLE_MAX,
    SKILL_PARTICLE_MIN,
    SKILL_RELEASE_FRAME,
    STACKS_DURATION,
    STACK_TERM,
    USHI_DURATION_FRAMES,
    USHI_HIT_ICD_FRAMES,
    USHI_TERM,
)
from .mechanics import (
    EXPIRY_KEYS,
    ID,
    NORMALS,
    add_stacks,
    end_burst_in_place,
    expire_in_place,
    geo_party_count,
    next_slash,
    parse_burst_prestack,
    parse_skill_params,
    record_rule,
    reset_charge_state,
)
from .models import AratakiittoInputs, SlashKind

ACTION_PARAMS = {
    'skill': SKILL_PARAMS,
    'skill_hold': SKILL_PARAMS,
    'burst': BURST_PARAMS,
}
STACKS_DURATION_FRAMES = int(STACKS_DURATION * 60)


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, 'key', '') or (act.source.key if getattr(act, 'source', None) else '')


def _atk_spd_adjust(frames: int, speed: float) -> float:
    speed = min(0.6, max(0.0, speed))
    factor = min(speed, 0.1 + (speed - 0.1) / 2)
    return float(frames - int(frames * factor))


def _prev_anim_state(ctx) -> tuple[str, int]:
    """根据上一前台动作是否在动画期内，映射为 gcsim 的 CurrentState 与普攻段数。"""
    fg = ctx.foreground
    if fg is None or fg.actor != ctx.owner or ctx.frame > fg.end:
        return 'idle', 0
    key = fg.key
    if key in NORMALS:
        return 'normal', int(key[-1])
    if key == 'charged_attack':
        return 'charged', 0
    if key in ('skill', 'skill_hold'):
        return 'skill', 0
    if key in ('low_plunge', 'high_plunge'):
        return 'plunge', 0
    return 'other', 0


def _charge_windup(prev_state: str, prev_normal_step: int, prev_slash: SlashKind, cur_slash: SlashKind) -> int:
    """严格对照 gcsim charge.go::windupFrames。"""
    if prev_state == 'normal':
        if cur_slash == 'saichi':
            if prev_normal_step == 1:
                return 14
            if prev_normal_step in (2, 3):
                return 21
        elif cur_slash in ('left', 'final'):
            return 10
    elif prev_state == 'charged':
        if cur_slash == 'saichi':
            if prev_slash == 'final':
                return 14
        elif cur_slash == 'left':
            if prev_slash in ('saichi', 'final'):
                return 17
            if prev_slash == 'right':
                return 28
        elif cur_slash == 'final':
            if prev_slash in ('saichi', 'final'):
                return 17
            if prev_slash in ('left', 'right'):
                return 25
    elif prev_state == 'skill':
        if cur_slash == 'saichi':
            return 14
        if cur_slash in ('left', 'final'):
            return 17
    elif prev_state == 'plunge':
        if cur_slash == 'saichi':
            return 11
        if cur_slash in ('left', 'final'):
            return 10
    return 0


def battle_adapter() -> BattleAdapter:
    last_fg_kind = ''
    next_c6_proc = False
    current_ca_c6_preserve = False
    pending_prestack = False
    pending_ushihit = 0

    def _schedule_stacks_expiry(ctx) -> None:
        version = ctx.version('stacks')

        def expire():
            if not ctx.current('stacks', version):
                return
            expire_in_place(ctx.world, 'stacks')
            ctx.log('state_expire', key='aratakiitto.stacks', target_id=None)

        ctx.schedule(ctx.frame + STACKS_DURATION_FRAMES, expire, priority=0)

    def _gain_stack_now(ctx, delta: int, *, mechanism: str, reason: str) -> None:
        if ctx.state is None:
            return
        add_stacks(ctx.state, delta, None, mechanism=mechanism, reason=reason)
        if delta > 0:
            _schedule_stacks_expiry(ctx)

    def initialize(ctx, supplied):
        nonlocal next_c6_proc
        if ctx.state is not None:
            ctx.state.battle_managed = True
        if _cons(ctx) >= 6:
            next_c6_proc = ctx.random() < C6_PRESERVE_CHANCE

    def keep_combo(state, key):
        return key in ('skill', 'skill_hold', 'dash') and last_fg_kind in ('normal', 'skill')

    def attack_speed(ctx, a1_stacks=None):
        """一斗自身的攻速来源。gcsim 在动作开始时按上一动作的状态读取攻速：

        - 爆发攻速只在普通攻击状态中有值：爆发、战技后的首段普攻不加速，在上一段普攻动画内开始的普攻加速，
          接在普攻之后的第一刀逆袈裟也加速（gcsim 的重击同样按攻速缩放）。
        - 突破一只在重击状态中有值：逆袈裟之间按层数加速，逆袈裟之后的第一段普攻也加速（gcsim 在新动作读取攻速之后
          才清空层数）。``a1_stacks`` 缺省为当前层数；重击按本刀更新后的层数读取（gcsim 先 ``a1Update`` 再读攻速）。
        """
        state = ctx.state
        if state is None:
            return 0.0
        stacks = state.a1_stacks if a1_stacks is None else a1_stacks
        speed = 0.0
        if stacks > 0 and ctx.member.character.ascension >= 1 and _prev_anim_state(ctx)[0] == 'charged':
            speed += stacks * A1_STEP_SPEED
        if state.burst_active and normal_attack_ongoing(ctx) and ctx.foreground.actor == ctx.owner:
            speed += BURST_ATTACK_SPEED
        return speed

    def adjust_timing(ctx, key, previous, timing, origins):
        nonlocal last_fg_kind, next_c6_proc, current_ca_c6_preserve, pending_prestack, pending_ushihit
        state = ctx.state
        prev_state, prev_normal_step = _prev_anim_state(ctx)
        params = ctx.action_params

        if key != 'charged_attack' and state is not None:
            reset_charge_state(state)

        if key in NORMALS:
            step = int(key[-1])
            burst_active = bool(state is not None and state.burst_active)
            stacks = state.stacks if state is not None else 0
            will_have_stacks = stacks > 0 or step in (2, 4) or (burst_active and step in (1, 3))
            if not will_have_stacks:
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames = NORMAL_0_STACK_DURATIONS[step]
                if origins.get('transition_frames.charged') in (None, 'builtin'):
                    timing.transition_frames['charged'] = NORMAL_0_STACK_CHARGED[step]
            # gcsim attack.go: CanQueueAfter = attackHitmarks[step]，攻速缩短后摇不会早于命中帧取消。
            hitmark = timing.hit_frames[-1]
            for target, value in list(timing.transition_frames.items()):
                if origins.get(f'transition_frames.{target}') in (None, 'builtin') and value < hitmark:
                    timing.transition_frames[target] = hitmark

        elif key == 'charged_attack' and state is not None:
            if prev_state != 'charged':
                reset_charge_state(state)
            prev_slash = state.slash_state
            prev_a1 = state.a1_stacks
            c6_preserve = _cons(ctx) >= 6 and next_c6_proc
            cur_slash = next_slash(prev_slash, state.stacks, c6_preserve)
            if prev_state == 'charged' and prev_slash == 'saichi' and cur_slash == 'saichi':
                raise ValueError('aratakiitto: Saichi Slash into Saichi Slash is invalid')
            current_ca_c6_preserve = c6_preserve

            windup = _charge_windup(prev_state, prev_normal_step, prev_slash, cur_slash)
            a1_base = 0 if prev_slash in ('idle', 'saichi', 'final') else prev_a1
            if cur_slash == 'saichi':
                a1_after = 0
                stacks_after = 0
            elif cur_slash in ('left', 'right'):
                a1_after = min(A1_MAX_STACKS, a1_base + 1) if ctx.member.character.ascension >= 1 else 0
                stacks_after = state.stacks if c6_preserve else max(0, state.stacks - 1)
            else:
                a1_after = a1_base
                stacks_after = max(0, state.stacks - 1)

            if _cons(ctx) >= 6:
                next_c6_proc = ctx.random() < C6_PRESERVE_CHANCE
            else:
                next_c6_proc = False

            # 动作开始时的攻速（含队友与装备来源），其中一斗自身的突破一按本刀更新后的 a1_after 计入。
            ca_speed = ctx.attack_speed() - attack_speed(ctx) + attack_speed(ctx, a1_after)
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(CHARGE_HITMARKS[cur_slash] - windup)]
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(CHARGE_DURATIONS[cur_slash] - windup)
            transitions = dict(CHARGE_TRANSITIONS[cur_slash])
            if cur_slash in CHARGE_TO_FINAL_FRAMES and next_slash(cur_slash, stacks_after, next_c6_proc) == 'final':
                transitions['charged'] = CHARGE_TO_FINAL_FRAMES[cur_slash]
            # gcsim charge.go：CanQueueAfter = 命中帧，攻速缩短后摇不会早于命中帧取消（同普攻）。
            ca_hitmark = float(CHARGE_HITMARKS[cur_slash] - windup)
            for target, raw_frames in transitions.items():
                if origins.get(f'transition_frames.{target}') in (None, 'builtin'):
                    timing.transition_frames[target] = max(ca_hitmark, _atk_spd_adjust(raw_frames - windup, ca_speed))

        elif key in ('skill', 'skill_hold'):
            travel, ushihit = parse_skill_params(params)
            pending_ushihit = ushihit
            if travel != DEFAULT_SKILL_TRAVEL and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(SKILL_RELEASE_FRAME + travel)]

        elif key == 'burst':
            prestack = parse_burst_prestack(params)
            pending_prestack = bool(prestack and prev_state == 'normal' and prev_normal_step == 1)


        last_fg_kind = category(key)

    def sample_cast(ctx, execution):
        nonlocal pending_prestack
        key = _action_key(execution)
        if key == 'charged_attack':
            ctx.world.character_inputs[ID] = AratakiittoInputs(c6_preserve_stack=current_ca_c6_preserve)
        elif key == 'burst':
            if pending_prestack:
                pending_prestack = False
                _gain_stack_now(ctx, 1, mechanism='burst', reason=f'N1 接爆发预叠 1 层{STACK_TERM}')
            cons = _cons(ctx)
            if cons >= 1:
                def c1_initial():
                    _gain_stack_now(ctx, C1_INITIAL_STACKS, mechanism='c1',
                                    reason=f'{C1_NAME}：爆发后获得 {C1_INITIAL_STACKS} 层{STACK_TERM}')
                    base = ctx.frame
                    for offset in C1_TICK_OFFSETS:
                        def c1_tick():
                            _gain_stack_now(ctx, 1, mechanism='c1', reason=f'{C1_NAME}：定时获得 1 层{STACK_TERM}')
                        ctx.schedule(base + offset, c1_tick)
                ctx.schedule(execution.start + C1_INITIAL_DELAY_FRAMES, c1_initial)
            if cons >= 2:
                geo = geo_party_count(ctx.world)
                if geo > 0:
                    def c2_apply():
                        energy = geo * C2_ENERGY_PER_GEO
                        cd_frames = geo * C2_CD_FRAMES_PER_GEO
                        ctx.reduce_cooldown('burst', cd_frames)
                        ctx.run_effects(ActionEffects(energy_events=[
                            EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=energy, reason=C2_NAME)
                        ]), C2_NAME)
                        record_rule('c2', True, f'{C2_NAME}：回复能量并缩短爆发冷却',
                                    geo_count=geo, energy=energy, cooldown_frames=cd_frames)
                    ctx.schedule(execution.start + C2_DELAY_FRAMES, c2_apply)

    def state_event(ctx, event):
        nonlocal pending_ushihit
        if event.source_id != ID:
            return False
        if event.key == 'aratakiitto.stacks' and event.operation == 'refresh':
            _schedule_stacks_expiry(ctx)
            return True
        if event.key == 'aratakiitto.burst' and event.operation == 'refresh':
            start = ctx.frame
            version = ctx.version('burst')

            def expire_burst():
                if not ctx.current('burst', version):
                    return
                applied = end_burst_in_place(ctx.world)
                ctx.log('state_expire', key='aratakiitto.burst', target_id=None)
                if applied:
                    ctx.run_effects(ActionEffects(applied_effects=applied), C4_NAME)

            ctx.schedule(start + BURST_DURATION_FRAMES, expire_burst, priority=0)
            return True
        if event.key == 'aratakiitto.ushi' and event.operation == 'refresh':
            start = ctx.frame
            version = ctx.version('ushi')
            ushihit = pending_ushihit
            pending_ushihit = 0

            if ushihit > 0:
                start_limit = 6 - 2 * (ushihit - 1)
                next_possible = 0
                for i in range(ushihit):
                    span = (start_limit + 2 * i) * 60 - next_possible
                    gain = int(ctx.random() * span) + next_possible if span > 0 else next_possible
                    next_possible = gain + USHI_HIT_ICD_FRAMES

                    def on_ushi_hit(v=version):
                        if not ctx.current('ushi', v) or ctx.state is None or not ctx.state.ushi_active:
                            return
                        _gain_stack_now(ctx, 1, mechanism='skill', reason=f'{USHI_TERM}受到伤害，获得 1 层{STACK_TERM}')

                    ctx.schedule(start + gain, on_ushi_hit)

            def expire_ushi():
                if not ctx.current('ushi', version):
                    return
                if ctx.state is not None and ctx.state.ushi_active:
                    ctx.state.ushi_active = False
                    _gain_stack_now(ctx, 1, mechanism='skill', reason=f'{USHI_TERM}持续时间结束离开，获得 1 层{STACK_TERM}')
                ctx.log('state_expire', key='aratakiitto.ushi', target_id=None)

            ctx.schedule(start + USHI_DURATION_FRAMES, expire_ushi, priority=0)
            ctx.spawn_construct('ushi', USHI_DURATION_FRAMES, expire_ushi)
            return True
        return False

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key != 'skill':
            return
        if ctx.ready('particles'):
            ctx.gate('particles', SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
            count = SKILL_PARTICLE_MAX if ctx.random() < SKILL_PARTICLE_BONUS_CHANCE else SKILL_PARTICLE_MIN
            ctx.particles(count, 'geo')

    def before_switch(ctx):
        nonlocal last_fg_kind
        last_fg_kind = ''
        if ctx.state is not None:
            reset_charge_state(ctx.state)
            if ctx.state.burst_active and ctx.active_id == ctx.owner:
                applied = end_burst_in_place(ctx.world)
                ctx.version('burst')
                ctx.invalidate_state('aratakiitto.burst')
                ctx.log('state_expire', key='aratakiitto.burst', target_id=None, reason='switch')
                if applied:
                    ctx.run_effects(ActionEffects(applied_effects=applied), C4_NAME)

    def expire_state(ctx, key, target):
        name = key.removeprefix('aratakiitto.')
        if not key.startswith('aratakiitto.') or name not in EXPIRY_KEYS:
            return False
        applied = expire_in_place(ctx.world, name)
        if applied:
            ctx.run_effects(ActionEffects(applied_effects=applied), C4_NAME)
        return True

    return BattleAdapter(
        normal_count=4,
        action_params=ACTION_PARAMS,
        initialize=initialize,
        keep_combo=keep_combo,
        attack_speed=attack_speed,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        state_event=state_event,
        resolved=resolved,
        before_switch=before_switch,
        expire_state=expire_state,
    )

"""恰斯卡的时间相关特例：夜魂加持的动作映射与夜魂值消耗、加持结束时的下坠、多重瞄准的蓄力与发射帧、随机装填、
六命「命袭」、产球、突破四流焰追影弹与命座追加伤害的延迟（均参考 gcsim）。

夜魂值只会因时间与冲刺减少，因此每个动作开始时即可算出加持会在何时结束：动作期间结束时，此后的动作帧改为
“结束时刻 + 下坠落地帧”（多重瞄准长按另加 29 帧）；长按蓄力未完成时只发射结束后 10 帧内已装填的子弹；点按在加持
结束后才命中时不造成伤害。限制：加持结束不会重置普攻段数（gcsim 会），加持结束时处于空闲状态的 37 帧切人冷却不模拟。
"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import shift_snapshot
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import NightsoulBurstEvent
from .definition import (DEFINITION, MAGAZINE, DRAIN_INTERVAL, DRAIN_PER_TICK, DASH_NIGHTSOUL, EXIT_EPSILON,
                         PLUNGE_WINDOW, AIM_WINDUP, LOAD_FRAMES, C6_LOAD_FRAMES, C6_INSTANT_LOAD_FRAMES, FIRE_OFFSETS,
                         AIM_RECOVERY, AIM_RECOVERY_DEFAULT, AIM_CHARGE_GRACE, AIM_FALL_DELAY, FALL_FRAMES,
                         FALL_FRAMES_DEFAULT, TAP_WINDUP, NORMAL_WINDUP, PARTICLE_COUNT, C6_DURATION, C2_DELAY)
from .mechanics import (SHELLS, TAP, VOLLEYS, burning_element, burst_elements, consume_nightsoul, exit_blessing,
                        fired_order, load_magazine, record_rule)
from .models import ChascaInputs

SHADOWHUNT_ICD = AttachmentConfig(icd_group='chasca.shadowhunt', icd_frames=90, icd_sequence=[1, 0])
SHINING_ICD = AttachmentConfig(icd_group='chasca.shining', icd_frames=90, icd_sequence=[1, 0, 1, 0, 1, 0])
AIM_PREVIOUS = ('normal', 'charged', 'skill', 'burst')  # 这些动作之后长按没有前摇
NORMALS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4')
C6_FRAMES = round(C6_DURATION * 60)
TALENT_CATEGORIES = {TAP: 'skill', 'skill_exit': 'skill', 'blessing_dash': 'skill', 'burning_shell': 'skill',
                     'aimed_shot': 'normal', **{key: 'skill' for key in VOLLEYS}}


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def resolve_action(state, key):
    """夜魂加持期间：普攻为多重瞄准点按，重击为装填 6 枚的长按，战技为结束加持，冲刺消耗夜魂值；不能跳跃。"""
    if state is None or not state.blessing:
        return key
    if key.startswith('normal_attack_'):
        return TAP
    if key == 'jump':
        raise ValueError("Chasca cannot jump during Nightsoul's Blessing")
    return {'charged_attack': f'charged_shadowhunt_{MAGAZINE}', 'skill': 'skill_exit',
            'dash': 'blessing_dash'}.get(key, key)


def timing_key(state, key):
    if key in VOLLEYS:
        return 'charged_shadowhunt'
    if key == 'burst' and state is not None and state.blessing:
        return 'burst_blessing'
    return key


def coordinated_variant(state):
    return 'blessing' if state is not None and state.blessing else None


def _shift(timing, frames):
    timing.hit_frames = [f + frames for f in timing.hit_frames]
    shift_snapshot(timing, frames)
    timing.duration_frames += frames
    timing.transition_frames = {k: v + frames for k, v in timing.transition_frames.items()}


def _fall(timing, exit_frame, extra):
    """动作帧在加持结束（相对动作开始 ``exit_frame``）之后的，改为结束时刻 + 额外延迟 + 下坠落地帧。"""
    transitions = dict(timing.transition_frames)
    for kind in {*FALL_FRAMES, *transitions}:
        value = transitions.get(kind, timing.duration_frames)
        if value >= exit_frame:
            transitions[kind] = exit_frame + extra + FALL_FRAMES.get(kind, FALL_FRAMES_DEFAULT)
    timing.transition_frames = transitions
    if timing.duration_frames >= exit_frame:
        timing.duration_frames = exit_frame + extra + FALL_FRAMES_DEFAULT


def battle_adapter():
    drain = {'start': 0}
    plunge = {'until': -1}
    c6 = {'until': -1}
    particles = {'done': False}
    pending = {}  # 动作开始帧 -> adjust_timing 算出的装填 / 点按结果，交给 sample_cast

    def predicted_exit(ctx, consume=0.0):
        """按当前夜魂值与消耗节奏推算加持结束的帧（相对当前帧）；不在加持中时为 ``None``。"""
        state = ctx.state
        if state is None or not state.blessing:
            return None
        points = state.nightsoul - consume
        if points < EXIT_EPSILON:
            return 0
        tick = drain['start'] + DRAIN_INTERVAL
        if tick <= ctx.frame:
            tick += ((ctx.frame - tick) // DRAIN_INTERVAL + 1) * DRAIN_INTERVAL
        while True:
            points -= DRAIN_PER_TICK
            if points < EXIT_EPSILON:
                return tick - ctx.frame
            tick += DRAIN_INTERVAL

    def c6_active(ctx):
        return _cons(ctx) >= 6 and ctx.member.character.ascension >= 1 and ctx.frame < c6['until']

    def volley_timing(ctx, key, previous, timing):
        count = VOLLEYS[key]
        instant = c6_active(ctx)
        if instant and count != MAGAZINE:
            raise ValueError(f'chasca.{key}: Hunter\'s Gaze (C6) requires loading all {MAGAZINE} shells')
        windup = 0 if previous in AIM_PREVIOUS else AIM_WINDUP
        table = C6_INSTANT_LOAD_FRAMES if instant else C6_LOAD_FRAMES if _cons(ctx) >= 6 else LOAD_FRAMES
        loads = [windup + table[i] for i in range(count)]
        fire = loads[-1]
        exit_frame = predicted_exit(ctx)
        if exit_frame is not None and fire > exit_frame + AIM_CHARGE_GRACE:
            fire = exit_frame + AIM_CHARGE_GRACE
            loads = [f for f in loads if f <= fire]
        magazine = list(ctx.state.magazine) if ctx.state.magazine else load_magazine(ctx.world)
        fired = fired_order(magazine, len(loads))
        timing.hit_frames = [float(fire + FIRE_OFFSETS[i]) for i in range(len(loads))]
        timing.hit_applications = {i: SHADOWHUNT_ICD if element == 'anemo' else SHINING_ICD
                                   for i, element in enumerate(fired)}
        timing.duration_frames = float(fire + AIM_RECOVERY_DEFAULT)
        timing.transition_frames = {kind: float(fire + value) for kind, value in AIM_RECOVERY.items()}
        pending[ctx.frame] = dict(magazine=magazine, loads=loads, instant=instant)
        if exit_frame is not None:
            _fall(timing, exit_frame, AIM_FALL_DELAY)

    def adjust_timing(ctx, key, previous, timing, origins):
        state = ctx.state
        if state is None:
            return
        builtin = origins.get('hit_frames') == 'builtin'
        if key in NORMALS and previous not in ('normal', 'charged') and builtin:
            _shift(timing, NORMAL_WINDUP)
        if key in VOLLEYS and builtin:
            volley_timing(ctx, key, previous, timing)
            return
        if not state.blessing or key == 'skill_exit':
            return
        exit_frame = predicted_exit(ctx, DASH_NIGHTSOUL if key == 'blessing_dash' else 0)
        if key == TAP and builtin:
            if previous != 'normal':
                timing.hit_frames = [f + TAP_WINDUP for f in timing.hit_frames]
            landed = not timing.hit_frames or timing.hit_frames[0] < exit_frame
            if not landed:
                timing.hit_frames = []
            pending[ctx.frame] = dict(tap=landed)
        _fall(timing, exit_frame, 0)

    def set_inputs(ctx, execution, inputs):
        execution.inputs[ctx.owner] = ctx.world.character_inputs[ctx.owner] = inputs

    def trigger_c6(ctx):
        """六命：装填转化后的子弹时获得 3 秒「命袭」（3 秒一次）。"""
        if _cons(ctx) < 6 or ctx.member.character.ascension < 1 or not ctx.ready('c6'):
            return
        ctx.gate('c6', C6_FRAMES, inclusive=True)
        c6['until'] = ctx.frame + C6_FRAMES
        record_rule('c6', True, '装填转化后的追影弹：获得命袭', until=c6['until'])

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        start = execution.start
        if key in VOLLEYS and start in pending:
            info = pending.pop(start)
            magazine, loads = info['magazine'], info['loads']
            if info['instant']:
                c6['until'] = -1
                record_rule('c6', True, '命袭：本次多重瞄准立即完成蓄力')
            set_inputs(ctx, execution, ChascaInputs(magazine=magazine, loaded=len(loads), c6_instant=info['instant']))
            ctx.state.magazine = load_magazine(ctx.world, ctx.random)
            for frame, element in zip(loads, magazine):
                if element != 'anemo':
                    ctx.schedule(start + frame, lambda: trigger_c6(ctx))
        elif key == TAP and start in pending:
            if not pending.pop(start)['tap']:
                set_inputs(ctx, execution, ChascaInputs(loaded=0))
        elif key == 'burst':
            set_inputs(ctx, execution, ChascaInputs(burst_elements=burst_elements(ctx.world, ctx.random)))
        elif key == 'low_plunge' and not execution.background and ctx.frame > plunge['until']:
            raise ValueError("chasca.low_plunge: only available right after Nightsoul's Blessing ends")

    def start_drain(ctx):
        version = ctx.version('blessing')
        drain['start'] = ctx.frame
        particles['done'] = False

        def tick():
            if not ctx.current('blessing', version) or not ctx.state.blessing:
                return
            effects = ActionEffects()
            consume_nightsoul(ctx.state, effects, DRAIN_PER_TICK)
            if effects.emitted_events or effects.state_events:
                ctx.run_effects(effects, '夜魂值消耗')
            if ctx.current('blessing', version) and ctx.state.blessing:
                ctx.schedule(ctx.frame + DRAIN_INTERVAL, tick)
        ctx.schedule(ctx.frame + DRAIN_INTERVAL, tick)

    def end_blessing(ctx):
        """加持结束：停止消耗，战技从此刻起进入冷却，26 帧内可以下落攻击。"""
        exit_blessing(ctx.state)
        ctx.version('blessing')
        level = ctx.state.skill_level
        ctx.cooldown('skill', ctx.frame + round(DEFINITION.named_parameter('skill_cooldown', level) * 60))
        plunge['until'] = ctx.frame + PLUNGE_WINDOW
        ctx.log('resource', resource='nightsoul', value=0, reason='blessing_end')

    def state_event(ctx, event):
        if event.key != 'chasca.blessing':
            return False
        if event.operation == 'activate':
            start_drain(ctx)
        elif event.operation == 'clear':
            end_blessing(ctx)
        return True

    def resolved(ctx, execution, skill):
        """每次夜魂加持中首个命中的追影弹产 5 个风元素微粒。"""
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key not in SHELLS or particles['done']:
            return
        particles['done'] = True
        ctx.particles(PARTICLE_COUNT, 'anemo')

    def on_event(ctx, event):
        """突破四：队伍触发夜魂迸发时发射流焰追影弹（60 帧后命中，元素随机）。"""
        if not isinstance(event, NightsoulBurstEvent) or ctx.member.character.ascension < 4:
            return
        element = burning_element(ctx.world, ctx.random)
        record_rule('a4', True, '夜魂迸发：发射流焰追影弹', element=element or 'anemo')
        ctx.start_action('burning_shell', inputs={ctx.owner: ChascaInputs(burning_element=element)})

    def followup_delay(ctx, followup, ordinal):
        key = followup.skill.source.key if followup.skill.source else ''
        return C2_DELAY if key in ('c2_blast', 'c4_blast') else None

    def initialize(ctx, supplied):
        """按帧战斗开始时随机装填第一次多重瞄准的弹匣（未显式提供时）。"""
        state = ctx.state
        if state is not None and not state.magazine:
            state.magazine = load_magazine(ctx.world, ctx.random)

    return BattleAdapter(normal_count=4, resolve_action=resolve_action, timing_key=timing_key,
                         coordinated_variant=coordinated_variant, adjust_timing=adjust_timing, sample_cast=sample_cast,
                         state_event=state_event, resolved=resolved, on_event=on_event, followup_delay=followup_delay,
                         initialize=initialize, talent_categories=TALENT_CATEGORIES)

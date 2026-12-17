"""夜兰的时间相关特例：协同攻击触发与限频、破局概率、突破四计时、一命充能、形态动作映射。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.watchers import watch_normal_attacks
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .definition import DEFINITION, C1_SKILL_CHARGES, THROW_GATE_FRAMES, MARKED_ENEMIES
from .mechanics import MASTERMIND_ARROWS, EXPIRY_KEYS, expire_in_place, record_rule
from .models import A4_MAX_SECONDS

C2_ARROW_FRAME = 17  # gcsim：二命水箭在协同攻击触发后 17 帧命中


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def charges(ctx, key):
    if key == 'skill' and _cons(ctx) >= 1:
        record_rule('c1_charges', True, '一命战技拥有两次可使用次数', charges=C1_SKILL_CHARGES)
        return C1_SKILL_CHARGES
    return 1


def resolve_action(state, key):
    """满蓄力瞄准在破局状态下发射破局矢；六命运筹帷幄期间普通攻击发射破局矢。"""
    if state is None:
        return key
    if key == 'charged_attack' and state.breakthrough:
        return 'charged_breakthrough_barb'
    mastermind = f'mastermind_{key}'
    if mastermind in MASTERMIND_ARROWS and state.mastermind_arrows:
        return mastermind
    return key


SKILL_PARAMS = frozenset({'hold'})


def hold_frames(params):
    """长按战技持续的帧数（``skill[hold=N]``，负数按 0，至多上游的长按持续时间 3 秒）。"""
    limit = round(DEFINITION.named_parameter('skill_hold_duration', 10) * 60)
    return min(max(params.get('hold', 0), 0), limit)


def _shift_hold(timing, origins, frames):
    """长按：络命丝在快速移动结束时引爆，命中、产球、冷却开始（快速移动结束时起算）、时长与衔接帧整体推迟。
    gcsim 未实现长按（只有 TODO），资料未查到长按的帧数据：按点按帧加长按帧数近似，并标为暂定。"""
    for field in ('duration_frames', 'particle_frame'):
        if origins.get(field) == 'builtin' and getattr(timing, field) is not None:
            setattr(timing, field, getattr(timing, field) + frames)
    if origins.get('hit_frames') == 'builtin':
        timing.hit_frames = [f + frames for f in timing.hit_frames]
    if timing.cooldown_start_frame is not None:
        timing.cooldown_start_frame += frames
    for transition, value in list(timing.transition_frames.items()):
        if origins.get(f'transition_frames.{transition}') == 'builtin':
            timing.transition_frames[transition] = value + frames
    timing.provisional = True


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'skill':
        hold = hold_frames(ctx.action_params)
        if hold:
            _shift_hold(timing, origins, hold)
        return
    # 二命水箭与三支协同水箭同属一次动作，命中帧在前，且不受协同攻击的附着冷却影响。
    if key == 'exquisite_throw' and _cons(ctx) >= 2 and ctx.state.c2_ready:
        timing.hit_frames = [C2_ARROW_FRAME, *timing.hit_frames]
        shifted = {i + 1: config for i, config in timing.hit_applications.items()}
        timing.hit_applications = {0: AttachmentConfig(icd_frames=0, icd_group='yelan.c2_arrow'), **shifted}


def throw(ctx):
    ctx.schedule(ctx.frame, lambda: ctx.state.burst_active and ctx.start_action('exquisite_throw'))


def prepare_inputs(ctx, execution):
    """当前场上角色开始普通攻击时触发协同攻击，每 60 帧至多一次；持续普攻期间每 60 帧再触发（gcsim）。"""
    watch_normal_attacks(ctx, execution, 'throw', THROW_GATE_FRAMES,
                         lambda: bool(ctx.state and ctx.state.burst_active), lambda: throw(ctx),
                         delay_key='yelan', inclusive=True)


def observe_hit(ctx, execution, skill):
    """夜兰战技命中：按标记数概率获得破局；玄掷玲珑存在时追加一次协同攻击（无限频）。"""
    if execution.actor != ctx.owner or skill.source is None or skill.source.key != 'skill':
        return
    chance = DEFINITION.named_parameter('breakthrough_chance', 1) * MARKED_ENEMIES
    if ctx.random() < chance:
        ctx.state.breakthrough = True
        record_rule('breakthrough', True, '络命丝爆发获得破局', chance=chance)
    if ctx.state.burst_active:
        throw(ctx)


def state_event(ctx, event):
    """玄掷玲珑开始时启动突破四计时；返回 False，让通用时间线安排到期。"""
    if event.key == 'yelan.burst' and event.operation == 'refresh':
        version = ctx.version('a4')

        def tick():
            if not ctx.current('a4', version) or not ctx.state.burst_active:
                return
            ctx.state.a4_seconds = min(A4_MAX_SECONDS, ctx.state.a4_seconds + 1)
            if ctx.state.a4_seconds < A4_MAX_SECONDS:
                ctx.schedule(ctx.frame + 60, tick)
        ctx.schedule(ctx.frame + 60, tick)
    return False


def expire_state(ctx, key, target):
    name = key.removeprefix('yelan.')
    if not key.startswith('yelan.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=4, charges=charges, resolve_action=resolve_action,
                         adjust_timing=adjust_timing, prepare_inputs=prepare_inputs, observe_hit=observe_hit,
                         state_event=state_event, expire_state=expire_state,
                         talent_categories={'aimed_shot': 'normal'}, action_params={'skill': SKILL_PARAMS})

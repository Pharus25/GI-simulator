"""哥伦比娅的时间相关特例：引力值积攒与引力干涉、涟漪节奏与产球、月露涤荡、状态到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from .definition import (A4_MOONRIDGE_DEW, A4_MOONRIDGE_WINDOW, DEFINITION, C2_GRAVITY_RATE, GRAVITY_WINDOW_FRAMES, GRAVITY_STEP_FRAMES, GRAVITY_PER_STEP,
                         PARTICLE_GATE_FRAMES, PARTICLE_SINGLE_CHANCE, SKILL_FRAME)
from .mechanics import EXPIRY_KEYS, clear_gravity, dominant_type, expire_in_place

MOONDEW_HITS = [62.0, 70.0, 92.0]
MOONDEW_TRANSITIONS = {'normal': 82.0, 'charged': 80.0, 'skill': 55.0, 'burst': 55.0, 'dash': 55.0, 'jump': 55.0,
                       'swap': 55.0}


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def adjust_timing(ctx, key, previous, timing, origins):
    """拥有草露时，重击转为月露涤荡（三段直接月绽放）。"""
    if key != 'charged_attack' or ctx.state is None or origins.get('hit_frames') != 'builtin':
        return
    if ctx.reaction_context.dew >= 1:
        ctx.state.moondew_pending = True
        timing.hit_frames, timing.duration_frames = list(MOONDEW_HITS), 124
        timing.transition_frames = dict(MOONDEW_TRANSITIONS)


def sample_cast(ctx, execution):
    key = getattr(execution.action, 'key', '')
    state = ctx.state
    if key in ('charged_attack', 'charged_moondew') and (state.moondew_pending or key == 'charged_moondew'):
        ctx.consume_verdant_dew(1)
    elif key == 'skill':
        start_gravity(ctx)


def after_hit(ctx, execution):
    # 一命：施放战技（命中后）立即触发一次引力干涉，不清空已积攒的引力值。
    state = ctx.state
    if (execution.actor == ctx.owner and getattr(execution.action, 'key', '') == 'skill' and state is not None
            and state.c1_pending):
        state.c1_pending = False
        ctx.start_action(f'gravity_{dominant_type(ctx.world, state)}')


def start_gravity(ctx):
    """涟漪存在期间每 3 帧检查：两秒窗口内为最近一次月曜反应类型积攒引力值，满后触发引力干涉。"""
    version = ctx.version('gravity')
    rate = GRAVITY_PER_STEP * (1 + (C2_GRAVITY_RATE / 100 if _cons(ctx) >= 2 else 0))
    cap = DEFINITION.named_parameter('gravity_max', 1)
    window = {'end': -1}

    def step():
        state = ctx.state
        if not ctx.current('gravity', version) or state is None or not state.ripple:
            return
        if state.gravity_signal:
            state.gravity_signal = False
            window['end'] = ctx.frame + GRAVITY_WINDOW_FRAMES
        if ctx.frame < window['end'] and state.gravity_last is not None:
            setattr(state, f'gravity_{state.gravity_last}', getattr(state, f'gravity_{state.gravity_last}') + rate)
            if state.gravity >= cap:
                kind = dominant_type(ctx.world, state)
                clear_gravity(state)
                ctx.log('gravity_interference', reaction=kind)
                ctx.start_action(f'gravity_{kind}')
        ctx.schedule(ctx.frame + GRAVITY_STEP_FRAMES, step)
    ctx.schedule(ctx.frame, step)


def refresh_period(ctx, effect, previous):
    """涟漪已存在时再次施放战技只刷新持续时间，不打断原有节奏（gcsim）。"""
    if effect.effect_id != 'columbina.ripple' or previous is None or ctx.frame >= previous['end']:
        return False
    # 持续时间自施放开始计算（含命中前的 21 帧）；刷新发生在战技生效帧。
    previous['end'] = ctx.frame - SKILL_FRAME + round(effect.duration * 60)
    end = previous['end']
    ctx.schedule(end, lambda: ctx.expire_period('columbina.ripple', previous) if previous['end'] == end else None,
                 priority=0)
    return True


def resolved(ctx, execution, skill):
    """引力涟漪命中：3 秒内一次，67% 1 个、33% 2 个水元素微粒（gcsim）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key != 'ripple' or not ctx.ready('particles'):
        return
    ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
    ctx.particles(1 if ctx.random() < PARTICLE_SINGLE_CHANCE else 2, 'hydro')


def on_event(ctx, event):
    """突破四：月之领域中触发月绽放时提供山月草露，每 18 秒至多 3 枚（窗口自首枚起计时）。"""
    state = ctx.state
    if (not isinstance(event, ReactionEvent) or event.reaction != Reaction.LUNAR_BLOOM or state is None
            or not state.domain or ctx.member.character.ascension < 4):
        return
    window = ctx.stacks('moonridge')  # 本窗口内获得山月草露的帧
    if window and ctx.frame - window[0] >= A4_MOONRIDGE_WINDOW * 60:
        window.clear()
    if len(window) < A4_MOONRIDGE_DEW and ctx.add_moonridge_dew():
        window.append(ctx.frame)


def expire_period(ctx, key):
    if key == 'columbina.ripple':
        expire_in_place(ctx.world, 'ripple')
        ctx.version('gravity')


def expire_state(ctx, key, target):
    name = key.removeprefix('columbina.')
    if not key.startswith('columbina.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=3, adjust_timing=adjust_timing, sample_cast=sample_cast, after_hit=after_hit,
                         refresh_period=refresh_period, resolved=resolved, expire_period=expire_period,
                         expire_state=expire_state, on_event=on_event, talent_categories={'charged_moondew': 'normal'})

"""雷泽的时间相关特例：点按/长按帧表与冷却、雷之印回能与到期、雷牙攻速与退场清除、突破一/一命/六命。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from .definition import (
    A1_NAME,
    A1_SKILL_CD_REDUCTION,
    BURST_CLEAR_SIGIL_FRAME,
    BURST_DURATION_FRAMES,
    BURST_HITMARK,
    BURST_NAME,
    BURST_SWAP_REFUND_MAX,
    C1_DURATION_FRAMES,
    C1_NAME,
    C6_DELAY_FRAMES,
    C6_ICD_FRAMES,
    CHARACTER_ID,
    DEFINITION,
    HOLD_PARTICLES,
    PARTICLE_ICD_FRAMES,
    PRESS_PARTICLES,
    SIGIL_DURATION_FRAMES,
    SKILL_HOLD_CD_FRAMES,
    SKILL_NAME,
    SKILL_PARAMS,
    WOLF_DELAY_FRAMES,
)
from .mechanics import EXPIRY_KEYS, NORMALS, clear_sigils, expire_in_place, parse_skill_hold, record_rule

ID = CHARACTER_ID
ACTION_PARAMS = {'skill': SKILL_PARAMS}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def initialize(ctx, supplied):
    if ctx.state is not None:
        ctx.state.battle_managed = True


def adjust_timing(ctx, key, previous, timing, origins):
    if key in NORMALS and timing.hit_frames:
        # gcsim attack.go: CanQueueAfter = attackHitmarks[step]，攻速缩短后摇不会早于命中帧取消。
        hitmark = timing.hit_frames[-1]
        for target, value in list(timing.transition_frames.items()):
            if origins.get(f'transition_frames.{target}') in (None, 'builtin') and value < hitmark:
                timing.transition_frames[target] = hitmark
        return

    state = ctx.state
    burst_active = state is not None and state.burst_active
    is_hold = key == 'skill_hold' or (key == 'skill' and parse_skill_hold(ctx.action_params) == 1)

    if key in ('skill', 'skill_hold'):
        if is_hold:
            if origins.get('cooldown_frames') == 'builtin':
                timing.cooldown_frames = float(SKILL_HOLD_CD_FRAMES)
            if origins.get('cooldown_start_frame') == 'builtin':
                timing.cooldown_start_frame = 52.0
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [55.0]
            timing.blunt = True
            if burst_active:
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames = 96.0
                timing.transition_frames = {'dash': 53.0, 'jump': 52.0, 'swap': 88.0}
            else:
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames = 103.0
                timing.transition_frames = {'normal': 102.0, 'dash': 52.0, 'jump': 52.0, 'swap': 91.0}
        elif burst_active:
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = 76.0
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [33.0]
            if origins.get('cooldown_start_frame') == 'builtin':
                timing.cooldown_start_frame = 31.0
            timing.transition_frames = {'dash': 32.0, 'jump': 32.0, 'swap': 75.0}

        if ctx.member.character.ascension >= 1 and origins.get('cooldown_frames') == 'builtin' and timing.cooldown_frames:
            timing.cooldown_frames = float(int(timing.cooldown_frames * (100 - A1_SKILL_CD_REDUCTION) / 100))
            record_rule('a1', True, f'{A1_NAME}：元素战技冷却缩短', cooldown_frames=timing.cooldown_frames)


def sample_cast(ctx, execution):
    key = getattr(execution.action, 'key', '')
    is_hold = key == 'skill_hold' or (key == 'skill' and parse_skill_hold(getattr(execution.action, 'params', None) or {}) == 1)

    if is_hold:
        hit_frame = int(execution.timing.hit_frames[0]) if execution.timing.hit_frames else 55
        def _clear_hold():
            if ctx.state is None:
                return
            effects = ActionEffects()
            if clear_sigils(ctx.state, effects, SKILL_NAME) > 0:
                ctx.run_effects(effects, SKILL_NAME)
        ctx.schedule(execution.start + hit_frame, _clear_hold)
    elif key == 'burst':
        if ctx.member.character.ascension >= 1:
            def _a1_reset():
                ctx.reset_cooldown('skill')
                record_rule('a1', True, f'{A1_NAME}：施放雷牙重置元素战技冷却')
            ctx.schedule(execution.start + BURST_HITMARK, _a1_reset)


def resolved(ctx, execution, skill):
    source = skill.source
    if source is None or source.character_id != ctx.owner:
        return
    state = ctx.state
    burst_active = state is not None and state.burst_active
    if source.key == 'skill_press' and not burst_active:
        if ctx.ready('razor.press_particle_icd'):
            ctx.gate('razor.press_particle_icd', PARTICLE_ICD_FRAMES)
            ctx.particles(PRESS_PARTICLES, 'electro')
    elif source.key == 'skill_hold' and not burst_active:
        if ctx.ready('razor.hold_particle_icd'):
            ctx.gate('razor.hold_particle_icd', PARTICLE_ICD_FRAMES)
            ctx.particles(HOLD_PARTICLES, 'electro')


def on_particles(ctx, count, element):
    if _cons(ctx) < 1 or ctx.active_id != ctx.owner or ctx.state is None:
        return
    ctx.state.c1_active = True
    version = ctx.version('razor.c1')

    def _expire():
        if ctx.current('razor.c1', version) and ctx.state is not None:
            ctx.state.c1_active = False

    ctx.schedule(ctx.frame + C1_DURATION_FRAMES, _expire)
    record_rule('c1', True, f'{C1_NAME}：在场拾取元素微粒，伤害提高 10%', duration_frames=C1_DURATION_FRAMES)


def _state_event(ctx, event, burst_end):
    key = event.key
    operation = event.operation
    if key == 'razor.sigil' and operation == 'refresh':
        version = ctx.version('razor.sigil')
        def _expire_sigil():
            if ctx.current('razor.sigil', version) and ctx.state is not None:
                ctx.state.sigils = 0
        ctx.schedule(ctx.frame + SIGIL_DURATION_FRAMES, _expire_sigil)
        return True
    if key == 'razor.burst' and operation == 'activate':
        version = ctx.version('razor.burst')
        def _expire_burst():
            if ctx.current('razor.burst', version) and ctx.state is not None:
                ctx.state.burst_active = False
        # 雷牙持续 15 秒从第 32 帧（burstHitmark）起算，effect_frame 在第 7 帧。
        end = ctx.frame + (BURST_HITMARK - BURST_CLEAR_SIGIL_FRAME) + BURST_DURATION_FRAMES
        burst_end[ctx.owner] = end
        ctx.schedule(end, _expire_burst)
        return True
    if key == 'razor.c6_icd' and operation == 'activate':
        version = ctx.version('razor.c6_icd')
        def _expire_c6():
            if ctx.current('razor.c6_icd', version) and ctx.state is not None:
                ctx.state.c6_ready = True
        ctx.schedule(ctx.frame + C6_ICD_FRAMES, _expire_c6)
        return True
    return False


def _before_switch(ctx, burst_end):
    if ctx.state is not None and ctx.state.burst_active:
        ctx.state.burst_active = False
        ctx.version('razor.burst')
        ctx.state_event(StateEvent(source_id=ID, key='razor.burst', operation='clear'))
        remaining = min(max(burst_end.pop(ctx.owner, ctx.frame) - ctx.frame, 0), BURST_DURATION_FRAMES)
        refund = BURST_SWAP_REFUND_MAX * remaining / BURST_DURATION_FRAMES
        if refund > 0:
            ctx.run_effects(ActionEffects(energy_events=[EnergyEvent(
                kind='direct_energy', source_id=ID, target_id=ID, amount=refund, reason=BURST_NAME)]), BURST_NAME)
            record_rule('burst', True, f'{BURST_NAME}：退场返还 {refund:.2f} 点元素能量', refund=refund)


def attack_speed(ctx):
    state = ctx.state
    if state is None or not state.burst_active:
        return 0.0
    return DEFINITION.named_parameter('burst_atk_speed', state.burst_level)


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill and followup.skill.source else ''
    if key == 'wolf_companion':
        return WOLF_DELAY_FRAMES
    if key == 'c6_lightning':
        return C6_DELAY_FRAMES
    raise ValueError(f'Unknown razor followup key: {key}')


def expire_state(ctx, key, target):
    name = key.removeprefix('razor.')
    if not key.startswith('razor.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    burst_end: dict[int, int] = {}  # 每场战斗独立：雷牙的结束帧，用于退场返还能量

    def state_event(ctx, event):
        return _state_event(ctx, event, burst_end)

    def before_switch(ctx):
        _before_switch(ctx, burst_end)

    return BattleAdapter(
        normal_count=4,
        action_params=ACTION_PARAMS,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        on_particles=on_particles,
        state_event=state_event,
        before_switch=before_switch,
        attack_speed=attack_speed,
        followup_delay=followup_delay,
        expire_state=expire_state,
    )

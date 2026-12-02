"""优菈的时间相关特例：点按/长按产球、二命缩短长按冷却、冰涡之剑与残缺光降之剑命中延迟、
突破四重置战技冷却、光降之剑第 117 帧开始充能 / 第 565 帧或退场触发并在 35 帧后引爆、
六命 50% 额外叠层、下落碰撞参数。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .actions import cast_lightfall_sword
from .definition import (
    A1_HITMARK,
    BURST_WALK_CANCEL_FRAME,
    C2_NAME,
    C6_EXTRA_STACK_CHANCE,
    C6_INITIAL_STACKS,
    C6_NAME,
    ICEWHIRL_HITMARKS,
    LIGHTFALL_HITMARK,
    LIGHTFALL_MAX_STACKS,
    LIGHTFALL_PARAMS,
    LIGHTFALL_TERM,
    LIGHTFALL_TRIGGER_FRAME,
    PLUNGE_COLLISION_FRAME,
    PLUNGE_PARAMS,
    SKILL_HOLD_EXTRA_PARTICLE_CHANCE,
    SKILL_HOLD_PARTICLE_GATE_FRAMES,
    SKILL_PRESS_COOLDOWN_FRAMES,
    SKILL_PRESS_EXTRA_PARTICLE_CHANCE,
    SKILL_PRESS_PARTICLE_GATE_FRAMES,
)
from .mechanics import (
    EXPIRY_KEYS,
    ID,
    LIGHTFALL_STACK_KEYS,
    expire_in_place,
    plunge_collision_enabled,
    record_rule,
)
from .models import EulaHitInputs

ACTION_PARAMS = {
    'low_plunge': PLUNGE_PARAMS,
    'high_plunge': PLUNGE_PARAMS,
    'lightfall_sword': LIGHTFALL_PARAMS,
}
TALENT_CATEGORIES = {
    'icewhirl_brand': 'skill',
    'shattered_lightfall_sword': 'burst',
    'lightfall_sword': 'burst',
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, 'key', '') or (act.source.key if getattr(act, 'source', None) else '')


def battle_adapter() -> BattleAdapter:
    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def trigger_lightfall(ctx, *, reason: str) -> None:
        state = ctx.state
        if state is None or not state.lightfall_active:
            return
        ctx.version('lightfall')
        stacks = min(LIGHTFALL_MAX_STACKS, state.lightfall_stacks)
        burst_level = state.lightfall_level
        state.lightfall_active = False
        state.lightfall_stacks = 0
        state.lightfall_stack_ready = True
        ctx.invalidate_state('eula.lightfall_stack_icd')
        ctx.log('state_expire', key='eula.lightfall', target_id=None, reason=reason, stacks=stacks)
        action = cast_lightfall_sword(stacks=stacks, level=burst_level, level_mode='final')
        ctx.schedule(ctx.frame + LIGHTFALL_HITMARK, lambda a=action: ctx.start_action(a))

    def adjust_timing(ctx, key, previous, timing, origins):
        if key == 'skill_hold' and _cons(ctx) >= 2 and origins.get('cooldown_frames') == 'builtin':
            timing.cooldown_frames = float(SKILL_PRESS_COOLDOWN_FRAMES)
            record_rule('c2', True, f'{C2_NAME}：长按冷却缩短至与点按相同', cooldown_frames=SKILL_PRESS_COOLDOWN_FRAMES)
        elif key in ('low_plunge', 'high_plunge') and plunge_collision_enabled(ctx.action_params):
            if origins.get('hit_frames') == 'builtin':
                plunge_hit = timing.hit_frames[-1]
                timing.hit_frames = [float(PLUNGE_COLLISION_FRAME), plunge_hit]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0, icd_frames=0),
                    1: AttachmentConfig(aura_units=1, icd_frames=0, blunt=True),
                }

    def sample_cast(ctx, execution):
        key = _action_key(execution)
        if key != 'burst':
            return
        if ctx.member.character.ascension >= 4:
            ctx.reset_cooldown('skill')
        start = execution.start
        version = ctx.version('lightfall')
        cons = _cons(ctx)

        def activate_lightfall():
            if not ctx.current('lightfall', version) or ctx.state is None:
                return
            initial = C6_INITIAL_STACKS if cons >= 6 else 0
            ctx.state.lightfall_active = True
            ctx.state.lightfall_stacks = initial
            ctx.state.lightfall_stack_ready = True
            ctx.invalidate_state('eula.lightfall_stack_icd')
            if cons >= 6:
                record_rule('c6', True, f'{C6_NAME}：{LIGHTFALL_TERM}初始获得能量层数', stacks=initial)

        def auto_detonate():
            if not ctx.current('lightfall', version):
                return
            trigger_lightfall(ctx, reason='duration')

        ctx.schedule(start + BURST_WALK_CANCEL_FRAME, activate_lightfall, priority=0)
        ctx.schedule(start + LIGHTFALL_TRIGGER_FRAME, auto_detonate)

    def prepare_hit(ctx, execution, hit_context):
        if execution.actor != ctx.owner or not hit_context.hit:
            return
        state = ctx.state
        if state is None or not state.lightfall_active or ctx.active_id != ctx.owner or not state.lightfall_stack_ready:
            return
        if _cons(ctx) < 6:
            return
        damages = execution.effects.damages
        index = len(damages) - execution.remaining
        if not 0 <= index < len(damages):
            return
        skill = damages[index]
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key not in LIGHTFALL_STACK_KEYS:
            return
        if skill.multiplier <= 0:
            return
        hit_context.character_inputs[ID] = EulaHitInputs(
            c6_extra_stack=ctx.random() < C6_EXTRA_STACK_CHANCE,
        )

    def followup_delay(ctx, followup, ordinal):
        key = followup.skill.source.key if followup.skill.source else ''
        if key == 'icewhirl_brand':
            return ICEWHIRL_HITMARKS[min(ordinal, len(ICEWHIRL_HITMARKS) - 1)]
        if key == 'shattered_lightfall_sword':
            return A1_HITMARK
        return None

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key == 'skill':
            if not ctx.ready('press_particles'):
                return
            ctx.gate('press_particles', SKILL_PRESS_PARTICLE_GATE_FRAMES)
            ctx.particles(2 if ctx.random() < SKILL_PRESS_EXTRA_PARTICLE_CHANCE else 1, 'cryo')
        elif source.key == 'skill_hold':
            if not ctx.ready('hold_particles'):
                return
            ctx.gate('hold_particles', SKILL_HOLD_PARTICLE_GATE_FRAMES)
            ctx.particles(3 if ctx.random() < SKILL_HOLD_EXTRA_PARTICLE_CHANCE else 2, 'cryo')

    def before_switch(ctx):
        if ctx.state is not None and ctx.state.lightfall_active and ctx.active_id == ctx.owner:
            trigger_lightfall(ctx, reason='switch')

    def expire_state(ctx, key, target):
        name = key.removeprefix('eula.')
        if not key.startswith('eula.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=5,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        prepare_hit=prepare_hit,
        followup_delay=followup_delay,
        resolved=resolved,
        before_switch=before_switch,
        expire_state=expire_state,
    )

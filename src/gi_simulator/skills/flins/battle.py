"""菲林斯的时间相关特例：形态动作映射、北国枪阵独立冷却、雷暴云同步、产球、离场与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from .definition import DEFINITION, C1_SPEARSTORM_COOLDOWN, PARTICLE_GATE_FRAMES, C2_DELAY_FRAMES
from .mechanics import EXPIRY_KEYS, burst_middle_count, expire_in_place, leave_field_in_place, symphony_hits

TALENT_CATEGORIES = {
    **{f'flame_normal_attack_{i}': 'normal' for i in range(1, 6)},
    'flame_charged_attack': 'normal', 'skill_spearstorm': 'skill', 'burst_symphony': 'burst',
}


def resolve_action(state, key):
    """幽焰显迹：普攻、重击与战技替换；北国枪阵后六秒内元素爆发替换为雷霆交响。"""
    if state is None:
        return key
    if state.flame:
        if key.startswith('normal_attack') or key == 'charged_attack':
            return 'flame_' + key
        if key == 'skill':
            return 'skill_spearstorm'
    if key == 'burst' and state.symphony_ready:
        return 'burst_symphony'
    return key


def sync(ctx):
    if ctx.state is not None:
        ctx.state.thundercloud = ctx.thundercloud


def adjust_timing(ctx, key, previous, timing, origins):
    """爆发的中间段数与雷霆交响的额外段取决于施放时的满辉与雷暴云。"""
    sync(ctx)
    if key == 'burst' and origins.get('hit_frames') == 'builtin':
        middle = burst_middle_count(ctx.world, ctx.state)
        hits = list(timing.hit_frames)
        timing.hit_frames = [hits[0], *hits[1:1 + middle], hits[-1]]
    elif key == 'burst_symphony' and origins.get('hit_frames') == 'builtin':
        timing.hit_frames = list(timing.hit_frames[:symphony_hits(ctx.world, ctx.state)])


def prepare_inputs(ctx, execution):
    sync(ctx)


def sample_cast(ctx, execution):
    """北国枪阵的冷却不受其他效果（如迅捷之风）影响：直接记录就绪帧。"""
    if getattr(execution.action, 'key', '') != 'skill_spearstorm':
        return
    cons = constellation_level(ctx.member.character, ctx.member.constellation)
    seconds = C1_SPEARSTORM_COOLDOWN if cons >= 1 else DEFINITION.named_parameter('spearstorm_cooldown', 1)
    ctx.cooldown('skill_spearstorm', ctx.frame + round(seconds * 60))


def resolved(ctx, execution, skill):
    """幽焰显迹的普攻命中：2 秒内一次，产生 1 个雷元素微粒（gcsim）。"""
    source = skill.source
    if (source is None or source.character_id != ctx.owner or not source.key.startswith('flame_normal')
            or not ctx.ready('particles')):
        return
    ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
    ctx.particles(1, 'electro')


def before_switch(ctx):
    if ctx.state is not None and ctx.state.flame:
        leave_field_in_place(ctx.world)
        # 离场后不再由原到期任务处理（重新进入时会重新计时）。
        ctx.invalidate_state('flins.flame')
        ctx.invalidate_state('flins.symphony')


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return C2_DELAY_FRAMES if key == 'c2_strike' else None


def expire_state(ctx, key, target):
    name = key.removeprefix('flins.')
    if not key.startswith('flins.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=5, talent_categories=TALENT_CATEGORIES, resolve_action=resolve_action,
                         cooldown_keys={'burst_symphony': 'burst_symphony'}, adjust_timing=adjust_timing,
                         prepare_inputs=prepare_inputs, sample_cast=sample_cast, resolved=resolved,
                         before_switch=before_switch, followup_delay=followup_delay, expire_state=expire_state)

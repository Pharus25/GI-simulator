"""克洛琳德的时间相关特例：夜巡动作映射与帧数、贯夜·契令三段、退场解除夜巡、追加攻击延迟、产球与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import SURGING_DELAY, PARTICLE_GATE_FRAMES, C1_DELAY, C6_DELAY
from .mechanics import (EXPIRY_KEYS, FULL_HITS, IMPALES, SWIFT_HUNT, SWIFT_PREFIX, bond_ratio, expire_in_place,
                        record_rule)

VIGIL_KEYS = {'skill': 'impale'}
PARTICLE_KEYS = frozenset({*SWIFT_HUNT, *IMPALES, 'c1_shade'})
# 贯夜·契令在第 11 帧命中（gcsim），六命明烛之影在施放后 37 帧：从命中起再 26 帧。
IMPALE_HIT = 11


def resolve_action(state, key):
    """夜巡中：普攻为驰猎，战技为贯夜（不受战技冷却限制）。"""
    if state is None or not state.vigil:
        return key
    if key.startswith('normal_attack_'):
        return f'{SWIFT_PREFIX}{state.swift_index + 1}'
    return VIGIL_KEYS.get(key, key)


def coordinated_variant(state):
    return 'vigil' if state is not None and state.vigil else None


def adjust_timing(ctx, key, previous, timing, origins):
    """贯夜·契令为同帧三段；夜巡中施放的残光将终衔接普攻 / 战技早 1 帧（gcsim）。"""
    if key == 'impale' and origins.get('hit_frames') == 'builtin' and bond_ratio(ctx.world) >= 1:
        timing.hit_frames = [timing.hit_frames[0]] * FULL_HITS
    if key == 'burst' and ctx.state is not None and ctx.state.vigil:
        for name in ('normal', 'skill'):
            if origins.get(f'transition_frames.{name}', 'builtin') == 'builtin':
                timing.transition_frames[name] = timing.duration_frames - 1


def before_switch(ctx):
    if ctx.state is not None and ctx.state.vigil and ctx.active_id == ctx.owner:
        ctx.state.vigil, ctx.state.swift_index = False, 0
        ctx.invalidate_state('clorinde.vigil')
        record_rule('vigil_end', True, '退场：夜巡解除')


def resolved(ctx, execution, skill):
    """驰猎、贯夜与夜巡之影每次命中产 1 个雷元素微粒，2 秒一次（gcsim）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key not in PARTICLE_KEYS:
        return
    if ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(1, 'electro')


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return {'surging_blade': SURGING_DELAY, 'c1_shade': C1_DELAY, 'c6_glimbright': C6_DELAY - IMPALE_HIT}.get(key)


def expire_state(ctx, key, target):
    name = key.removeprefix('clorinde.')
    if not key.startswith('clorinde.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    if name == 'vigil':
        ctx.state.swift_index = 0
    return True


def battle_adapter():
    return BattleAdapter(normal_count=5, resolve_action=resolve_action,
                         coordinated_variant=coordinated_variant, adjust_timing=adjust_timing,
                         before_switch=before_switch, resolved=resolved, followup_delay=followup_delay,
                         expire_state=expire_state,
                         talent_categories={**{f'{SWIFT_PREFIX}{i}': 'normal' for i in (1, 2, 3)}, 'impale': 'skill'})

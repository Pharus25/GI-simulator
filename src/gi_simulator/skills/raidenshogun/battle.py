"""雷电将军的时间相关特例：梦想一心动作映射与离场、协同攻击延迟与产球、突破一、六命冷却与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import A1_INTERVAL, C6_REDUCTION, EYE_DELAY_FRAMES, PARTICLE_GATE_FRAMES, PARTICLE_CHANCE
from .mechanics import EXPIRY_KEYS, ISSHIN, end_isshin, expire_in_place, particles_resolve

TALENT_CATEGORIES = {key: 'burst' for key in ISSHIN}


def resolve_action(state, key):
    if state is not None and state.isshin and f'isshin_{key}' in ISSHIN:
        return f'isshin_{key}'
    return key


def resolved(ctx, execution, skill):
    """协同攻击命中：0.8 秒内一次，50% 概率 1 个雷元素微粒（gcsim）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key != 'eye_strike' or not ctx.ready('particles'):
        return
    ctx.gate('particles', PARTICLE_GATE_FRAMES)
    if ctx.random() < PARTICLE_CHANCE:
        ctx.particles(1, 'electro')


def after_hit(ctx, execution):
    state = ctx.state
    if state is None or not state.c6_pending:
        return
    state.c6_pending = False
    for member in ctx.world.party:
        if member.character.id != ctx.owner:
            ctx.reduce_cooldown('burst', C6_REDUCTION * 60, member=member.character.id)


def on_particles(ctx, count, element):
    if ctx.ready('a1') and particles_resolve(ctx.world):
        ctx.gate('a1', A1_INTERVAL * 60)


def finish_isshin(ctx):
    effects = end_isshin(ctx.world)
    if effects.applied_effects:
        ctx.run_effects(effects, '誓奉常道')


def before_switch(ctx):
    if ctx.state is not None and ctx.state.isshin:
        finish_isshin(ctx)
        ctx.invalidate_state('raidenshogun.isshin')


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return EYE_DELAY_FRAMES if key == 'eye_strike' else None


def expire_state(ctx, key, target):
    name = key.removeprefix('raidenshogun.')
    if not key.startswith('raidenshogun.'):
        return False
    if name == 'isshin':
        finish_isshin(ctx)
        return True
    if name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=5, talent_categories=TALENT_CATEGORIES, resolve_action=resolve_action,
                         resolved=resolved, after_hit=after_hit, on_particles=on_particles,
                         before_switch=before_switch, followup_delay=followup_delay, expire_state=expire_state)

"""雷电将军的时间相关特例：梦想一心动作映射与离场、协同攻击延迟与产球、突破一、六命冷却与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import A1_INTERVAL, C6_REDUCTION, EYE_DELAY_FRAMES, EYE_START_FRAMES, PARTICLE_GATE_FRAMES, PARTICLE_CHANCE
from .mechanics import EXPIRY_KEYS, ISSHIN, MAX_RESOLVE, end_isshin, expire_in_place, particles_resolve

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
    ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
    if ctx.random() < PARTICLE_CHANCE:
        ctx.particles(1, 'electro')


def prepare_hit(ctx, execution, hit_context):
    """gcsim 在梦想一刀命中时（施放后第 98 帧）才结算愿力：施放到命中之间积攒的愿力（如突破一拾取微粒）并入本次消耗。"""
    state = ctx.state
    if (state is None or execution.actor != ctx.owner or execution.background
            or getattr(execution.action, 'key', '') != 'burst' or not state.isshin or not state.resolve):
        return
    state.consumed, state.resolve = min(MAX_RESOLVE, state.consumed + state.resolve), 0.0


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
        ctx.gate('a1', A1_INTERVAL * 60, inclusive=False)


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


def was_active(ctx):
    """施放前的恶曜之眼是否仍在（生效时用门控记录其结束帧）。"""
    return not ctx.ready('eye_end')


def state_event(ctx, event):
    """恶曜之眼在施放后第 66 帧才生效（gcsim；已存在的眼在此期间继续生效）；结束时间由状态事件的持续时间决定。"""
    if event.key != 'raidenshogun.eye' or event.operation != 'refresh' or ctx.state is None:
        return False
    version = ctx.version('eye_start')
    if not was_active(ctx):
        ctx.state.eye_active = False

    end = ctx.frame + round(event.duration * 60)

    def activate():
        if ctx.current('eye_start', version):
            ctx.state.eye_active = True
            ctx.gate('eye_end', end - ctx.frame, inclusive=False)
    ctx.schedule(ctx.frame + EYE_START_FRAMES, activate)
    return False


def battle_adapter():
    return BattleAdapter(normal_count=5, talent_categories=TALENT_CATEGORIES, resolve_action=resolve_action,
                         resolved=resolved, prepare_hit=prepare_hit, after_hit=after_hit, on_particles=on_particles, state_event=state_event,
                         before_switch=before_switch, followup_delay=followup_delay, expire_state=expire_state)

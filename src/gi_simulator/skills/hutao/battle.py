"""胡桃的时间相关特例：彼岸蝶舞形态帧、产球、血梅香计时、退场与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import BLOSSOM_INTERVAL, PARTICLE_GATE_FRAMES, PARTICLE_TRIPLE_CHANCE
from .mechanics import EXPIRY_KEYS, end_paramita, expire_in_place

PARAMITA_TIMINGS = ('normal_attack_5', 'normal_attack_6', 'charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge')


def timing_key(state, key):
    """彼岸蝶舞期间五段、六段、重击与下落使用不同的帧（gcsim）。"""
    if state is not None and state.paramita and key in PARAMITA_TIMINGS:
        return f'paramita_{key}'
    return key


def start_blossom(ctx):
    """血梅香首次施加后每 240 帧伤害一次，直到其持续时间结束；刷新不重置计时（gcsim）。"""
    state = ctx.state
    if not state.blossom or state.blossom_ticking:
        return
    state.blossom_ticking = True
    version = ctx.version('blossom')

    def tick():
        if not ctx.current('blossom', version) or not ctx.state.blossom:
            return
        ctx.start_action('blood_blossom')
        ctx.schedule(ctx.frame + BLOSSOM_INTERVAL, tick)
    ctx.schedule(ctx.frame + BLOSSOM_INTERVAL, tick)


def resolved(ctx, execution, skill):
    source = skill.source
    if source is None or source.character_id != ctx.owner:
        return
    if source.key == 'charged_attack' or source.key in ('burst', 'burst_low_hp'):
        start_blossom(ctx)
    # 彼岸蝶舞期间普攻、重击命中：5 秒内一次，2 个火元素微粒（50% 为 3 个）。
    if ctx.state.paramita and skill.damage_type in ('normal', 'charged') and ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(3 if ctx.random() < PARTICLE_TRIPLE_CHANCE else 2, 'pyro')


def finish_paramita(ctx):
    effects = end_paramita(ctx.world)
    if effects.applied_effects:
        ctx.run_effects(effects, '蝶隐之时')


def before_switch(ctx):
    if ctx.state is not None and ctx.state.paramita and ctx.active_id == ctx.owner:
        finish_paramita(ctx)
        ctx.invalidate_state('hutao.paramita')


def expire_state(ctx, key, target):
    name = key.removeprefix('hutao.')
    if not key.startswith('hutao.'):
        return False
    if name == 'paramita':
        finish_paramita(ctx)
        return True
    if name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def on_enemy_defeat(ctx, killer):
    """四命：附近敌人被击败时，除胡桃外的队友暴击率 +12%，持续 15 秒。"""
    from gi_simulator.models.actions import AppliedEffect
    from gi_simulator.models.buffs import Buff
    from gi_simulator.models.constellations import constellation_level
    if constellation_level(ctx.member.character, ctx.member.constellation) < 4:
        return
    for index, member in enumerate(ctx.world.party):
        if member.character.id == ctx.owner:
            continue
        ctx.add_effect(AppliedEffect(effect_id='hutao.c4', source_id=ctx.owner, target='member',
                                     target_index=index, duration=15,
                                     buff=Buff(name='胡桃·安神秘法', crit_rate=12)))


def battle_adapter():
    return BattleAdapter(normal_count=6, timing_key=timing_key, resolved=resolved, before_switch=before_switch,
                         expire_state=expire_state, on_enemy_defeat=on_enemy_defeat)

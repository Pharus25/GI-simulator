"""神里绫华的时间相关特例：冲刺即霰步、二命追加命中、爆发跳数、战技产球、一命冷却与状态到期。"""
from enka.enums.gi import Element
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from .definition import BURST_CUTS, C1_CHANCE, C1_COOLDOWN_REDUCTION, C1_ICD, C2_EXTRA_FROSTFLAKES, C6_INTERVAL
from .mechanics import EXPIRY_KEYS, expire_in_place, record_rule

# gcsim：冰华命中时产生 4 或 5 个（各 50%）冰元素微粒，0.3 秒内只产一次。
PARTICLE_COUNTS = (4, 5)
PARTICLE_GATE_FRAMES = 18


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def resolve_action(state, key):
    """神里绫华的冲刺是替代冲刺「霰步」。"""
    return 'senho' if key == 'dash' else key


def adjust_timing(ctx, key, previous, timing, origins):
    if key in ('frostflake_cut', 'frostflake_bloom') and _cons(ctx) >= 2 and origins.get('hit_frames') == 'builtin':
        timing.hit_frames = timing.hit_frames * (1 + C2_EXTRA_FROSTFLAKES)


def configure_period(ctx, execution, effect, period):
    if period.count is None:
        if effect.effect_id == 'ayaka.frostflake_cut':
            period.count = BURST_CUTS
        elif effect.effect_id == 'ayaka.frostflake_bloom':
            period.count = 1


def resolved(ctx, execution, skill):
    source = skill.source
    if source is None or source.character_id != ctx.owner:
        return
    if source.key == 'skill' and ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(PARTICLE_COUNTS[ctx.random() >= 0.5], 'cryo')
    if (_cons(ctx) >= 1 and skill.damage_type in ('normal', 'charged') and skill.element == Element.CRYO
            and ctx.ready('c1')):
        # gcsim：先判定几率，成功后才进入零点一秒的冷却。
        if ctx.random() < C1_CHANCE:
            ctx.reduce_cooldown('skill', round(C1_COOLDOWN_REDUCTION * 60))
            ctx.gate('c1', round(C1_ICD * 60), inclusive=True)
            record_rule('c1', True, '冰元素普攻或重击使冰华冷却缩减', frames=round(C1_COOLDOWN_REDUCTION * 60))


def expire_state(ctx, key, target):
    name = key.removeprefix('ayaka.')
    if not key.startswith('ayaka.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    if name == 'c6_clear':
        frame = ctx.frame + C6_INTERVAL * 60
        ctx.schedule(frame, lambda: expire_in_place(ctx.world, 'c6_ready'))
    return True


def battle_adapter():
    return BattleAdapter(normal_count=5, resolve_action=resolve_action, adjust_timing=adjust_timing,
                         configure_period=configure_period, resolved=resolved, expire_state=expire_state,
                         talent_categories={'senho': 'normal'})

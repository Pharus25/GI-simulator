"""刻晴的时间相关特例：雷楔存在时的战技再次施放与重击雷暴连斩、一命命中帧与附着、产球、二命微粒与状态到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .definition import (C1_START_HITMARK, SKILL_RECAST_HITMARK, SKILL_PARTICLE_GATE_FRAMES,
                         SKILL_TRIPLE_PARTICLE_CHANCE, C2_PARTICLE_CHANCE, C2_COOLDOWN_FRAMES)
from .mechanics import EXPIRY_KEYS, expire_in_place, record_rule

PARTICLE_COMPONENTS = ('skill_slash', 'skill_thunderclap')


def resolve_action(state, key):
    """雷楔存在期间，``skill`` 解析为再次施放（不受战技冷却限制，gcsim 同）。"""
    if key == 'skill' and state is not None and state.stiletto:
        return 'skill_recast'
    return key


def timing_key(state, key):
    """雷楔存在期间，重击附带两段雷暴连斩。"""
    if key == 'charged_attack' and state is not None and state.stiletto:
        return 'charged_attack_thunderclap'
    return key


def adjust_timing(ctx, key, previous, timing, origins):
    """一命：再次施放星斗归位在第 3 帧与第 16 帧先结算两段 1U 一命伤害，再在第 16 帧结算 2U 斩击（共用技能附着冷却）。"""
    if (key == 'skill_recast' and constellation_level(ctx.member.character, ctx.member.constellation) >= 1
            and origins.get('hit_frames') == 'builtin'):
        timing.hit_frames = [float(C1_START_HITMARK), float(SKILL_RECAST_HITMARK), float(SKILL_RECAST_HITMARK)]
        timing.hit_applications = {
            0: AttachmentConfig(aura_units=1.0, icd_group='keqing.skill_art'),
            1: AttachmentConfig(aura_units=1.0, icd_group='keqing.skill_art'),
            2: AttachmentConfig(aura_units=2.0, icd_group='keqing.skill_art'),
        }


def roll_hit(ctx, execution, skill, hit_context):
    """二命：刻晴在场时，普通攻击或重击命中受雷元素影响的敌人，50% 几率产 1 个雷元素微粒（触发成功时进 5 秒冷却）。"""
    source = skill.source
    if (source is None or source.character_id != ctx.owner
            or skill.damage_type not in ('normal', 'charged')
            or constellation_level(ctx.member.character, ctx.member.constellation) < 2
            or ctx.active_id != ctx.owner
            or 'electro' not in (hit_context.auras_after_hit or ())
            or not ctx.ready('c2')):
        return
    if ctx.random() < C2_PARTICLE_CHANCE:
        ctx.gate('c2', C2_COOLDOWN_FRAMES, inclusive=True)
        ctx.particles(1, 'electro')
        record_rule('c2', True, '普通攻击或重击命中受雷元素影响的敌人，产生 1 个雷元素微粒')


def resolved(ctx, execution, skill):
    """星斗归位斩击或雷暴连斩命中：产 2 个雷元素微粒，50% 几率 3 个（0.6 秒一次，gcsim 同）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key not in PARTICLE_COMPONENTS:
        return
    if ctx.ready('particles'):
        ctx.gate('particles', SKILL_PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(3 if ctx.random() < SKILL_TRIPLE_PARTICLE_CHANCE else 2, 'electro')


def expire_state(ctx, key, target):
    name = key.removeprefix('keqing.')
    if not key.startswith('keqing.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=5, resolve_action=resolve_action, timing_key=timing_key,
                         cooldown_keys={'skill_recast': 'skill_recast'},
                         talent_categories={'skill_recast': 'skill'},
                         adjust_timing=adjust_timing, roll_hit=roll_hit, resolved=resolved,
                         expire_state=expire_state)

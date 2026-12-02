"""优菈：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION, LIGHTFALL_MAX_STACKS

NORMAL_KEYS = {
    1: ('normal_attack_1',),
    2: ('normal_attack_2',),
    3: ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
    4: ('normal_attack_4',),
    5: ('normal_attack_5_hit_1', 'normal_attack_5_hit_2'),
}
PLUNGE_KEYS = {'collision': 'plunge_collision', 'low': 'low_plunge', 'high': 'high_plunge'}


def normal_attack(step: int, *, level: int | None = None, level_mode: LevelMode = 'base') -> list[Skill]:
    if step not in NORMAL_KEYS:
        raise ValueError(f'Eula normal attack has steps 1 to 5, got {step!r}')
    return [DEFINITION.damage(key, level, level_mode) for key in NORMAL_KEYS[step]]


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·宗室 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·宗室 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·宗室 · 三段伤害 [第一击]"""
    return DEFINITION.damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·宗室 · 三段伤害 [第二击]"""
    return DEFINITION.damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·宗室 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def normal_attack_5_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·宗室 · 五段伤害 [第一击]"""
    return DEFINITION.damage('normal_attack_5_hit_1', level, level_mode)


def normal_attack_5_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·宗室 · 五段伤害 [第二击]"""
    return DEFINITION.damage('normal_attack_5_hit_2', level, level_mode)


def charged_spin(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·宗室 · 重击循环伤害"""
    return DEFINITION.damage('charged_spin', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·宗室 · 重击终结伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_attack(kind: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    if kind not in PLUNGE_KEYS:
        raise ValueError(f'Plunge attack kind must be collision, low or high, got {kind!r}')
    return DEFINITION.damage(PLUNGE_KEYS[kind], level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·宗室 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·宗室 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·宗室 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """冰潮的涡旋 · 点按伤害"""
    return DEFINITION.damage('skill', level, level_mode)


def skill_hold(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """冰潮的涡旋 · 长按伤害"""
    return DEFINITION.damage('skill_hold', level, level_mode)


def icewhirl_brand(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """冰潮的涡旋 · 冰涡之剑伤害"""
    return DEFINITION.damage('icewhirl_brand', level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """凝浪之光剑 · 技能伤害"""
    return DEFINITION.damage('burst', level, level_mode)


def lightfall_sword(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """凝浪之光剑 · 光降之剑基础伤害"""
    return DEFINITION.damage('lightfall_sword', level, level_mode)


def shattered_lightfall_sword(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """潮卷冰削 · 残缺光降之剑（光降之剑基础伤害 50%）"""
    return DEFINITION.damage('shattered_lightfall_sword', level, level_mode)


def cast_normal_attack(step: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    if step not in NORMAL_KEYS:
        raise ValueError(f'Eula normal attack has steps 1 to 5, got {step!r}')
    return DEFINITION.action(f'normal_attack_{step}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('charged_attack', level, level_mode)


def cast_charged_spin(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('charged_spin', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base', collision: int = 0) -> SkillAction:
    action = DEFINITION.action('low_plunge', level, level_mode)
    return action.model_copy(update={'params': {'collision': collision}}) if collision else action


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base', collision: int = 0) -> SkillAction:
    action = DEFINITION.action('high_plunge', level, level_mode)
    return action.model_copy(update={'params': {'collision': collision}}) if collision else action


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_hold', level, level_mode)


def cast_icewhirl_brand(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('icewhirl_brand', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_lightfall_sword(
    *, stacks: int | None = None, level: int = 10, level_mode: LevelMode = 'base',
) -> SkillAction:
    """引爆光降之剑；未指定 ``stacks`` 时使用当前积蓄层数并结束充能状态。"""
    action = DEFINITION.action('lightfall_sword', level, level_mode)
    if stacks is None:
        return action
    if type(stacks) is not int or not 0 <= stacks <= LIGHTFALL_MAX_STACKS:
        raise ValueError(f'Eula lightfall stacks must be an integer from 0 to {LIGHTFALL_MAX_STACKS}, got {stacks!r}')
    return action.model_copy(update={'params': {'stacks': stacks}})


def cast_shattered_lightfall_sword(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('shattered_lightfall_sword', level, level_mode)

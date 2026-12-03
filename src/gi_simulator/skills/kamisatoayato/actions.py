"""神里绫人：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION

NORMAL_KEYS = {
    1: ('normal_attack_1',),
    2: ('normal_attack_2',),
    3: ('normal_attack_3',),
    4: ('normal_attack_4_hit_1', 'normal_attack_4_hit_2'),
    5: ('normal_attack_5',),
}
SHUNSUIKEN_STEPS = {
    1: 'shunsuiken_1',
    2: 'shunsuiken_2',
    3: 'shunsuiken_3',
}


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神里流·转 · 一段伤害。"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神里流·转 · 二段伤害。"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神里流·转 · 三段伤害。"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神里流·转 · 四段伤害第一击。"""
    return DEFINITION.damage('normal_attack_4_hit_1', level, level_mode)


def normal_attack_4_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神里流·转 · 四段伤害第二击。"""
    return DEFINITION.damage('normal_attack_4_hit_2', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神里流·转 · 五段伤害。"""
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def normal_attack(step: int, *, level: int | None = None, level_mode: LevelMode = 'base') -> list[Skill]:
    """返回指定段数的普通攻击全部伤害段。"""
    if step not in NORMAL_KEYS:
        raise ValueError(f'Normal attack step must be 1..5, got {step!r}')
    return [DEFINITION.damage(key, level, level_mode) for key in NORMAL_KEYS[step]]


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神里流·转 · 重击伤害。"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神里流·转 · 下坠期间伤害。"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神里流·转 · 低空坠地冲击伤害。"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神里流·转 · 高空坠地冲击伤害。"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def shunsuiken(step: int, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神里流·镜花 · 指定段数瞬水剑伤害（1～3）。"""
    if step not in SHUNSUIKEN_STEPS:
        raise ValueError(f'Shunsuiken step must be 1..3, got {step!r}')
    return DEFINITION.damage(SHUNSUIKEN_STEPS[step], level, level_mode)


def water_illusion(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神里流·镜花 · 水影伤害。"""
    return DEFINITION.damage('water_illusion', level, level_mode)


def bloomwater_blade(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神里流·水囿 · 水花剑伤害。"""
    return DEFINITION.damage('bloomwater_blade', level, level_mode)


def c6_shunsuiken(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """六命「滥觞无底」额外瞬水剑伤害（450% 攻击力，不吃浪闪）。"""
    return DEFINITION.damage('c6_shunsuiken', level, level_mode)


def cast_normal_attack(step: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    if step not in NORMAL_KEYS:
        raise ValueError(f'Normal attack step must be 1..5, got {step!r}')
    return DEFINITION.action(f'normal_attack_{step}', level, level_mode)


def cast_shunsuiken(step: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    if step not in SHUNSUIKEN_STEPS:
        raise ValueError(f'Shunsuiken step must be 1..3, got {step!r}')
    return DEFINITION.action(f'shunsuiken_normal_attack_{step}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base', collision: int = 0) -> SkillAction:
    action = DEFINITION.action('low_plunge', level, level_mode)
    return action.model_copy(update={'params': {'collision': collision}}) if collision else action


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base', collision: int = 0) -> SkillAction:
    action = DEFINITION.action('high_plunge', level, level_mode)
    return action.model_copy(update={'params': {'collision': collision}}) if collision else action


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', illusion_delay: int | None = None) -> SkillAction:
    action = DEFINITION.action('skill', level, level_mode)
    return action.model_copy(update={'params': {'illusion_delay': illusion_delay}}) if illusion_delay is not None else action


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_bloomwater_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('bloomwater_tick', level, level_mode)

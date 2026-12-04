"""林尼：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import C6_DAMAGE_RATIO, C6_TERM, DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迫牌易位式 · 一段伤害。"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迫牌易位式 · 二段伤害。"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迫牌易位式 · 三段第一击伤害。"""
    return DEFINITION.damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迫牌易位式 · 三段第二击伤害。"""
    return DEFINITION.damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迫牌易位式 · 四段伤害。"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迫牌易位式 · 下坠期间伤害。"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迫牌易位式 · 低空坠地冲击伤害。"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迫牌易位式 · 高空坠地冲击伤害。"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def aimed_shot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迫牌易位式 · 瞄准射击（物理）。"""
    return DEFINITION.damage('aimed_shot', level, level_mode)


def charged_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迫牌易位式 · 一段蓄力瞄准射击（火元素）。"""
    return DEFINITION.damage('charged_attack_1', level, level_mode)


def prop_arrow(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迫牌易位式 · 隐具魔术箭伤害。"""
    return DEFINITION.damage('prop_arrow', level, level_mode)


def pyrotechnic_strike(*, level: int | None = None, level_mode: LevelMode = 'base',
                       a1_bonus: float = 0.0, name_suffix: str = '') -> Skill:
    """迫牌易位式 · 礼花术弹伤害（突破一加成在 before_hit 结算）。"""
    skill = DEFINITION.damage('pyrotechnic_strike', level, level_mode)
    if name_suffix:
        return skill.model_copy(update={'name': f'{skill.name}{name_suffix}'})
    return skill


def pyrotechnic_strike_reprised(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """六命「违心的笑」· 礼花术弹·重奏（80% 倍率在 before_hit 结算）。"""
    skill = DEFINITION.damage('pyrotechnic_strike', level, level_mode)
    return skill.model_copy(update={'name': C6_TERM})


def spiritbreath_thorn(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """始基力：芒性 · 灵息之刺伤害。"""
    return DEFINITION.damage('spiritbreath_thorn', level, level_mode)


def skill_hit(*, level: int | None = None, level_mode: LevelMode = 'base', stacks: int = 0) -> Skill:
    """眩惑光戏法 · 技能伤害（隐具余数加成在 before_hit 结算）。"""
    return DEFINITION.damage('skill', level, level_mode)


def burst_hit(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """大魔术·灵迹巡游 · 怪笑帽帽猫技能伤害。"""
    return DEFINITION.damage('burst', level, level_mode)


def explosive_firework(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """大魔术·灵迹巡游 · 引爆礼花伤害。"""
    return DEFINITION.damage('explosive_firework', level, level_mode)


def cast_charged_attack(*, hold: int = 2, travel: int = 10, c6_travel: int = 10,
                        pyrotechnic_travel: int = 36, weakspot: int = 0,
                        level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('charged_attack', level, level_mode).model_copy(update={
        'params': {'hold': hold, 'travel': travel, 'c6_travel': c6_travel,
                   'pyrotechnic_travel': pyrotechnic_travel, 'weakspot': weakspot},
    })


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)

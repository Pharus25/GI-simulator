"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (
    A1_INTERVAL,
    A1_MAX_STACKS,
    A1_STEP_BONUS,
    A4_DURATION,
    A4_MAX_STACKS,
    A4_STACK_BONUS,
    BURST_COOLDOWN,
    BURST_DURATION,
    C2_OFF_FIELD_ER,
    C4_DEF_BONUS,
    C4_HP_THRESHOLD,
    C6_DURATION,
    C6_MIN_TARGETS,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    SKILL_CHARGES,
    SKILL_COOLDOWN,
    TALENT_NAMES,
    TERMS,
)


def _constant(values, name, expected):
    if len(set(values)) != 1:
        raise ValueError(f'xiao {name} now varies by talent level; review mechanics')
    if values[0] != expected:
        raise ValueError(f'xiao {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'xiao {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['xiao']
    validate_skill_arrays({
        f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3')
        for k, v in values[c].items()
    })
    _constant(values['combat2']['param2'], 'skill cooldown', SKILL_COOLDOWN)
    _constant(values['combat3']['param3'], 'burst duration', BURST_DURATION)
    _constant(values['combat3']['param4'], 'burst cooldown', BURST_COOLDOWN)
    _constant(values['combat3']['param5'], 'burst energy', ENERGY_MAX)
    validate_character_names('xiao', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/xiao.json', directory)
    _mentions(talents, 'combat2', ('风元素伤害', f'初始拥有{SKILL_CHARGES}次可使用次数'))
    _mentions(talents, 'combat3', ('夜叉傩面', '转为风元素伤害', '无法被附魔覆盖', '持续损失生命值', '退场时解除'))
    _mentions(talents, 'passive1', (
        '靖妖傩舞', f'提高{A1_STEP_BONUS}%', f'每经过{A1_INTERVAL}秒',
        f'至多获得{A1_STEP_BONUS * A1_MAX_STACKS}%',
    ))
    _mentions(talents, 'passive2', (
        '风轮两立', f'{A4_DURATION}秒', f'提高{A4_STACK_BONUS}%',
        f'最多叠加{A4_MAX_STACKS}次', '刷新持续时间',
    ))
    cons = read_json('ChineseSimplified/constellations/xiao.json', directory)
    _mentions(cons, 'c1', ('风轮两立', '增加1次'))
    _mentions(cons, 'c2', ('处于队伍后台时', f'元素充能效率提高{C2_OFF_FIELD_ER}%'))
    _mentions(cons, 'c4', (f'生命值低于{C4_HP_THRESHOLD}%', f'{C4_DEF_BONUS}%防御力提升'))
    _mentions(cons, 'c6', (
        '靖妖傩舞', f'下落攻击命中至少{C6_MIN_TARGETS}个敌人',
        '立刻获得1次可使用次数', f'{int(C6_DURATION)}秒', '无视冷却时间',
    ))

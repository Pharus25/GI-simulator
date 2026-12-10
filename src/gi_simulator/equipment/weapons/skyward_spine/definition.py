"""天空之脊：身份、参数语义与机制索引。"""
SOURCE = 'weapon:skywardspine'
KEY = 'skywardspine'
IDENTITY = 13502
BLADE_NAME = '真空刃'
COOLDOWN_SECONDS = 2
ICD_KEY = f'{KEY}.icd'

PARAMETER_SEMANTICS = ('crit_rate', 'attack_speed', 'proc_chance', 'proc_multiplier')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MECHANICS = 'gi_simulator.equipment.weapons.skyward_spine.mechanics'
_BATTLE = 'gi_simulator.equipment.weapons.skyward_spine.battle'
MECHANISMS = (
    {
        'id': f'{SOURCE}.crit',
        'name': '斫断黑翼的利齿·暴击率',
        'phase': 'buffs',
        'condition': '常驻',
        'effect': '暴击率按精炼提升',
        'implementation': f'{_MECHANICS}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.attack_speed',
        'name': '斫断黑翼的利齿·攻速',
        'phase': 'battle',
        'condition': '按帧战斗常驻',
        'effect': '普通攻击速度按精炼提升 12%',
        'implementation': f'{_BATTLE}:attack_speed',
    },
    {
        'id': f'{SOURCE}.vacuum_blade',
        'name': BLADE_NAME,
        'phase': 'battle',
        'condition': '装备者在场时普通攻击或重击命中敌人，50% 概率触发，每 2 秒至多一次',
        'effect': '一帧后在小范围内造成额外攻击力比例物理伤害',
        'implementation': f'{_BATTLE}:resolved',
    },
)

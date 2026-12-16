"""一、二星武器：没有副属性和被动，只提供随等级成长的基础攻击力。"""


def mechanisms(key):
    """机制索引：唯一一条说明基础攻击力由通用武器面板提供。"""
    return ({
        'id': f'weapon:{key}.base_attack',
        'name': '基础攻击力',
        'phase': 'collect',
        'condition': '装备即生效',
        'effect': '只提供基础攻击力；一、二星武器没有副属性和被动，最高 70 级（突破 4 阶），不能精炼',
        'implementation': 'gi_simulator.equipment.weapons.builds:weapon_stats',
    },)

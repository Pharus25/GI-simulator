"""镇山之钉：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:mountainbracingbolt'
KEY = 'mountainbracingbolt'
IDENTITY = 13430

PASSIVE_NAME = '越峰之望'
# 上游 r1～r5 values（百分点）：常驻元素战技伤害提升、其他角色施放元素战技后额外提升。
# 攀爬消耗的体力降低 15% 不模拟（战斗模拟器无攀爬系统）。
PARAMETER_SEMANTICS = ('skill_damage_bonus', 'other_skill_damage_bonus')
BUFF_DURATION = 8
BUFF_KEY = 'mountainbracingbolt.other_skill'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_IMPL = 'gi_simulator.equipment.weapons.mountain_bracing_bolt.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.skill_bonus',
        'name': PASSIVE_NAME,
        'phase': 'collect',
        'snapshot': 'live',
        'condition': '常驻',
        'effect': '元素战技造成的伤害提升 12%/15%/18%/21%/24%',
        'implementation': f'{_IMPL}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.other_skill',
        'name': PASSIVE_NAME,
        'phase': 'on_party_cast',
        'snapshot': 'live',
        'condition': '队伍中其他角色施放元素战技（施放时装备者处于后台，后续动作不触发）',
        'effect': '装备者的元素战技造成的伤害再提升 12%/15%/18%/21%/24%，持续 8 秒，重复触发刷新',
        'implementation': f'{_IMPL}:on_other_skill_cast',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果到期',
        'phase': 'expiry',
        'condition': '8 秒持续时间结束',
        'effect': '清除其他角色施放战技提供的额外元素战技伤害加成',
        'implementation': f'{_IMPL}:expire_mountain_bracing_bolt',
    },
)

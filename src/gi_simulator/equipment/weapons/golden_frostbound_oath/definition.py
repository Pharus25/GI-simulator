"""霜结的誓金枝：身份、参数语义与机制索引。"""
SOURCE = 'weapon:goldenfrostboundoath'
KEY = 'goldenfrostboundoath'
IDENTITY = 15516

SELF_BUFF_NAME = '霜妖精的报恩'
TEAM_BUFF_NAME = '霜妖精的恶戏'
SELF_DURATION = 6
TEAM_DURATION = 2
CHECK_INTERVAL = 1

SELF_KEY = f'{KEY}.self'
TEAM_KEY = f'{KEY}.team'

# 上游 r1～r5 values：防御力、自身岩伤、自身月结晶、队友岩伤、队友月结晶
PARAMETER_SEMANTICS = (
    'defense_percent',
    'self_geo_bonus',
    'self_lunar_crystallize_bonus',
    'team_geo_bonus',
    'team_lunar_crystallize_bonus',
)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MODULE = 'gi_simulator.equipment.weapons.golden_frostbound_oath.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.defense',
        'name': '与君致意的黎明·防御力',
        'phase': 'buffs',
        'condition': '常驻',
        'effect': '防御力按精炼提升',
        'implementation': f'{_MODULE}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.trigger',
        'name': SELF_BUFF_NAME,
        'phase': 'hit / on_reaction_damage',
        'condition': '装备者的元素战技或月结晶攻击命中敌人（后台亦可，触发本次命中不吃增益）',
        'effect': '获得 6 秒「霜妖精的报恩」：自身岩伤与月结晶反应伤害按精炼提升；若存在月笼则触发队伍效果',
        'implementation': f'{_MODULE}:trigger_on_skill_or_lunar_hit',
    },
    {
        'id': f'{SOURCE}.team',
        'name': TEAM_BUFF_NAME,
        'phase': 'party_buffs',
        'condition': '「霜妖精的报恩」期间存在月笼（每秒检测一次，每次持续 2 秒）',
        'effect': '队伍中其他角色岩伤与月结晶反应伤害按精炼提升',
        'implementation': f'{_MODULE}:party_mischief_buffs',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '6 秒自身持续时间或 2 秒队伍持续时间结束',
        'effect': '清除对应增益状态',
        'implementation': f'{_MODULE}:expire_golden_frostbound_oath',
    },
)

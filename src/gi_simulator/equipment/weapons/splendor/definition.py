"""Equipment identity, parameter semantics, and reviewable rule catalog."""
SOURCE = 'weapon:splendoroftranquilwaters'
KEY = 'splendoroftranquilwaters'
IDENTITY = 11513

def passive_summary(ranks):
    return dict(skill_bonus_per_stack=ranks[0], hp_percent_per_stack=ranks[1])

STACK_DURATION = 6
SKILL_STACK_LIMIT = 3
HP_STACK_LIMIT = 2
TRIGGER_INTERVAL = 0.2  # 两类叠层各自每 0.2 秒至多触发一次
TRIGGER_INTERVAL = 0.2

PARAMETER_SEMANTICS = ('skill_bonus_per_stack', 'hp_percent_per_stack')

MECHANISMS = (
    {
        'id': 'weapon:splendoroftranquilwaters.self_health',
        'name': '自身生命变化',
        'phase': 'health',
        'condition': '自身生命实际变化且显式自身触发门控就绪',
        'effect': '战技增伤叠层至多3层，刷新6秒并消耗门控',
        'implementation': 'gi_simulator.equipment.weapons.splendor.mechanics:stack_health_change_bonuses',
    },
    {
        'id': 'weapon:splendoroftranquilwaters.teammate_health',
        'name': '队友生命变化',
        'phase': 'health',
        'condition': '其他队员生命实际变化且显式队友触发门控就绪',
        'effect': '生命值提升叠层至多2层，刷新6秒并消耗门控',
        'implementation': 'gi_simulator.equipment.weapons.splendor.mechanics:stack_health_change_bonuses',
    },
    {
        'id': 'weapon:splendoroftranquilwaters.stack_bonuses',
        'name': '生命与战技叠层',
        'phase': 'collect',
        'condition': '读取当前两类独立层数',
        'effect': '按精炼与层数提供生命值和战技伤害加成',
        'implementation': 'gi_simulator.equipment.weapons.splendor.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:splendoroftranquilwaters.expiry',
        'name': '叠层到期',
        'phase': 'expiry',
        'condition': '显式指定战技或生命叠层窗口到期',
        'effect': '只清除指定窗口层数并同步生命状态',
        'implementation': 'gi_simulator.equipment.weapons.splendor.mechanics:expire_splendor',
    },
)

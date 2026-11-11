"""Equipment identity, parameter semantics, and reviewable rule catalog."""
SOURCE = 'weapon:azurelight'
KEY = 'azurelight'
IDENTITY = 11517

def passive_summary(ranks):
    return dict(attack_percent=ranks[0], zero_energy_attack_percent=ranks[1], zero_energy_crit_damage=ranks[2], duration=12)

SKILL_WINDOW_DURATION = 12

PARAMETER_SEMANTICS = ('attack_percent', 'zero_energy_attack_percent', 'zero_energy_crit_damage')

MECHANISMS = (
    {
        'id': 'weapon:azurelight.skill_window',
        'name': '战技攻击力窗口',
        'phase': 'cast',
        'condition': '首次施放元素战技，且不是后续动作',
        'effect': '刷新持续12秒的攻击力提升窗口；读取窗口内攻击力加成',
        'implementation': 'gi_simulator.equipment.weapons.azurelight.mechanics:activate_skill_window',
    },
    {
        'id': 'weapon:azurelight.zero_energy',
        'name': '零能量增益',
        'phase': 'collect',
        'condition': '武器窗口已激活且当前能量为零',
        'effect': '追加攻击力与暴击伤害',
        'implementation': 'gi_simulator.equipment.weapons.azurelight.mechanics:collect_passive_buffs',
    },
)

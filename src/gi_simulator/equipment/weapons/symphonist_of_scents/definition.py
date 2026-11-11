"""Equipment identity, parameter semantics, and reviewable rule catalog."""
SOURCE = 'weapon:symphonistofscents'
KEY = 'symphonistofscents'
IDENTITY = 13514

def passive_summary(ranks):
    return dict(attack_percent=ranks[0], off_field_attack_percent=ranks[1], healing_attack_percent=ranks[2], healing_duration=3)

HEALING_BUFF_DURATION = 3

PARAMETER_SEMANTICS = ('attack_percent', 'off_field_attack_percent', 'healing_attack_percent')

MECHANISMS = (
    {
        'id': 'weapon:symphonistofscents.passive_attack',
        'name': '常驻攻击力',
        'phase': 'collect',
        'condition': '始终生效；处于后台时追加攻击力',
        'effect': '按精炼提供攻击力加成',
        'implementation': 'gi_simulator.equipment.weapons.symphonist_of_scents.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:symphonistofscents.healing_echo',
        'name': '治疗回响',
        'phase': 'healing',
        'condition': '本次行动存在至少一个治疗结果',
        'effect': '对施放者与各受治疗目标去重，分别赋予3秒攻击力提升',
        'implementation': 'gi_simulator.equipment.weapons.symphonist_of_scents.mechanics:grant_healing_echo',
    },
)

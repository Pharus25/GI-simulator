"""Equipment identity, parameter semantics, and reviewable rule catalog."""
SOURCE = 'weapon:thrillingtalesofdragonslayers'
KEY = 'thrillingtalesofdragonslayers'
IDENTITY = 14302

def passive_summary(ranks):
    return dict(attack_percent=ranks[0], duration=10, cooldown=20)

BUFF_DURATION = 10
COOLDOWN_DURATION = 20

PARAMETER_SEMANTICS = ('switch_attack_percent',)

MECHANISMS = (
    {
        'id': 'weapon:thrillingtalesofdragonslayers.switch_attack',
        'name': '切人攻击力',
        'phase': 'switch',
        'condition': '装备者退场且显式冷却状态就绪',
        'effect': '为登场角色赋予10秒独占攻击力提升，启动20秒冷却',
        'implementation': 'gi_simulator.equipment.weapons.thrilling_tales.mechanics:grant_switch_attack',
    },
)

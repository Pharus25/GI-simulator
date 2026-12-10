"""赤月之形：身份、参数语义与机制索引。"""
SOURCE = 'weapon:crimsonmoonssemblance'
KEY = 'crimsonmoonssemblance'
IDENTITY = 13512
PASSIVE_NAME = '烬日之影'

# 上游 r1～r5 values（百分点）：r1 为 12% / 24%。
PARAMETER_SEMANTICS = ('bond_damage_bonus', 'high_bond_damage_bonus')

# 描述中的固定数值：重击命中赋予生命值上限 25% 的生命之契，每 14 秒一次；生命之契 ≥ 30% 时追加增伤。
BOND = 25
INTERVAL = 14
THRESHOLD = 30
ICD_KEY = 'crimsonmoonssemblance.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:crimsonmoonssemblance.bond', 'name': f'{PASSIVE_NAME}·生命之契', 'phase': 'hit',
     'condition': '装备者在场时重击命中敌人（14 秒一次）', 'effect': '赋予生命值上限 25% 的生命之契',
     'implementation': 'gi_simulator.equipment.weapons.crimson_moons_semblance.mechanics:grant_bond'},
    {'id': 'weapon:crimsonmoonssemblance.damage', 'name': f'{PASSIVE_NAME}·增伤', 'phase': 'hit',
     'condition': '装备者具有生命之契；生命之契 ≥ 生命值上限的 30%', 'effect': '造成的伤害按精炼提升；达到 30% 时进一步提升',
     'implementation': 'gi_simulator.equipment.weapons.crimson_moons_semblance.mechanics:bond_buffs', 'snapshot': 'live'},
    {'id': 'weapon:crimsonmoonssemblance.expiry', 'name': '触发间隔结束', 'phase': 'expiry',
     'condition': '14 秒间隔结束', 'effect': '重击命中可再次赋予生命之契',
     'implementation': 'gi_simulator.equipment.weapons.crimson_moons_semblance.mechanics:expire_crimson_moon'},
)

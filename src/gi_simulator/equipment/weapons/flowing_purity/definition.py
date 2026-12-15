"""纯水流华：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:flowingpurity'
KEY = 'flowingpurity'
IDENTITY = 14425
PASSIVE_NAME = '未完的杰作'

# 上游 r1～r5 values（百分点）：施放战技全元素增伤 / 每清除 1000 点生命之契全元素增伤 / 清除增伤上限。
PARAMETER_SEMANTICS = ('skill_all_elemental_damage', 'bond_clear_per_1000', 'bond_clear_cap')

BUFF_DURATION = 15
ICD_DURATION = 10
ICD_FRAMES = ICD_DURATION * 60
ICD_KEY = 'flowingpurity.icd'
BOND_PERCENT = 24.0
BOND_UNIT = 1000.0
# 口径差异：本地按「每清除 1000 点」统计从武器赋予起到清零为止的减少总量；
# gcsim 在每次触发时累加 CurrentHPDebt()，仅在契约未清又再施放战技或有其他生命之契来源时不同。


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.skill_eledmg_and_bond',
        'name': PASSIVE_NAME,
        'phase': 'on_cast / expiry',
        'condition': '装备者在场施放元素战技（10 秒内置冷却未生效时）',
        'effect': '获得 8%～16% 全元素伤害加成（不含物理），持续 15 秒，并赋予生命值上限 24% 的生命之契，进入 10 秒冷却',
        'implementation': 'gi_simulator.equipment.weapons.flowing_purity.mechanics:on_skill_cast',
    },
    {
        'id': f'{SOURCE}.bond_clear_eledmg',
        'name': f'{PASSIVE_NAME}·生命之契清除',
        'phase': 'on_health_events',
        'condition': '武器的契约状态仍在，且装备者的生命之契被治疗清除到 0',
        'effect': '按清除总量每 1000 点提供 2%～4% 全元素伤害加成（至多 12%～24%），持续 15 秒，并清除契约状态',
        'implementation': 'gi_simulator.equipment.weapons.flowing_purity.mechanics:on_bond_change',
    },
    {
        'id': f'{SOURCE}.icd',
        'name': '冷却结束',
        'phase': 'expiry',
        'condition': '10 秒（600 帧）内置冷却结束（到期帧仍冷却，下一帧就绪）',
        'effect': '恢复施放元素战技触发增伤与赋予生命之契的资格',
        'implementation': 'gi_simulator.equipment.weapons.flowing_purity.mechanics:expire_in_place',
    },
)

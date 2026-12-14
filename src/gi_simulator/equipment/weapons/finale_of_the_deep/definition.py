"""海渊终曲：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:finaleofthedeep'
KEY = 'finaleofthedeep'
IDENTITY = 11425

PARAMETER_SEMANTICS = ('attack_percent', 'bond_to_attack_percent', 'flat_attack_cap')
PASSIVE_NAME = '最终的崇高'
BUFF_DURATION = 15
ICD_DURATION = 10
BOND_PERCENT = 25.0


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.skill_atk_and_bond',
        'name': PASSIVE_NAME,
        'phase': 'on_cast / expiry',
        'condition': '装备者在场施放元素战技（10 秒限频，后续动作不触发）',
        'effect': '攻击力提升 15 秒，并赋予生命值上限 25% 的生命之契',
        'implementation': 'gi_simulator.equipment.weapons.finale_of_the_deep.mechanics:on_skill_cast',
    },
    {
        'id': f'{SOURCE}.bond_clear_attack',
        'name': f'{PASSIVE_NAME}·生命之契清除',
        'phase': 'on_health_events',
        'condition': '装备者的生命之契清除到 0（累计自上次清零以来的全部减少量）',
        'effect': '按累计清除值的比例提升固定攻击力（有上限），持续 15 秒',
        'implementation': 'gi_simulator.equipment.weapons.finale_of_the_deep.mechanics:on_bond_change',
    },
    {
        'id': f'{SOURCE}.icd',
        'name': '限频结束',
        'phase': 'expiry',
        'condition': '10 秒限频结束',
        'effect': '恢复施放元素战技触发攻击力提升与赋予生命之契的资格',
        'implementation': 'gi_simulator.equipment.weapons.finale_of_the_deep.mechanics:expire_in_place',
    },
)

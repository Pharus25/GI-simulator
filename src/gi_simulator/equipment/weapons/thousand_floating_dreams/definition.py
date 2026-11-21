"""千夜浮梦：身份、参数语义与机制索引。"""
SOURCE = 'weapon:athousandfloatingdreams'
KEY = 'athousandfloatingdreams'
IDENTITY = 14511

# 上游 r1～r5 values：r1 为 32（同元素精通）/ 10%（异元素伤害加成，百分点）/ 40（其他角色精通）。
PARAMETER_SEMANTICS = ('same_element_mastery', 'other_element_bonus', 'party_mastery')
MAX_STACKS = 3


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:athousandfloatingdreams.self', 'name': '同异元素提升', 'phase': 'collect',
     'condition': '按队伍中其他角色与装备者元素是否相同', 'effect': '相同：元素精通提升；不同：装备者元素伤害加成提升（各至多 3 层）',
     'implementation': 'gi_simulator.equipment.weapons.thousand_floating_dreams.mechanics:party_mastery_buffs'},
    {'id': 'weapon:athousandfloatingdreams.party', 'name': '队伍元素精通', 'phase': 'collect',
     'condition': '装备者以外的队伍角色', 'effect': '元素精通提升（多把可叠加）',
     'implementation': 'gi_simulator.equipment.weapons.thousand_floating_dreams.mechanics:party_mastery_buffs'},
)

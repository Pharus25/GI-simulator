"""聊聊棒：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:talkingstick'
KEY = 'talkingstick'
IDENTITY = 12424
PASSIVE_NAME = '「伶牙俐齿」'

# 上游 r1～r5 values（百分点）：r1 为 16%（承受火元素附着后的攻击力）/ 12%（承受水冰雷草附着后的全元素伤害加成）。
PARAMETER_SEMANTICS = ('pyro_attack_percent', 'other_elemental_damage_bonus')
BUFF_DURATION = 15
ICD_DURATION = 12
PYRO_ELEMENTS = frozenset({'pyro'})
OTHER_ELEMENTS = frozenset({'hydro', 'cryo', 'electro', 'dendro'})

ATTACK_WINDOW_KEY = 'talkingstick.attack'
ATTACK_ICD_KEY = 'talkingstick.attack_icd'
ELEMENTAL_WINDOW_KEY = 'talkingstick.elemental'
ELEMENTAL_ICD_KEY = 'talkingstick.elemental_icd'
WINDOW_KEYS = (ATTACK_WINDOW_KEY, ATTACK_ICD_KEY, ELEMENTAL_WINDOW_KEY, ELEMENTAL_ICD_KEY)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


# gcsim 未实现聊聊棒（NoEffect），按本地文本实现。「承受元素附着」取 SelfAuraEvent：按帧战斗由角色对场上角色施加
# 元素时发出（如鼓舞领域每次判定的火元素），敌人攻击附着元素未模拟。
MECHANISMS = (
    {
        'id': f'{SOURCE}.attack',
        'name': f'{PASSIVE_NAME}·火元素',
        'phase': 'on_event / expiry',
        'condition': '装备者承受火元素附着（SelfAuraEvent，按帧战斗只有场上角色会被附着），12 秒至多触发一次',
        'effect': '攻击力提升 16%/20%/24%/28%/32%，持续 15 秒（限频内再次附着不刷新）',
        'implementation': 'gi_simulator.equipment.weapons.talking_stick.mechanics:on_self_aura',
    },
    {
        'id': f'{SOURCE}.elemental',
        'name': f'{PASSIVE_NAME}·水冰雷草元素',
        'phase': 'on_event / expiry',
        'condition': '装备者承受水、冰、雷或草元素附着（四种元素共用一个限频），12 秒至多触发一次',
        'effect': '所有元素伤害加成提升 12%/15%/18%/21%/24%，持续 15 秒（限频内再次附着不刷新）',
        'implementation': 'gi_simulator.equipment.weapons.talking_stick.mechanics:on_self_aura',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '增益或限频结束',
        'phase': 'expiry',
        'condition': '15 秒持续时间或 12 秒限频结束',
        'effect': '结束对应增益，或恢复对应效果的触发资格',
        'implementation': 'gi_simulator.equipment.weapons.talking_stick.mechanics:expire_talking_stick',
    },
)

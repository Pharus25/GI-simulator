"""沙中伟贤的对答：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:dialoguesofthedesertsages'
KEY = 'dialoguesofthedesertsages'
IDENTITY = 13426

PASSIVE_NAME = '均衡的原理'
# 上游 r1～r5 values：r1 为 8（恢复元素能量）。
PARAMETER_SEMANTICS = ('energy_restore',)
ICD_SECONDS = 10
ICD_KEY = 'dialoguesofthedesertsages.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.energy',
        'name': PASSIVE_NAME,
        'phase': 'on_party_healing',
        'condition': '装备者进行治疗（含满血溢出治疗，与 gcsim OnHeal 一致；后台也可触发），10 秒一次',
        'effect': '为装备者恢复 8/10/12/14/16 点元素能量',
        'implementation': 'gi_simulator.equipment.weapons.dialogues_of_the_desert_sages.mechanics:on_healing',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '限频结束',
        'phase': 'expiry',
        'condition': '10 秒限频结束',
        'effect': '恢复可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.dialogues_of_the_desert_sages.mechanics:expire_in_place',
    },
)

"""公义的酬报：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:rightfulreward'
KEY = 'rightfulreward'
IDENTITY = 13425

PASSIVE_NAME = '枪尖一点'
# 上游 r1～r5 values：r1 为 8（恢复能量）。
PARAMETER_SEMANTICS = ('energy_restore',)
ICD_SECONDS = 10
ICD_KEY = 'rightfulreward.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.energy',
        'name': PASSIVE_NAME,
        'phase': 'on_party_healing',
        'condition': '装备者受到治疗（含满血溢出治疗与治疗量为 0 的治疗结算，与 gcsim OnHeal 一致；后台也可触发），10 秒一次',
        'effect': '为装备者恢复 8/10/12/14/16 点元素能量',
        'implementation': 'gi_simulator.equipment.weapons.rightful_reward.mechanics:on_healed',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '限频结束',
        'phase': 'expiry',
        'condition': '10 秒限频结束',
        'effect': '恢复可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.rightful_reward.mechanics:expire_in_place',
    },
)

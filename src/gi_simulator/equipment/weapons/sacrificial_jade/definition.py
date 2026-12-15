"""遗祀玉珑：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:sacrificialjade'
KEY = 'sacrificialjade'
IDENTITY = 14424
PASSIVE_NAME = '碧玉流转'

# 上游 r1～r5 values：r1 为 32%（生命值上限提升，百分点）、40（元素精通提升，点数）。
PARAMETER_SEMANTICS = ('hp_percent', 'elemental_mastery')

OFF_FIELD_SECONDS = 5
OFF_FIELD_FRAMES = OFF_FIELD_SECONDS * 60
ON_FIELD_SECONDS = 10
ON_FIELD_FRAMES = ON_FIELD_SECONDS * 60


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'off_field_seconds': OFF_FIELD_SECONDS,
        'on_field_seconds': ON_FIELD_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.jade',
        'name': PASSIVE_NAME,
        'phase': 'collect / battle',
        'condition': '装备者连续处于后台 5 秒（300 帧；开局不在场从第 0 帧起算）',
        'effect': '获得生命值上限 32%/40%/48%/56%/64% 与元素精通 40/50/60/70/80（普通属性增益，非 Extra）',
        'implementation': 'gi_simulator.equipment.weapons.sacrificial_jade.mechanics:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}·失效',
        'phase': 'expiry',
        'condition': '装备者登场并连续留在场上 10 秒（600 帧）',
        'effect': '失去生命值上限与元素精通增益',
        'implementation': 'gi_simulator.equipment.weapons.sacrificial_jade.mechanics:expire_sacrificial_jade',
    },
)

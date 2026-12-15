"""虹蛇的雨弦：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:rainbowserpentsrainbow'
KEY = 'rainbowserpentsrainbow'
IDENTITY = 15434
PASSIVE_NAME = '圣座外的星语'

# 上游 r1～r5 values：攻击力提升 28%～56%（百分点）。
PARAMETER_SEMANTICS = ('attack_percent',)
BUFF_DURATION = 8
BUFF_FRAMES = BUFF_DURATION * 60
ATK_KEY = 'rainbowserpentsrainbow.atk'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.off_field_atk',
        'name': PASSIVE_NAME,
        'phase': 'on_hit / on_reaction_damage / collect',
        'condition': '装备者处于队伍后台时，装备者的攻击命中敌人（含装备者触发的反应伤害，不含超绽放、烈绽放）',
        'effect': '8 秒内攻击力提升 28%/35%/42%/49%/56%，再次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.rainbow_serpents_rainbow.mechanics:trigger_atk',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}结束',
        'phase': 'expiry',
        'condition': '8 秒持续时间结束',
        'effect': '移除攻击力加成',
        'implementation': 'gi_simulator.equipment.weapons.rainbow_serpents_rainbow.mechanics:expire_in_place',
    },
)

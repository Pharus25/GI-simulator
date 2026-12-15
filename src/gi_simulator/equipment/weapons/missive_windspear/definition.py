"""风信之锋：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:missivewindspear'
KEY = 'missivewindspear'
IDENTITY = 13419
PASSIVE_NAME = '不至之风'

# 上游 r1～r5 values：攻击力提升 12%～24%（百分点）；元素精通提升 48～96 点。
PARAMETER_SEMANTICS = ('attack_percent', 'elemental_mastery')
BUFF_DURATION = 10
WINDOW_KEY = 'missivewindspear.window'
# 本地文本未写「装备者在场」条件，按 gcsim（c.Player.Active() != char.Index() 直接返回）实现。
REQUIRE_ON_FIELD = True


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.reaction_boost',
        'name': PASSIVE_NAME,
        'phase': 'on_event / collect',
        'condition': '装备者在场时触发任意元素反应（含草原核上的反应、超绽放/烈绽放、结晶、扩散、碎冰、月反应与星烁反应，不含持续燃烧跳伤）',
        'effect': '10 秒内攻击力提升 12%/15%/18%/21%/24%、元素精通提升 48/60/72/84/96 点，再次触发刷新持续时间（不叠层）',
        'implementation': 'gi_simulator.equipment.weapons.missive_windspear.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '不至之风结束',
        'phase': 'expiry',
        'condition': '10 秒持续时间结束',
        'effect': '清除攻击力与元素精通加成',
        'implementation': 'gi_simulator.equipment.weapons.missive_windspear.mechanics:expire_in_place',
    },
)

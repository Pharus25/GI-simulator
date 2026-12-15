"""静谧之曲：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:songofstillness'
KEY = 'songofstillness'
IDENTITY = 15425

PASSIVE_NAME = '深海弦振'
PARAMETER_SEMANTICS = ('damage_bonus',)
BUFF_DURATION = 8
EFFECT_ID = 'songofstillness.dmg_bonus'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.dmg_bonus',
        'name': PASSIVE_NAME,
        'phase': 'on_party_healing',
        'condition': '装备者受到治疗（不检查实际回复量，满血时的治疗与后台均触发）',
        'effect': '造成的伤害提升 16%～32%，持续 8 秒，再次触发刷新',
        'implementation': 'gi_simulator.equipment.weapons.song_of_stillness.mechanics:on_healing',
    },
)

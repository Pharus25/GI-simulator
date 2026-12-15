"""浪影阔剑：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:tidalshadow'
KEY = 'tidalshadow'
IDENTITY = 12425

PASSIVE_NAME = '巡航的白浪'
# 上游 r1～r5 values：r1 为 24%（受到治疗后攻击力提升，百分点）。
PARAMETER_SEMANTICS = ('attack_percent',)
DURATION_SECONDS = 8


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.atk_boost',
        'name': PASSIVE_NAME,
        'phase': 'on_party_healing',
        'condition': '装备者受到治疗（含满血溢出治疗与治疗量为 0 的治疗结算，与 gcsim OnHeal 一致；后台也可触发）',
        'effect': '攻击力提升 24%/30%/36%/42%/48%，持续 8 秒，再次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.tidal_shadow.mechanics:on_healed',
    },
)

"""寝正月初晴：身份、参数语义与机制索引。"""
SOURCE = 'weapon:sunnymorningsleepin'
KEY = 'sunnymorningsleepin'
IDENTITY = 14518

# 上游 r1～r5 values 的顺序（元素精通点数）：r1 为 120 / 96 / 32。
PARAMETER_SEMANTICS = ('swirl_mastery', 'skill_mastery', 'burst_mastery')

SWIRL_DURATION = 6
SKILL_DURATION = 9
BURST_DURATION = 30
SWIRL_REACTIONS = ('swirl', 'stellar_swirl')
# gcsim：描述未限定触发者，实测只有装备者自己在场时的扩散、战技命中与爆发命中生效。
WINDOWS = {'swirl': ('sunnymorning.swirl', SWIRL_DURATION), 'skill': ('sunnymorning.skill', SKILL_DURATION),
           'burst': ('sunnymorning.burst', BURST_DURATION)}


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:sunnymorningsleepin.swirl', 'name': '扩散后元素精通', 'phase': 'event',
     'condition': '装备者在场触发扩散或星扩散', 'effect': '六秒内元素精通按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.sunny_morning_sleep_in.mechanics:on_swirl'},
    {'id': 'weapon:sunnymorningsleepin.skill', 'name': '战技命中后元素精通', 'phase': 'hit',
     'condition': '装备者在场时元素战技命中敌人', 'effect': '九秒内元素精通按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.sunny_morning_sleep_in.mechanics:on_hit'},
    {'id': 'weapon:sunnymorningsleepin.burst', 'name': '爆发命中后元素精通', 'phase': 'hit',
     'condition': '装备者在场时元素爆发命中敌人', 'effect': '三十秒内元素精通按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.sunny_morning_sleep_in.mechanics:on_hit'},
    {'id': 'weapon:sunnymorningsleepin.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '对应持续时间结束', 'effect': '清除对应元素精通提升',
     'implementation': 'gi_simulator.equipment.weapons.sunny_morning_sleep_in.mechanics:expire_sunny_morning'},
)

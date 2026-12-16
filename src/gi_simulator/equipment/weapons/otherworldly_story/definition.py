"""异世界行记：身份、参数语义与机制索引。"""
SOURCE = 'weapon:otherworldlystory'
KEY = 'otherworldlystory'
IDENTITY = 14303
PASSIVE_NAME = '能量沐浴'

# 上游 r1～r5 values：r1 为 1%（按生命值上限回复的比例，百分点）。
# 与 gcsim 的差异：gcsim 的 HealInfo 未设置 Target / Caller（默认值 0），实际治疗队伍第 1 位角色；
# 本地描述为「获得元素微粒或元素晶球时，恢复 {0} 生命值」，按本地实现治疗装备者自身（装备者在场时）。
PARAMETER_SEMANTICS = ('healing_from_max_hp',)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.heal',
        'name': PASSIVE_NAME,
        'phase': 'on_particles',
        'condition': '装备者在场时拾取元素微粒或元素晶球（每次粒子事件触发一次）',
        'effect': '按装备者生命值上限的 1%/1.25%/1.5%/1.75%/2% 恢复装备者自身生命值',
        'implementation': 'gi_simulator.equipment.weapons.otherworldly_story.battle:on_particles',
    },
)

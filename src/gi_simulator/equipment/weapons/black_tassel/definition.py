"""黑缨枪：身份、参数语义与机制索引。"""
SOURCE = 'weapon:blacktassel'
KEY = 'blacktassel'
IDENTITY = 13303
PASSIVE_NAME = '克柔'

# 上游 r1～r5 values（百分点）：r1 为 40%（对史莱姆类敌人造成的伤害增加）。
PARAMETER_SEMANTICS = ('slime_damage_bonus',)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.damage_bonus',
        'name': PASSIVE_NAME,
        'phase': 'hit',
        'snapshot': 'live',
        'condition': '对史莱姆类敌人造成伤害（显式输入 slime_enemy=True，不限伤害类型与前后台；'
                     '按帧战斗单目标模型无敌人种类且 gcsim 为 NoEffect，不触发）',
        'effect': '造成的伤害提升 40%/50%/60%/70%/80%',
        'implementation': 'gi_simulator.equipment.weapons.black_tassel.mechanics:hit_damage_bonus',
    },
)

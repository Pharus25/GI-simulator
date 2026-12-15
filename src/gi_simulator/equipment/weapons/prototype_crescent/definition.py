"""试作澹月：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:prototypecrescent'
KEY = 'prototypecrescent'
IDENTITY = 15406
PASSIVE_NAME = '离簇不归'

# 上游 r1～r5 values（百分点）：r1 为 36%（攻击力提升）。
# 10% 移动速度加成不模拟；弱点命中必定暴击由战斗/命中外侧决定，本武器不模拟。
PARAMETER_SEMANTICS = ('attack_percent',)
DURATION = 10
BUFF_KEY = 'prototypecrescent.attack'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.attack',
        'name': PASSIVE_NAME,
        'phase': 'hit / collect',
        'condition': '装备者在前台，重击（非反应伤害）命中且命中要害（action.params.weakspot == 1 或显式输入 weak_point_hit=True）',
        'effect': '攻击力按精炼提升 36%/45%/54%/63%/72%，持续 10 秒，再次触发刷新（10% 移动速度不模拟）',
        'implementation': 'gi_simulator.equipment.weapons.prototype_crescent.mechanics:trigger_weak_point',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '10 秒持续时间结束',
        'effect': '清除攻击力加成',
        'implementation': 'gi_simulator.equipment.weapons.prototype_crescent.mechanics:expire_in_place',
    },
)

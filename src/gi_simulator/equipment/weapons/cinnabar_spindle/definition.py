"""辰砂之纺锤：身份、参数语义与机制索引。"""
SOURCE = 'weapon:cinnabarspindle'
KEY = 'cinnabarspindle'
IDENTITY = 11415
PASSIVE_NAME = '无垢之心'

# 上游 r1～r5 values：防御力转化为元素战技基础伤害的比例（百分点），r1 为 40%。
PARAMETER_SEMANTICS = ('skill_additive_def_ratio',)

WINDOW_DURATION = 0.1
INTERVAL = 1.5
WINDOW_KEY = 'cinnabarspindle.window'
ICD_KEY = 'cinnabarspindle.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.damage',
        'name': PASSIVE_NAME,
        'phase': 'party_hit',
        'condition': '装备者自身元素战技伤害命中敌人（含后台命中）且不在 1.5 秒限频内',
        'effect': '按命中时实时防御力的指定比例提升元素战技基础伤害；首次命中开启 0.1 秒（6 帧）窗口，窗口结束进入 1.5 秒限频',
        'implementation': 'gi_simulator.equipment.weapons.cinnabar_spindle.mechanics:cinnabar_hit',
    },
    {
        'id': f'{SOURCE}.window_expiry',
        'name': '加成窗口结束',
        'phase': 'expiry',
        'condition': '元素战技命中开启的 0.1 秒窗口结束',
        'effect': '关闭加成窗口并进入 1.5 秒限频',
        'implementation': 'gi_simulator.equipment.weapons.cinnabar_spindle.mechanics:expire_in_place',
    },
    {
        'id': f'{SOURCE}.icd_expiry',
        'name': '限频结束',
        'phase': 'expiry',
        'condition': '1.5 秒限频结束',
        'effect': '恢复可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.cinnabar_spindle.mechanics:expire_in_place',
    },
)

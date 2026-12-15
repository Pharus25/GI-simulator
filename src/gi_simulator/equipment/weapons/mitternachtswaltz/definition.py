"""幽夜华尔兹：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:mitternachtswaltz'
KEY = 'mitternachtswaltz'
IDENTITY = 15412

PASSIVE_NAME = '极夜二重奏'
# 上游 r1～r5 values：r1 为 20%（普通攻击命中后元素战技伤害提升，百分点）、20%（元素战技命中后普通攻击伤害提升，百分点）。
PARAMETER_SEMANTICS = ('skill_damage_bonus', 'normal_damage_bonus')
BUFF_DURATION = 5
# 对齐 gcsim buffIcd = c.F + 1（c.F <= buffIcd 返回），即触发帧及其下一帧（共 2 帧）不重复处理命中。
ICD_FRAMES = 2
ICD_SECONDS = ICD_FRAMES / 60
SKILL_BUFF_KEY = 'mitternachtswaltz.skill_dmg'
NORMAL_BUFF_KEY = 'mitternachtswaltz.normal_dmg'
ICD_KEY = 'mitternachtswaltz.icd'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.skill_dmg',
        'name': f'{PASSIVE_NAME}·元素战技增伤',
        'phase': 'on_hit / collect',
        'snapshot': 'live',
        'condition': '装备者在前台以普通攻击命中敌人（装备者任意命中都占用限频：同帧及下一帧只处理第一次命中，同 gcsim）',
        'effect': '5 秒内元素战技造成的伤害提升 20%/25%/30%/35%/40%，再次触发刷新持续时间（命中时实时读取）',
        'implementation': 'gi_simulator.equipment.weapons.mitternachtswaltz.mechanics:on_weapon_hit',
    },
    {
        'id': f'{SOURCE}.normal_dmg',
        'name': f'{PASSIVE_NAME}·普通攻击增伤',
        'phase': 'on_hit / collect',
        'snapshot': 'live',
        'condition': '装备者在前台以元素战技命中敌人（含点按与长按；装备者任意命中都占用限频：同帧及下一帧只处理第一次命中，同 gcsim）',
        'effect': '5 秒内普通攻击造成的伤害提升 20%/25%/30%/35%/40%，再次触发刷新持续时间（命中时实时读取）',
        'implementation': 'gi_simulator.equipment.weapons.mitternachtswaltz.mechanics:on_weapon_hit',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '5 秒持续时间结束，或 2 帧命中限频结束',
        'effect': '移除对应增伤或恢复命中判定',
        'implementation': 'gi_simulator.equipment.weapons.mitternachtswaltz.mechanics:expire_in_place',
    },
)

"""落霞：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:fadingtwilight'
KEY = 'fadingtwilight'
IDENTITY = 15411

PASSIVE_NAME = '渊中霞彩'
STATE_NAMES = ('夕暮', '流霞', '朝晖')
CYCLE_COUNT = 3
ICD_SECONDS = 7
ICD_FRAMES = ICD_SECONDS * 60
ICD_KEY = 'fadingtwilight.icd'

# 上游 r1～r5 values：["6%/10%/14%"] ～ ["12%/20%/28%"]，分别对应夕暮 / 流霞 / 朝晖的伤害提升（百分点）。
PARAMETER_SEMANTICS = ('evening_damage_bonus', 'dusk_damage_bonus', 'dawn_damage_bonus')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.damage',
        'name': PASSIVE_NAME,
        'phase': 'collect',
        'snapshot': 'live',
        'condition': '常驻，按当前状态（夕暮 / 流霞 / 朝晖）提供全伤害加成；命中时实时读取当前状态',
        'effect': '造成的伤害提升 6%/10%/14%（R1）至 12%/20%/28%（R5）',
        'implementation': 'gi_simulator.equipment.weapons.fading_twilight.mechanics:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.cycle',
        'name': f'{PASSIVE_NAME}·状态转换',
        'phase': 'on_hit / on_reaction_damage',
        'condition': '装备者攻击命中敌人（含后台攻击与反应伤害）且不在 7 秒（420 帧）转换冷却中',
        'effect': '按 夕暮 → 流霞 → 朝晖 → 夕暮 顺序转换到下一状态（本次命中仍使用转换前状态），并进入 7 秒冷却',
        'implementation': 'gi_simulator.equipment.weapons.fading_twilight.mechanics:advance_cycle',
    },
)

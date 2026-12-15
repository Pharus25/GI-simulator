"""掠食者：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:predator'
KEY = 'predator'
IDENTITY = 15415

PASSIVE_NAME = '强力攻击'
# 上游只有 r1 且 values 为空列表（r2～r5 不存在，读取层按 r1 返回空列表）；数值写在下方常量中。
# 「仅在 PlayStation® 平台生效」：同 gcsim 默认视为生效（passive=1）。
PARAMETER_SEMANTICS = ()
DAMAGE_BONUS_PER_STACK = 10.0
ALOY_FLAT_ATTACK = 66.0
MAX_STACKS = 2
BUFF_DURATION = 6
STACKS_KEY = 'predator.stacks'


def passive_summary(ranks):
    return {
        'damage_bonus_per_stack': DAMAGE_BONUS_PER_STACK,
        'max_stacks': MAX_STACKS,
        'duration': BUFF_DURATION,
        'aloy_flat_attack': ALOY_FLAT_ATTACK,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.aloy_atk',
        'name': f'{PASSIVE_NAME}·埃洛伊',
        'phase': 'collect',
        'condition': '埃洛伊装备（同 gcsim 默认视为 PlayStation® 平台生效）',
        'effect': '攻击力固定提升 66 点',
        'implementation': 'gi_simulator.equipment.weapons.predator.mechanics:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.stacks',
        'name': PASSIVE_NAME,
        'phase': 'on_hit / collect',
        'snapshot': 'live',
        'condition': '装备者在前台对敌人造成非零冰元素伤害',
        'effect': '叠加一层（至多 2 层，共用 6 秒并在每次触发时刷新，到期清零），每层使普通攻击与重击伤害提升 10%（命中时实时读取）',
        'implementation': 'gi_simulator.equipment.weapons.predator.mechanics:on_cryo_damage',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '6 秒内未再次叠加',
        'effect': '清空层数',
        'implementation': 'gi_simulator.equipment.weapons.predator.mechanics:expire_in_place',
    },
)

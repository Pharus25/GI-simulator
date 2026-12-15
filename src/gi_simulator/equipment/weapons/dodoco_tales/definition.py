"""嘟嘟可故事集：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:dodocotales'
KEY = 'dodocotales'
IDENTITY = 14413

PASSIVE_NAME = '嘟嘟！大冒险'
# 上游 r1～r5 values：r1 为 16%（重击伤害提升，百分点）、8%（攻击力提升，百分点）。
PARAMETER_SEMANTICS = ('charged_damage_bonus', 'attack_percent')
BUFF_SECONDS = 6
BUFF_FRAMES = BUFF_SECONDS * 60
CHARGED_BUFF_KEY = 'dodocotales.charged_dmg'
ATK_BUFF_KEY = 'dodocotales.attack'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.charged_dmg',
        'name': f'{PASSIVE_NAME}·重击增伤',
        'phase': 'on_hit / collect',
        'snapshot': 'live',
        'condition': '装备者在前台以普通攻击命中敌人（不含反应伤害）',
        'effect': '6 秒内重击造成的伤害提升 16%/20%/24%/28%/32%，再次触发刷新持续时间（命中时实时读取）',
        'implementation': 'gi_simulator.equipment.weapons.dodoco_tales.mechanics:on_weapon_hit',
    },
    {
        'id': f'{SOURCE}.attack',
        'name': f'{PASSIVE_NAME}·攻击力提升',
        'phase': 'on_hit / collect',
        'condition': '装备者在前台以重击命中敌人（不含反应伤害）',
        'effect': '6 秒内攻击力提升 8%/10%/12%/14%/16%，再次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.dodoco_tales.mechanics:on_weapon_hit',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '增益到期',
        'phase': 'expiry',
        'condition': '6 秒（360 帧）持续时间结束（到期帧仍生效，下一帧失效）',
        'effect': '清除对应的重击增伤或攻击力加成',
        'implementation': 'gi_simulator.equipment.weapons.dodoco_tales.mechanics:expire_in_place',
    },
)

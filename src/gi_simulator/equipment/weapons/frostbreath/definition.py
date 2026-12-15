"""寒息：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:frostbreath'
KEY = 'frostbreath'
IDENTITY = 13435

PASSIVE_NAME = '万顷一掷'
# 上游 r1～r5 values：r1 为 20%（攻击力提升，百分点）、6（为队友恢复元素能量）。
PARAMETER_SEMANTICS = ('attack_percent', 'energy_restore')
BUFF_DURATION = 15
ICD_SECONDS = 16
ATK_KEY = 'frostbreath.atk'
ICD_KEY = 'frostbreath.icd'

# 与 gcsim 差异：本地描述为「为队伍中自己的其他角色恢复元素能量」（不含装备者）；
# gcsim 实现中对 Player.Chars() 全队（含装备者）回能。本项目按本地描述实现，仅对其他队友回能。
ENERGY_EXCLUDES_HOLDER = True


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
        'cooldown': ICD_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.reaction_buff',
        'name': PASSIVE_NAME,
        'phase': 'on_event / collect',
        'condition': '装备者触发冰元素或水元素相关反应（融化、冻结、碎冰、超导、冰/水扩散、冰/水结晶、'
                     '蒸发、感电、绽放、月感电、月绽放、月结晶、星超导、星扩散；后台也可触发），16 秒一次',
        'effect': '15 秒内装备者攻击力提升 20%/25%/30%/35%/40%，并为队伍中自己的其他角色恢复 6/7.5/9/10.5/12 点元素能量',
        'implementation': 'gi_simulator.equipment.weapons.frostbreath.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '15 秒攻击力加成结束，或 16 秒限频结束',
        'effect': '移除攻击力加成或恢复可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.frostbreath.mechanics:expire_in_place',
    },
)

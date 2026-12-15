"""暗巷猎手：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:alleyhunter'
KEY = 'alleyhunter'
IDENTITY = 15410
PASSIVE_NAME = '街巷伏击'

# 上游 r1～r5 values（百分点）：r1 为 2%（后台每秒增伤）/ 20%（增伤上限）/ 4%（在场超过 4 秒后每秒流失）。
PARAMETER_SEMANTICS = (
    'damage_bonus_per_second_percent',
    'max_damage_bonus_percent',
    'decay_per_second_percent',
)
MAX_STACKS = 10
DECAY_STACKS = 2
INTERVAL_FRAMES = 60
ON_FIELD_DELAY_FRAMES = 240


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.damage',
        'name': PASSIVE_NAME,
        'phase': 'collect / party_switch',
        'snapshot': 'live',
        'condition': '装备者处于后台时从第 1 帧（或退场后每 60 帧）起每秒获得 1 层；换上场超过 4 秒（240 帧）后每 60 帧流失 2 层；命中时实时读取层数',
        'effect': '每层按精炼提高 2%/2.5%/3%/3.5%/4% 造成的伤害，至多 10 层（20%/25%/30%/35%/40%）',
        'implementation': 'gi_simulator.equipment.weapons.alley_hunter.mechanics:collect_passive_buffs',
    },
)

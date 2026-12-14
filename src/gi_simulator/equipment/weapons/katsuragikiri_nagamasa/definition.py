"""桂木斩长正：身份、参数语义与机制索引。"""
SOURCE = 'weapon:katsuragikirinagamasa'
KEY = 'katsuragikirinagamasa'
IDENTITY = 12414
PASSIVE_NAME = '名士振舞'

# 上游 r1～r5 values：r1 为 6%（元素战技增伤，百分点）/ 3（每次恢复能量）。
PARAMETER_SEMANTICS = ('skill_damage_bonus', 'energy_regen_per_tick')
# 描述中固定流失 3 点元素能量（不在 values 中）。
ENERGY_DRAIN = 3
REGEN_INTERVAL_SECONDS = 2
REGEN_COUNT = 3
ICD_SECONDS = 10
ICD_KEY = 'katsuragikirinagamasa.icd'
REGEN_KEY = 'katsuragikirinagamasa.regen'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:katsuragikirinagamasa.skill',
        'name': PASSIVE_NAME,
        'phase': 'buffs',
        'condition': '装备者的元素战技伤害',
        'effect': '元素战技造成的伤害提升 6%/7.5%/9%/10.5%/12%',
        'snapshot': 'live',
        'implementation': 'gi_simulator.equipment.weapons.katsuragikiri_nagamasa.mechanics:skill_buffs',
    },
    {
        'id': 'weapon:katsuragikirinagamasa.energy',
        'name': f'{PASSIVE_NAME}·能量流转',
        'phase': 'on_hit',
        'condition': '装备者的元素战技伤害命中（含后台），10 秒一次',
        'effect': '立即流失 3 点元素能量，并在命中后第 2、4、6 秒各恢复 3/3.5/4/4.5/5 点元素能量（切人后照常执行）',
        'implementation': 'gi_simulator.equipment.weapons.katsuragikiri_nagamasa.mechanics:trigger_energy_cycle',
    },
    {
        'id': 'weapon:katsuragikirinagamasa.expiry',
        'name': '限频结束',
        'phase': 'expiry',
        'condition': '10 秒限频结束',
        'effect': '恢复可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.katsuragikiri_nagamasa.mechanics:expire_in_place',
    },
)

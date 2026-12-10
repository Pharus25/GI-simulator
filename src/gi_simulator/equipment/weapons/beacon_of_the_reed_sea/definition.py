"""苇海信标：身份、参数语义与机制索引。"""
SOURCE = 'weapon:beaconofthereedsea'
KEY = 'beaconofthereedsea'
IDENTITY = 12511
PASSIVE_NAME = '沙海守望'

# 上游 r1～r5 values（百分点）：r1 为 20% / 20% / 32%。
PARAMETER_SEMANTICS = ('skill_attack_percent', 'damaged_attack_percent', 'unshielded_hp_percent')

BUFF_DURATION = 8
SKILL_WINDOW_KEY = 'beaconofthereedsea.skill'
DAMAGED_WINDOW_KEY = 'beaconofthereedsea.damaged'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:beaconofthereedsea.skill_attack',
        'name': f'{PASSIVE_NAME}·元素战技攻击力',
        'phase': 'hit',
        'condition': '装备者的元素战技命中敌人（前后台均可）',
        'effect': f'攻击力按精炼提升，持续 {BUFF_DURATION} 秒（刷新）',
        'implementation': 'gi_simulator.equipment.weapons.beacon_of_the_reed_sea.mechanics:on_skill_hit',
    },
    {
        'id': 'weapon:beaconofthereedsea.damaged_attack',
        'name': f'{PASSIVE_NAME}·受伤攻击力',
        'phase': 'event',
        'condition': '装备者受到伤害导致生命值降低（前后台均可）',
        'effect': f'攻击力按精炼提升，持续 {BUFF_DURATION} 秒（刷新）',
        'implementation': 'gi_simulator.equipment.weapons.beacon_of_the_reed_sea.mechanics:observe_damage_taken',
    },
    {
        'id': 'weapon:beaconofthereedsea.unshielded_hp',
        'name': f'{PASSIVE_NAME}·生命值上限',
        'phase': 'party_buffs',
        'condition': '装备者不处于护盾庇护下（处于后台或 ActionRequest.shielded 为 False；按帧战斗由护盾系统判定）',
        'effect': '生命值上限按精炼提升',
        'implementation': 'gi_simulator.equipment.weapons.beacon_of_the_reed_sea.mechanics:unshielded_hp_buffs',
    },
    {
        'id': 'weapon:beaconofthereedsea.expiry',
        'name': '攻击力增益结束',
        'phase': 'expiry',
        'condition': f'{BUFF_DURATION} 秒持续时间结束',
        'effect': '结束对应攻击力提升',
        'implementation': 'gi_simulator.equipment.weapons.beacon_of_the_reed_sea.mechanics:expire_beacon',
    },
)

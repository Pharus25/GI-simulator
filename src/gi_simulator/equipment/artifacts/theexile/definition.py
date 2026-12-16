"""流放者：身份、件数规则与机制索引。"""
SOURCE = 'artifact:theexile'
KEY = 'theexile'
IDENTITY = 10009

EFFECT_2PC = "元素充能效率提高20%。"
EFFECT_4PC = "施放元素爆发后，每2秒为队伍中所有角色（不包括自己）恢复2点元素能量。该效果持续6秒，无法叠加。"

ENERGY_RECHARGE = 20
ENERGY = 2
INTERVAL_FRAMES = 120  # 每 2 秒
TICKS = 3              # 持续 6 秒：第 2、4、6 秒各一次（gcsim 同）

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'energy_recharge': ENERGY_RECHARGE}, 'damage_types': []},
    ),
    'manual': (
        {'pieces': 4, 'stats': {}, 'damage_types': [],
         'condition': '装备者在场施放元素爆发后，每 2 秒为队伍中其他角色恢复 2 点元素能量，持续 6 秒，无法叠加'
                      '（按帧战斗自动结算，显式接口用 mechanics.tick_effects()）。'},
    ),
}

_IMPL = 'gi_simulator.equipment.artifacts.theexile'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '元素充能效率提高20%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.party_energy', 'name': '4件套施放爆发后队伍回能', 'phase': 'cast',
     'condition': '至少装备4件，装备者在场施放元素爆发，且队伍中没有正在进行的流放者回能（多名装备者共用，gcsim 同）',
     'effect': '爆发开始后第2、4、6秒各为其他队伍角色恢复2点元素能量（不受充能效率影响，未模拟顿帧延后）',
     'implementation': f'{_IMPL}.battle:sample_cast'},
)

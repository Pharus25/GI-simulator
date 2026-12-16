"""学士：身份、件数规则与机制索引。"""
SOURCE = 'artifact:scholar'
KEY = 'scholar'
IDENTITY = 10012

EFFECT_2PC = "元素充能效率提高20%。"
EFFECT_4PC = "获得元素微粒或元素晶球时，队伍中所有弓箭和法器角色额外恢复3点元素能量。该效果每3秒只能触发一次。"

ENERGY_RECHARGE = 20
ENERGY = 3
COOLDOWN_FRAMES = 180  # 3 秒
WEAPON_TYPES = ('WEAPON_BOW', 'WEAPON_CATALYST')

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'energy_recharge': ENERGY_RECHARGE}, 'damage_types': []},
    ),
    'manual': (
        {'pieces': 4, 'stats': {}, 'damage_types': [],
         'condition': '装备者在场获得元素微粒或元素晶球时，队伍中所有弓和法器角色额外恢复 3 点元素能量（3 秒一次；'
                      '按帧战斗自动结算，显式接口用 mechanics.energy_effects()）。'},
    ),
}

_IMPL = 'gi_simulator.equipment.artifacts.scholar'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '元素充能效率提高20%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.party_energy', 'name': '4件套拾取能量回能', 'phase': 'particles',
     'condition': '至少装备4件，装备者为当前场上角色时队伍拾取元素微粒或元素晶球，3秒冷却（gcsim 同）',
     'effect': '队伍中所有弓和法器角色（含装备者）恢复3点元素能量（不受充能效率影响）',
     'implementation': f'{_IMPL}.battle:on_particles'},
)

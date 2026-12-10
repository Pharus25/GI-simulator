"""染血的骑士道：身份、件数规则与机制索引。"""
SOURCE = 'artifact:bloodstainedchivalry'
KEY = 'bloodstainedchivalry'
IDENTITY = 15008

EFFECT_2PC = "造成的物理伤害提高25%。"
EFFECT_4PC = "击败敌人后的10秒内，施放重击时不消耗体力，且重击造成的伤害提升50%。"

PHYSICAL_BONUS = 25
CHARGED_BONUS = 50
DURATION = 10  # 击败敌人后的持续时间；引擎不模拟敌人死亡，由调用方声明并自行到期

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'elemental_damage_bonus': {'none': PHYSICAL_BONUS}}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {'damage_bonus': CHARGED_BONUS}, 'damage_types': ['charged'],
                'condition': '击败敌人后 10 秒内重击伤害 +50%、重击不消耗体力；引擎不模拟敌人死亡与体力，'
                             '由 BloodstainedChivalryState.enemy_defeated 显式开启。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.bloodstainedchivalry'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '物理伤害加成 +25%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.charged_bonus', 'name': '击败敌人后重击增伤', 'phase': 'collect',
     'condition': '至少装备4件，且调用方声明装备者击败了敌人（enemy_defeated；gcsim 要求由装备者击败、且装备者在场，'
                  '默认不模拟敌人死亡因此不触发）',
     'effect': '重击伤害 +50%（体力消耗不模拟）', 'implementation': f'{_IMPL}.mechanics:collect_passive_buffs'},
)

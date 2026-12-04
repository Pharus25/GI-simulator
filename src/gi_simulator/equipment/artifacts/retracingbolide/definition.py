"""逆飞的流星：身份、件数规则与机制索引。"""
SOURCE = 'artifact:retracingbolide'
KEY = 'retracingbolide'
IDENTITY = 15015

EFFECT_2PC = "护盾强效提高35%。"
EFFECT_4PC = "处于护盾庇护下时，额外获得40%普通攻击和重击伤害加成。"

SHIELD_STRENGTH = 35
SHIELDED_BONUS = 40

# 二件套：本项目的护盾强效在护盾受击时读取受保护角色的数值，因此只在装备者自己受保护时生效；gcsim 把它做成对所有护盾
# 生效的全局加成（AddShieldBonusMod）。护盾强效不影响伤害，两者只在护盾吸收量上有差别。
ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'shield_strength': SHIELD_STRENGTH}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {'damage_bonus': SHIELDED_BONUS}, 'damage_types': ['normal', 'charged'],
                'condition': '装备者处于护盾庇护下时普通攻击和重击伤害 +40%；命中时判定（ActionRequest.shielded，'
                             '按帧战斗由护盾系统按当前场上角色判定），装备者须为当前场上角色。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.retracingbolide'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '护盾强效 +35%（按受保护角色读取；gcsim 为全队护盾的全局加成）',
     'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.shielded_bonus', 'name': '护盾庇护下普攻 / 重击增伤', 'phase': 'hit',
     'condition': '至少装备4件，本次普通攻击或重击命中时装备者在场且受护盾保护',
     'effect': '伤害提升 40%（gcsim AttackMod，伤害结算时读取，不锁面板）',
     'implementation': f'{_IMPL}.mechanics:hit_damage_bonus'},
)

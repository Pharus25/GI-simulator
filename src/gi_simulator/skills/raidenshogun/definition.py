"""雷电将军：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import RAIDENSHOGUN

CHARACTER_ID = RAIDENSHOGUN.character_id
ENERGY_MAX = 90

# 梦想一心状态下的普攻、重击与下落为雷元素「元素爆发伤害」，按元素爆发等级计算（上游 combat3 param5~16）。
DEFINITION = CharacterDefinition.for_character(RAIDENSHOGUN, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_1': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_2': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
    'eye_strike': DamageComponent('combat2', 'param2', 'electro', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
    'isshin_normal_attack_1': DamageComponent('combat3', 'param5', 'electro', 'attack', 'burst'),
    'isshin_normal_attack_2': DamageComponent('combat3', 'param6', 'electro', 'attack', 'burst'),
    'isshin_normal_attack_3': DamageComponent('combat3', 'param7', 'electro', 'attack', 'burst'),
    'isshin_normal_attack_4_hit_1': DamageComponent('combat3', 'param8', 'electro', 'attack', 'burst'),
    'isshin_normal_attack_4_hit_2': DamageComponent('combat3', 'param9', 'electro', 'attack', 'burst'),
    'isshin_normal_attack_5': DamageComponent('combat3', 'param10', 'electro', 'attack', 'burst'),
    'isshin_charged_attack_hit_1': DamageComponent('combat3', 'param11', 'electro', 'attack', 'burst'),
    'isshin_charged_attack_hit_2': DamageComponent('combat3', 'param12', 'electro', 'attack', 'burst'),
    'isshin_plunge_collision': DamageComponent('combat3', 'param14', 'electro', 'attack', 'burst'),
    'isshin_low_plunge': DamageComponent('combat3', 'param15', 'electro', 'attack', 'burst'),
    'isshin_high_plunge': DamageComponent('combat3', 'param16', 'electro', 'attack', 'burst'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'eye_duration': ('combat2', 'param3'),
    'eye_burst_bonus': ('combat2', 'param4'),
    'skill_cooldown': ('combat2', 'param5'),
    'resolve_initial': ('combat3', 'param2'),
    'resolve_isshin': ('combat3', 'param3'),
    'resolve_per_energy': ('combat3', 'param4'),
    'isshin_energy': ('combat3', 'param17'),
    'isshin_duration': ('combat3', 'param18'),
    'burst_cooldown': ('combat3', 'param19'),
    'burst_energy': ('combat3', 'param20'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '神变·恶曜开眼'
BURST_NAME = '奥义·梦想真说'
A1_NAME = '万千的愿望'
A4_NAME = '殊胜之御体'
TALENT_NAMES = {'combat1': '源流', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '恶曜卜词'
C2_NAME = '斩铁断金'
C4_NAME = '誓奉常道'
C6_NAME = '负愿前行'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
EYE_NAME = '雷罚恶曜之眼'
ISSHIN_NAME = '梦想一心'
RESOLVE_NAME = '诸愿百眼之轮'
TERMS = {EYE_NAME: ('talents', 'combat2'), ISSHIN_NAME: ('talents', 'combat3'), RESOLVE_NAME: ('talents', 'combat3')}

# 描述中的数值（层数、百分点或秒）；validation.py 核对描述。
MAX_RESOLVE = 60
EYE_INTERVAL = .9
A1_RESOLVE = 2
A1_INTERVAL = 3
A4_ENERGY_PER_ER = .6
A4_ELECTRO_PER_ER = .4
ISSHIN_RESTORE_MAX = 5
ISSHIN_RESTORE_INTERVAL = 1
C1_ELECTRO_MULTIPLIER = 1.8
C1_OTHER_MULTIPLIER = 1.2
C2_DEFENSE_IGNORE = 60
C4_ATTACK = 30
C4_DURATION = 10
C6_REDUCTION = 1
C6_MAX = 5
C6_INTERVAL = 1

# 按帧战斗（gcsim）：战技第 51 帧命中；雷罚恶曜之眼的协同攻击在触发伤害后 5 帧命中，命中产球：0.8 秒内一次，
# 50% 概率 1 个雷元素微粒。爆发第 98 帧命中，梦想一心自施放起持续 7 秒 + 98 帧。
ISSHIN_START_FRAME = 98
EYE_DELAY_FRAMES = 5
# gcsim：恶曜之眼在施放后第 66 帧（冷却开始后 1 秒）生效，持续 1500 帧。
EYE_START_FRAMES = 66
EYE_FRAMES = 1500
PARTICLE_GATE_FRAMES = 48
PARTICLE_CHANCE = .5


MECHANISMS = (
    {'id': 'character:raidenshogun.eye', 'name': EYE_NAME, 'phase': 'action / buffs',
     'condition': '施放元素战技', 'effect': '全队获得 25 秒雷罚恶曜之眼：元素爆发伤害按各自元素能量上限提升',
     'implementation': 'gi_simulator.skills.raidenshogun.mechanics:collect_buffs'},
    {'id': 'character:raidenshogun.eye_strike', 'name': f'{EYE_NAME}·协同攻击', 'phase': 'after_hit',
     'condition': '获授恶曜之眼的角色的攻击命中（协同攻击自身除外），队伍每 0.9 秒一次',
     'effect': '造成雷元素战技伤害；反应伤害（直接与剧变）不触发',
     'implementation': 'gi_simulator.skills.raidenshogun.mechanics:after_hit'},
    {'id': 'character:raidenshogun.resolve', 'name': RESOLVE_NAME, 'phase': 'prepare_action',
     'condition': '其他队伍角色施放元素爆发', 'effect': '按其元素能量上限积攒愿力（一命雷元素 ×1.8、其他 ×1.2），至多 60 层',
     'implementation': 'gi_simulator.skills.raidenshogun.mechanics:prepare_action'},
    {'id': 'character:raidenshogun.burst', 'name': BURST_NAME, 'phase': 'action / before_hit',
     'condition': '施放元素爆发', 'effect': '梦想一刀，消耗全部愿力提高伤害；进入梦想一心（离场时结束）',
     'implementation': 'gi_simulator.skills.raidenshogun.mechanics:build_effects'},
    {'id': 'character:raidenshogun.isshin', 'name': ISSHIN_NAME, 'phase': 'action / before_hit / after_hit',
     'condition': '梦想一心期间的普攻、重击与下落', 'effect': '雷元素爆发伤害，按消耗的愿力提高；命中为全队恢复能量（1 秒一次，至多 5 次）',
     'implementation': 'gi_simulator.skills.raidenshogun.mechanics:after_hit'},
    {'id': 'character:raidenshogun.a1', 'name': A1_NAME, 'phase': 'battle',
     'condition': '突破一，队伍获得元素微粒或晶球，3 秒一次', 'effect': '积攒 2 层愿力',
     'implementation': 'gi_simulator.skills.raidenshogun.mechanics:gain_resolve'},
    {'id': 'character:raidenshogun.a4', 'name': A4_NAME, 'phase': 'buffs / after_hit',
     'condition': '突破四，元素充能效率超过 100% 的部分每 1%', 'effect': '雷元素伤害加成 +0.4%，梦想一心回能 +0.6%',
     'implementation': 'gi_simulator.skills.raidenshogun.mechanics:collect_buffs'},
    {'id': 'character:raidenshogun.c2', 'name': C2_NAME, 'phase': 'buffs',
     'condition': '二命，梦想一刀与梦想一心期间雷电将军的攻击', 'effect': '无视敌人 60% 防御力',
     'implementation': 'gi_simulator.skills.raidenshogun.mechanics:collect_buffs'},
    {'id': 'character:raidenshogun.c4', 'name': C4_NAME, 'phase': 'expiry',
     'condition': '四命，梦想一心结束（含离场）', 'effect': '其他队伍角色攻击力提升 30%，持续 10 秒',
     'implementation': 'gi_simulator.skills.raidenshogun.mechanics:end_isshin'},
    {'id': 'character:raidenshogun.c6', 'name': C6_NAME, 'phase': 'after_hit',
     'condition': '六命，梦想一心期间元素爆发伤害命中，1 秒一次、至多 5 次', 'effect': '其他队伍角色元素爆发冷却缩短 1 秒',
     'implementation': 'gi_simulator.skills.raidenshogun.mechanics:after_hit'},
    {'id': 'character:raidenshogun.expire', 'name': '雷电将军状态到期', 'phase': 'expiry',
     'condition': '恶曜之眼、梦想一心或限频结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.raidenshogun.mechanics:expire_raiden'},
    {'id': 'character:raidenshogun.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.raidenshogun.definition:talent_level'},
)

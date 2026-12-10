"""胡桃：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import HUTAO

CHARACTER_ID = HUTAO.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(HUTAO, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5_1': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_5_2': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'normal_attack_6': DamageComponent('combat1', 'param7', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param8', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
    'blood_blossom': DamageComponent('combat2', 'param3', 'pyro', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
    'burst_low_hp': DamageComponent('combat3', 'param2', 'pyro', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'skill_hp_cost': ('combat2', 'param1'),
    'paramita_attack': ('combat2', 'param2'),
    'blossom_duration': ('combat2', 'param4'),
    'paramita_duration': ('combat2', 'param5'),
    'skill_cooldown': ('combat2', 'param6'),
    'burst_heal': ('combat3', 'param3'),
    'burst_heal_low_hp': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '蝶引来生'
BURST_NAME = '安神秘法'
A1_NAME = '蝶隐之时'
A4_NAME = '血之灶火'
TALENT_NAMES = {'combat1': '往生秘传枪法', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C2_NAME = '最不安神晴又复雨'
CONSTELLATION_NAMES = {'c2': C2_NAME}
PARAMITA_NAME = '彼岸蝶舞'
BLOSSOM_NAME = '血梅香'
TERMS = {PARAMITA_NAME: ('talents', 'combat2'), BLOSSOM_NAME: ('talents', 'combat2')}

ATTACK_CAP = 400  # 攻击力提升不超过基础攻击力的 400%
LOW_HP = 50
A1_CRIT_RATE = 12
A1_DURATION = 8
A4_PYRO_BONUS = 33
C2_HP = 10

# 按帧战斗（gcsim）：施放战技立即进入彼岸蝶舞（持续 9 秒 + 14 帧，退场结束）；期间普攻、重击命中产球：
# 5 秒内一次，2 个火元素微粒（50% 为 3 个）。血梅香在首次施加后每 240 帧伤害一次，每次施加刷新为 570 帧
# （描述 8 秒，gcsim 另加 1.5 秒宽限），计时不重置。爆发在施放时判定生命值、锁面板，第 66 帧命中并治疗。
PARAMITA_FRAMES = 540 + 14
BLOSSOM_INTERVAL = 240
BLOSSOM_FRAMES = 570
PARTICLE_GATE_FRAMES = 300
PARTICLE_TRIPLE_CHANCE = .5


MECHANISMS = (
    {'id': 'character:hutao.paramita', 'name': PARAMITA_NAME, 'phase': 'action / buffs',
     'condition': '施放蝶引来生', 'effect': '消耗 30% 当前生命值；按生命值上限提高攻击力（不超过基础攻击力 400%），普攻、重击、下落转为火元素',
     'implementation': 'gi_simulator.skills.hutao.mechanics:enter_paramita'},
    {'id': 'character:hutao.blossom', 'name': BLOSSOM_NAME, 'phase': 'after_hit / battle',
     'condition': '彼岸蝶舞期间重击命中（二命：安神秘法命中）', 'effect': '每 4 秒造成一次火元素战技伤害',
     'implementation': 'gi_simulator.skills.hutao.mechanics:build_effects'},
    {'id': 'character:hutao.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '火元素伤害并治疗胡桃；施放时生命值不高于 50% 时伤害与治疗更高',
     'implementation': 'gi_simulator.skills.hutao.mechanics:build_effects'},
    {'id': 'character:hutao.a1', 'name': A1_NAME, 'phase': 'expiry / switch',
     'condition': '突破一，彼岸蝶舞结束（到期或退场）', 'effect': '除胡桃外的队伍角色暴击率提高 12%，持续 8 秒',
     'implementation': 'gi_simulator.skills.hutao.mechanics:end_paramita'},
    {'id': 'character:hutao.a4', 'name': A4_NAME, 'phase': 'buffs',
     'condition': '突破四，胡桃生命值不高于 50%', 'effect': '火元素伤害加成提高 33%',
     'implementation': 'gi_simulator.skills.hutao.mechanics:collect_buffs'},
    {'id': 'character:hutao.c2', 'name': C2_NAME, 'phase': 'before_hit',
     'condition': '二命', 'effect': '血梅香伤害提高胡桃生命值上限的 10%；安神秘法命中也施加血梅香',
     'implementation': 'gi_simulator.skills.hutao.mechanics:apply_hit_modifiers'},
    {'id': 'character:hutao.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.hutao.definition:talent_level'},
)

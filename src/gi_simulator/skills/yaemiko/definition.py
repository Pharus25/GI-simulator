"""八重神子：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import YAEMIKO

CHARACTER_ID = YAEMIKO.character_id
ENERGY_MAX = 90

DEFINITION = CharacterDefinition.for_character(YAEMIKO, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'electro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'electro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'electro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param4', 'electro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param6', 'electro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'electro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'electro', 'attack', 'plunge'),
    # 杀生樱落雷：按落雷时的位阶取倍率。
    'sakura_1': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
    'sakura_2': DamageComponent('combat2', 'param2', 'electro', 'attack', 'skill'),
    'sakura_3': DamageComponent('combat2', 'param3', 'electro', 'attack', 'skill'),
    'sakura_4': DamageComponent('combat2', 'param4', 'electro', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
    'thunderbolt': DamageComponent('combat3', 'param2', 'electro', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param5'),
    'sakura_duration': ('combat2', 'param5'),
    'skill_cooldown': ('combat2', 'param6'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '野干役咒·杀生樱'
BURST_NAME = '大密法·天狐显真'
A1_NAME = '神篱之御荫'
A4_NAME = '启蜇之祝词'
TALENT_NAMES = {'combat1': '狐灵食罪式', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '野狐供真篇'
C2_NAME = '望月吼哕声'
C4_NAME = '绯樱引雷章'
C6_NAME = '大杀生咒禁'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
SAKURA_NAME = '杀生樱'
THUNDERBOLT_NAME = '天狐霆雷'
TERMS = {SAKURA_NAME: ('talents', 'combat2'), THUNDERBOLT_NAME: ('talents', 'combat3')}

SKILL_CHARGES = 3
MAX_SAKURA = 3
A4_BONUS_PER_EM = .15
C1_ENERGY = 8
C4_ELECTRO = 20
C4_DURATION = 5
C6_DEFENSE_IGNORE = 60

# 按帧战斗（gcsim）：杀生樱在战技第 34 帧出现（动作生效帧），出现后 86 帧首次落雷、之后每 176 帧一次，落雷 1 帧后命中；
# 存在时间按本地数据 14 秒（gcsim 为施放起 900 帧，两者落雷次数相同）。落雷每次命中产 1 个雷元素微粒（2.5 秒一次）。
# 天狐显真第 100 帧命中，每株被摧毁的杀生樱依次在第 154、178、202 帧降下天狐霆雷。
SPAWN_FRAME = 34
FIRST_TICK = 86
TICK_INTERVAL = 176
TICK_DELAY = 1
PARTICLE_GATE_FRAMES = 150
THUNDERBOLT_FIRST = 154
THUNDERBOLT_INTERVAL = 24


MECHANISMS = (
    {'id': 'character:yaemiko.sakura', 'name': SAKURA_NAME, 'phase': 'action / periodic',
     'condition': '施放元素战技（3 次可使用次数）', 'effect': '留下一株杀生樱（至多 3 株，多出时摧毁最早的一株），存在 14 秒，'
     '间歇降下落雷；落雷位阶等于当时存在的杀生樱数量',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:sakura_tick'},
    {'id': 'character:yaemiko.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '造成雷元素伤害，并摧毁所有杀生樱，每株降下一道天狐霆雷',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:build_effects'},
    {'id': 'character:yaemiko.a1', 'name': A1_NAME, 'phase': 'battle',
     'condition': '突破一，施放天狐显真时每摧毁一株杀生樱', 'effect': '重置一次杀生樱的冷却',
     'implementation': 'gi_simulator.skills.yaemiko.battle:sample_cast'},
    {'id': 'character:yaemiko.a4', 'name': A4_NAME, 'phase': 'buffs',
     'condition': '突破四', 'effect': '每点元素精通使杀生樱伤害提升 0.15%',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:collect_buffs'},
    {'id': 'character:yaemiko.c1', 'name': C1_NAME, 'phase': 'after_hit',
     'condition': '一命，天狐霆雷命中', 'effect': '为八重神子恢复 8 点元素能量',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:after_hit'},
    {'id': 'character:yaemiko.c2', 'name': C2_NAME, 'phase': 'periodic',
     'condition': '二命', 'effect': '杀生樱初始位阶为贰阶，上限肆阶（攻击范围不模拟）',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:sakura_level'},
    {'id': 'character:yaemiko.c4', 'name': C4_NAME, 'phase': 'after_hit',
     'condition': '四命，杀生樱落雷命中', 'effect': '队伍中所有角色雷元素伤害加成 +20%，持续 5 秒',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:after_hit'},
    {'id': 'character:yaemiko.c6', 'name': C6_NAME, 'phase': 'before_hit',
     'condition': '六命，杀生樱落雷', 'effect': '无视敌人 60% 的防御力',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:apply_hit_modifiers'},
    {'id': 'character:yaemiko.expire', 'name': '杀生樱消失', 'phase': 'expiry',
     'condition': '杀生樱存在时间结束', 'effect': '移除该株杀生樱',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:expire_yaemiko'},
    {'id': 'character:yaemiko.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.yaemiko.definition:talent_level'},
)

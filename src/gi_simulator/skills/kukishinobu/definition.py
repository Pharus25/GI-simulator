"""久岐忍：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import KUKISHINOBU

CHARACTER_ID = KUKISHINOBU.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(KUKISHINOBU, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'charged_attack_hit_1': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
    'charged_attack_hit_2': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
    'ring': DamageComponent('combat2', 'param4', 'electro', 'attack', 'skill'),
    'burst_tick': DamageComponent('combat3', 'param1', 'electro', 'hp', 'burst'),
    'c4_thunder': DamageComponent(None, None, 'electro', 'hp', None, fixed_multiplier=9.7, name='雷草标'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'ring_heal_hp': ('combat2', 'param2'),
    'ring_heal_flat': ('combat2', 'param3'),
    'skill_hp_cost': ('combat2', 'param5'),
    'ring_duration': ('combat2', 'param6'),
    'skill_cooldown': ('combat2', 'param7'),
    'burst_duration': ('combat3', 'param4'),
    'burst_duration_low_hp': ('combat3', 'param5'),
    'burst_cooldown': ('combat3', 'param6'),
    'burst_energy': ('combat3', 'param7'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '越祓雷草之轮'
BURST_NAME = '御咏鸣神刈山祭'
A1_NAME = '破笼之志'
A4_NAME = '安心之所'
TALENT_NAMES = {'combat1': '忍流飞刃斩', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C2_NAME = '割舍侥幸之心'
C4_NAME = '割舍封闭之心'
C6_NAME = '割舍软弱之心'
CONSTELLATION_NAMES = {'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
RING_NAME = '越祓草轮'
TERMS = {RING_NAME: ('talents', 'combat2')}

HP_FLOOR = 20
LOW_HP = 50
A1_HEALING_BONUS = 15
A4_HEAL_EM = 75
A4_DAMAGE_EM = 25
C2_EXTENSION = 3
C4_INTERVAL = 5
C6_THRESHOLD = 25
C6_MASTERY = 150
C6_DURATION = 15
C6_INTERVAL = 60

# 按帧战斗（gcsim）：战技第 11 帧命中，第 23 帧展开越祓草轮，之后每 90 帧一次伤害与治疗；草轮命中产球：0.2 秒内一次，
# 45% 概率 1 个雷元素微粒。爆发自第 50 帧起每 17 帧一次，共 7 次（施放时生命值不高于 50% 为 12 次），施放时锁面板。
RING_START = 23
RING_INTERVAL = 90
BURST_START = 50
BURST_INTERVAL = 17
BURST_HITS, BURST_HITS_LOW_HP = 7, 12
PARTICLE_GATE_FRAMES = 12
PARTICLE_CHANCE = .45


MECHANISMS = (
    {'id': 'character:kukishinobu.skill', 'name': SKILL_NAME, 'phase': 'action / after_hit',
     'condition': '施放元素战技', 'effect': '消耗 30% 当前生命值（不低于 20%），造成雷元素伤害并展开越祓草轮',
     'implementation': 'gi_simulator.skills.kukishinobu.mechanics:skill_hp_cost'},
    {'id': 'character:kukishinobu.ring', 'name': RING_NAME, 'phase': 'periodic',
     'condition': '越祓草轮存在', 'effect': '每 1.5 秒造成雷元素战技伤害并治疗当前场上角色',
     'implementation': 'gi_simulator.skills.kukishinobu.mechanics:ring_tick'},
    {'id': 'character:kukishinobu.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '按生命值上限的雷元素伤害 7 次；施放时生命值不高于 50% 为 12 次（锁面板）',
     'implementation': 'gi_simulator.skills.kukishinobu.mechanics:burst_hits'},
    {'id': 'character:kukishinobu.a1', 'name': A1_NAME, 'phase': 'buffs',
     'condition': '突破一，久岐忍生命值不高于 50%', 'effect': '治疗加成提升 15%',
     'implementation': 'gi_simulator.skills.kukishinobu.mechanics:collect_buffs'},
    {'id': 'character:kukishinobu.a4', 'name': A4_NAME, 'phase': 'before_hit / action',
     'condition': '突破四，越祓雷草之轮', 'effect': '伤害追加元素精通 25%，草轮治疗追加元素精通 75%',
     'implementation': 'gi_simulator.skills.kukishinobu.mechanics:apply_hit_modifiers'},
    {'id': 'character:kukishinobu.c2', 'name': C2_NAME, 'phase': 'action',
     'condition': '二命', 'effect': '越祓草轮持续时间延长 3 秒',
     'implementation': 'gi_simulator.skills.kukishinobu.mechanics:build_effects'},
    {'id': 'character:kukishinobu.c4', 'name': C4_NAME, 'phase': 'after_hit',
     'condition': '四命，越祓草轮期间当前场上角色普攻、重击或下落命中，5 秒一次', 'effect': '造成久岐忍生命值上限 9.7% 的雷元素伤害',
     'implementation': 'gi_simulator.skills.kukishinobu.mechanics:after_hit'},
    {'id': 'character:kukishinobu.c6', 'name': C6_NAME, 'phase': 'on_health_events',
     'condition': '六命，生命值降至 25% 以下，60 秒一次', 'effect': '元素精通提升 150 点，持续 15 秒（免死部分不模拟）',
     'implementation': 'gi_simulator.skills.kukishinobu.mechanics:on_health_events'},
    {'id': 'character:kukishinobu.expire', 'name': '久岐忍状态到期', 'phase': 'expiry',
     'condition': '越祓草轮、四命或六命限频结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.kukishinobu.mechanics:expire_kuki'},
    {'id': 'character:kukishinobu.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.kukishinobu.definition:talent_level'},
)

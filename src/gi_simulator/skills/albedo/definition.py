"""阿贝多：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import ALBEDO
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = ALBEDO.character_id
ENERGY_MAX = 40

DEFINITION = CharacterDefinition.for_character(ALBEDO, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack_1': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_attack_2': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'geo', 'attack', 'skill'),
    'transient_blossom': DamageComponent('combat2', 'param2', 'geo', 'defense', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'geo', 'attack', 'burst'),
    'fatal_blossom': DamageComponent('combat3', 'param2', 'geo', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'skill_duration': ('combat2', 'param3'),
    'skill_cooldown': ('combat2', 'param4'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '创生法·拟造阳华'
BURST_NAME = '诞生式·大地之潮'
A1_NAME = '白垩色的威压'
A4_NAME = '瓶中人的天慧'
TALENT_NAMES = {'combat1': '西风剑术·白', 'combat2': SKILL_NAME, 'combat3': BURST_NAME,
                'passive1': A1_NAME, 'passive2': A4_NAME}
C1_NAME = '伊甸之花'
C2_NAME = '显生之宙'
C4_NAME = '神性之陨'
C6_NAME = '无垢之土'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
ISOTOMA_TERM = '阳华'
BLOSSOM_TERM = '刹那之花'
FATAL_BLOSSOM_TERM = '生灭之花'
RECKONING_TERM = '生灭计数'
TERMS = {
    ISOTOMA_TERM: ('talents', 'combat2'),
    BLOSSOM_TERM: ('talents', 'combat2'),
    FATAL_BLOSSOM_TERM: ('talents', 'combat3'),
    RECKONING_TERM: ('constellations', 'c2'),
}

# 描述与上游常量；validation.py 核对。
SKILL_DURATION = 30
SKILL_COOLDOWN = 4
BLOSSOM_ICD = 2
BURST_COOLDOWN = 12
FATAL_BLOSSOM_COUNT = 7
A1_DAMAGE_BONUS = 25
A4_EM = 125
A4_DURATION = 10
C1_ENERGY = 1.2
C2_DEF_RATIO = 0.3
C2_DURATION = 30
C2_MAX_STACKS = 4
C4_PLUNGE_BONUS = 30
C6_DAMAGE_BONUS = 17

# 按帧战斗（gcsim）：
# - 战技第 0 帧同时锁定初始、刹那之花与生灭之花面板，第 23 帧进 4 秒冷却，第 25 帧命中并生成持续 30 秒（1800 帧）的阳华
#   且重置刹那之花 2 秒（120 帧）间隔；刹那之花触发后 1 帧命中，命中时 67% 几率产 1 个岩元素微粒（1 秒冷却）。
# - 爆发第 74 帧进 12 秒冷却、第 77 帧扣 40 能量、第 75 帧初始命中（实时面板）并结算突破四与生灭之花判定；
#   阳华存在时生成 7 朵生灭之花，自第 145 帧起每 5 帧命中一朵（沿用阳华第 0 帧锁面板）；单目标第 1 朵必中，
#   其余 6 朵随机落在 0.5~9.5 米圆环内（爆炸半径 3 + 敌人半径 2 = 5 米），面积比 (5² − 0.5²) / (9.5² − 0.5²) = 11/40。
# - 四命 / 六命：阳华生成后第 18 帧起每 18 帧检查一次，为当前场上角色施加持续 1 秒（60 帧）的效果（四命为攻击修正，
#   六命为属性修正，满足结晶护盾或月笼时生效）。
# - 下落攻击：gcsim 中碰撞伤害固定在低空下落命中前 6 帧（第 31 帧）。
SKILL_HITMARK = 25
SKILL_DURATION_FRAMES = SKILL_DURATION * 60
BLOSSOM_DELAY_FRAMES = 1
PARTICLE_CHANCE = 0.67
PARTICLE_GATE_FRAMES = 60
BURST_HITMARK = 75
FATAL_BLOSSOM_FIRST_FRAME = 145
FATAL_BLOSSOM_INTERVAL = 5
FATAL_BLOSSOM_RANDOM_HIT = 11 / 40
FIELD_BUFF_INTERVAL = 18
FIELD_BUFF_DURATION = 1.0
PLUNGE_COLLISION_FRAME = 31
PLUNGE_PARAMS = frozenset(('collision',))

MECHANISMS = (
    {'id': 'character:albedo.skill', 'name': SKILL_NAME, 'phase': 'action / battle adapter',
     'condition': '施放元素战技',
     'effect': '第 0 帧锁定面板，第 25 帧造成 1U 岩元素伤害（钝击、无附着冷却）并生成持续 30 秒的阳华（重置刹那之花 2 秒间隔），'
               '第 23 帧进入 4 秒冷却；长按调整位置与晶台升降不模拟',
     'implementation': 'gi_simulator.skills.albedo.mechanics:build_effects'},
    {'id': 'character:albedo.transient_blossom', 'name': BLOSSOM_TERM, 'phase': 'on_party_damage / battle adapter',
     'condition': '阳华存在期间敌人受到非零伤害（不含阳华初始、爆发与生灭之花，每 2 秒至多一次）',
     'effect': '1 帧后以阳华第 0 帧锁定面板造成基于防御力的 1U 岩元素战技伤害（钝击、标准附着冷却）；命中时 67% 几率产 1 个岩元素微粒（1 秒冷却）',
     'implementation': 'gi_simulator.skills.albedo.mechanics:on_party_damage'},
    {'id': 'character:albedo.burst', 'name': BURST_NAME, 'phase': 'action / battle adapter',
     'condition': '施放元素爆发',
     'effect': '第 74 帧进 12 秒冷却、第 77 帧扣 40 能量、第 75 帧造成 1U 岩元素爆发伤害（钝击、与生灭之花共用附着冷却）；'
               '第 75 帧阳华存在时生成 7 朵生灭之花（第 145 帧起每 5 帧一朵，沿用阳华第 0 帧锁定面板；单目标第 1 朵必中，其余 6 朵各以 11/40 概率命中）',
     'implementation': 'gi_simulator.skills.albedo.mechanics:build_effects'},
    {'id': 'character:albedo.a1', 'name': A1_NAME, 'phase': 'before_hit', 'snapshot': 'live',
     'condition': '突破一，刹那之花命中生命值低于 50% 的敌人（由 AlbedoState.a1_enemy_below_half 显式声明，默认关闭）',
     'effect': '刹那之花造成的伤害提高 25%',
     'implementation': 'gi_simulator.skills.albedo.mechanics:before_hit'},
    {'id': 'character:albedo.a4', 'name': A4_NAME, 'phase': 'action / battle adapter',
     'condition': '突破四，施放诞生式·大地之潮（按帧战斗于第 75 帧结算）',
     'effect': '队伍中所有角色的元素精通提高 125 点，持续 10 秒',
     'implementation': 'gi_simulator.skills.albedo.mechanics:a4_effects'},
    {'id': 'character:albedo.c1', 'name': C1_NAME, 'phase': 'on_party_damage',
     'condition': '一命，刹那之花绽放时',
     'effect': '为阿贝多自身恢复 1.2 点元素能量',
     'implementation': 'gi_simulator.skills.albedo.mechanics:on_party_damage'},
    {'id': 'character:albedo.c2', 'name': C2_NAME, 'phase': 'on_party_damage / action / before_hit',
     'condition': '二命，刹那之花绽放叠加 1 层生灭计数（至多 4 层，共用 30 秒）；施放诞生式·大地之潮时清除所有层数',
     'effect': '每层使爆发伤害与生灭之花伤害提高等同于阿贝多防御力 30% 的附加基础伤害（按帧战斗中爆发初始与生灭之花分别在施放第 0 帧与第 75 帧读取防御力）',
     'implementation': 'gi_simulator.skills.albedo.mechanics:before_hit'},
    {'id': 'character:albedo.c4', 'name': C4_NAME, 'phase': 'buffs / battle adapter', 'snapshot': 'live',
     'condition': '四命，阳华领域中的当前场上角色（按帧战斗每 18 帧施加 1 秒效果）',
     'effect': '下落攻击伤害提高 30%',
     'implementation': 'gi_simulator.skills.albedo.mechanics:collect_buffs'},
    {'id': 'character:albedo.c6', 'name': C6_NAME, 'phase': 'buffs / battle adapter',
     'condition': '六命，阳华领域中的当前场上角色受结晶护盾庇护或存在月笼时（按帧战斗每 18 帧施加 1 秒效果）',
     'effect': '造成的伤害提高 17%',
     'implementation': 'gi_simulator.skills.albedo.mechanics:collect_buffs'},
)

"""哥伦比娅：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import COLUMBINA

CHARACTER_ID = COLUMBINA.character_id
ENERGY_MAX = 60

# 引力干涉与月露涤荡是直接月曜伤害，在 mechanics 中标记 reaction_damage，damage_type 为 None。
DEFINITION = CharacterDefinition.for_character(COLUMBINA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'hydro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'hydro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'hydro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param4', 'hydro', 'attack', 'charged'),
    'moondew_cleanse': DamageComponent('combat1', 'param6', 'dendro', 'hp', None),
    'plunge_collision': DamageComponent('combat1', 'param7', 'hydro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'hydro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'hydro', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'hydro', 'hp', 'skill'),
    'ripple': DamageComponent('combat2', 'param2', 'hydro', 'hp', 'skill'),
    'gravity_lc': DamageComponent('combat2', 'param3', 'electro', 'hp', None),
    'gravity_lb': DamageComponent('combat2', 'param4', 'dendro', 'hp', None),
    'gravity_lcr': DamageComponent('combat2', 'param5', 'geo', 'hp', None),
    'burst': DamageComponent('combat3', 'param1', 'hydro', 'hp', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'gravity_max': ('combat2', 'param8'),
    'ripple_duration': ('combat2', 'param9'),
    'skill_cooldown': ('combat2', 'param10'),
    'domain_bonus': ('combat3', 'param2'),
    'domain_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '万古潮汐'
BURST_NAME = '她的乡愁'
A1_NAME = '月亮诱发的疯狂'
A4_NAME = '新月自己的法则'
LUNAR_PASSIVE_NAME = '月兆祝赐·借汝月光'
TALENT_NAMES = {'combat1': '月露泼降', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME, 'passive3': LUNAR_PASSIVE_NAME}
C1_NAME = '遍照花海，隐入群山'
C2_NAME = '为夜增辉，与君遥伴'
C4_NAME = '花岚云翳，山岩树影'
C6_NAME = '夜昏且暗，且随月光'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
RIPPLE_NAME = '引力涟漪'
INTERFERENCE_NAME = '引力干涉'
DOMAIN_NAME = '月之领域'
MOONDEW_NAME = '月露涤荡'
A1_BUFF_NAME = '月诱'
C2_BUFF_NAME = '皎辉'
TERMS = {RIPPLE_NAME: ('talents', 'combat2'), INTERFERENCE_NAME: ('talents', 'passive1'),
         DOMAIN_NAME: ('talents', 'combat3'), MOONDEW_NAME: ('talents', 'combat1'),
         A1_BUFF_NAME: ('talents', 'passive1'), C2_BUFF_NAME: ('constellations', 'c2')}

# 天赋与命座描述中的数值（百分点、层数或秒）；validation.py 核对描述。
MOONDEW_HITS = 3
GRAVITY_LB_HITS = 5
A1_CRIT_RATE = 5
A1_DURATION = 10
A1_MAX_STACKS = 3
LUNAR_BASE_PER_1000_HP = .2
LUNAR_BASE_MAX = 7
C1_INTERVAL = 15
C1_ENERGY = 6
C1_SHIELD_HP = 12
C1_SHIELD_DURATION = 8
C2_GRAVITY_RATE = 34
C2_HP = 40
C2_DURATION = 8
C2_ATTACK_HP = 1
C2_MASTERY_HP = .35
C2_DEFENSE_HP = 1
C4_ENERGY = 4
C4_INTERVAL = 15
C4_FLAT_HP = {'lc': 12.5, 'lb': 2.5, 'lcr': 12.5}
A4_EXTRA_HIT_CHANCE = .33
A4_MOONRIDGE_DEW = 3
A4_MOONRIDGE_WINDOW = 18
C6_CRIT_DAMAGE = 80
C6_DURATION = 8
# 命座擢升（累计）：一命 1.5%、二命 7%、三命 1.5%、四命 1.5%、五命 1.5%、六命 7%。
CONSTELLATION_ELEVATION = (0, 1.5, 8.5, 10, 11.5, 13, 20)

LUNAR_TYPES = ('lc', 'lb', 'lcr')
LUNAR_OF_TYPE = {'lc': 'lunar_charged', 'lb': 'lunar_bloom', 'lcr': 'lunar_crystallize'}
ELEMENTS_OF_TYPE = {'lc': ('electro', 'hydro'), 'lb': ('dendro', 'hydro'), 'lcr': ('geo', 'hydro')}

# 按帧战斗（gcsim）：战技第 21 帧命中并唤出引力涟漪（持续 25 秒），之后每 117 帧一次持续伤害；涟漪命中产球
# 3 秒一次（67% 1 个、33% 2 个水元素微粒）。月曜反应触发或伤害使引力值在 2 秒内每 3 帧增加 0.5（二命 ×1.34），
# 达到上限触发引力干涉：月感电 / 月结晶第 43 帧，月绽放 5 段第 51/56/62/71/82 帧（另飞行 20 帧）。
# 爆发第 110 帧命中，第 86 帧展开月之领域（持续 20 秒）。月露涤荡三段在第 62/70/92 帧。
SKILL_FRAME = 21
RIPPLE_FIRST = 21 + 117
RIPPLE_INTERVAL = 117
GRAVITY_WINDOW_FRAMES = 120
GRAVITY_STEP_FRAMES = 3
GRAVITY_PER_STEP = .5
DOMAIN_START_FRAME = 86
PARTICLE_GATE_FRAMES = 180
PARTICLE_SINGLE_CHANCE = .67


def elevation(cons):
    return CONSTELLATION_ELEVATION[max(0, min(6, cons))]


MECHANISMS = (
    {'id': 'character:columbina.lunar_enable', 'name': LUNAR_PASSIVE_NAME, 'phase': 'reaction_capabilities',
     'condition': '哥伦比娅在队伍中',
     'effect': '感电 / 绽放 / 水元素结晶转为月感电 / 月绽放 / 月结晶；哥伦比娅计为月兆角色，队伍月兆提升一级',
     'implementation': 'gi_simulator.skills.columbina.mechanics:reaction_capabilities'},
    {'id': 'character:columbina.lunar_base', 'name': '月曜反应基础伤害提升', 'phase': 'prepare_reaction_damage',
     'condition': '队伍角色造成月曜反应伤害', 'effect': '基于哥伦比娅生命值上限，每 1000 点提升 0.2% 基础伤害，至多 7%',
     'implementation': 'gi_simulator.skills.columbina.mechanics:prepare_reaction_damage'},
    {'id': 'character:columbina.ripple', 'name': RIPPLE_NAME, 'phase': 'action / periodic',
     'condition': '施放元素战技（涟漪已存在时只刷新持续时间）', 'effect': '持续二十五秒，每 117 帧造成按生命值上限计算的水元素伤害',
     'implementation': 'gi_simulator.skills.columbina.mechanics:build_effects'},
    {'id': 'character:columbina.gravity', 'name': '引力值', 'phase': 'on_event / on_reaction_damage',
     'condition': '引力涟漪存在期间，队伍触发月曜反应或造成月曜反应伤害',
     'effect': '两秒内每秒积攒 10 点引力值（二命 +34%），记入最近一次月曜反应的类型；达到 60 点触发引力干涉',
     'implementation': 'gi_simulator.skills.columbina.mechanics:gain_gravity'},
    {'id': 'character:columbina.interference', 'name': INTERFERENCE_NAME, 'phase': 'action',
     'condition': '引力值达到上限（一命：施放战技时立即触发，15 秒一次）',
     'effect': '按积攒最多的类型造成直接月感电、5 段直接月绽放或直接月结晶伤害（按生命值上限计算）',
     'implementation': 'gi_simulator.skills.columbina.mechanics:interference'},
    {'id': 'character:columbina.moondew', 'name': MOONDEW_NAME, 'phase': 'action',
     'condition': '拥有草露时进行重击', 'effect': '消耗一枚草露，造成三段按生命值上限计算的直接月绽放伤害',
     'implementation': 'gi_simulator.skills.columbina.mechanics:build_effects'},
    {'id': 'character:columbina.domain', 'name': DOMAIN_NAME, 'phase': 'action / prepare_reaction_damage',
     'condition': '施放元素爆发后 20 秒内（单目标：角色始终位于领域中）', 'effect': '月曜反应伤害提升',
     'implementation': 'gi_simulator.skills.columbina.mechanics:prepare_reaction_damage'},
    {'id': 'character:columbina.a1', 'name': A1_NAME, 'phase': 'action / buffs',
     'condition': '突破一，触发引力干涉', 'effect': '哥伦比娅暴击率提升 5%，持续 10 秒，至多 3 层',
     'implementation': 'gi_simulator.skills.columbina.mechanics:collect_buffs'},
    {'id': 'character:columbina.a4_extra', 'name': f'{A4_NAME}·额外攻击', 'phase': 'reaction_extra_hit',
     'condition': '突破四，月之领域存在（单目标：角色始终位于领域中）',
     'effect': '雷暴云雷击、月笼谐奏的每次攻击有 33% 概率额外进行一次',
     'implementation': 'gi_simulator.skills.columbina.mechanics:reaction_extra_hit'},
    {'id': 'character:columbina.a4_dew', 'name': f'{A4_NAME}·山月草露', 'phase': 'battle',
     'condition': '突破四，月之领域中触发月绽放反应', 'effect': '为队伍提供一枚山月草露，每 18 秒至多 3 枚',
     'implementation': 'gi_simulator.skills.columbina.battle:on_event'},
    {'id': 'character:columbina.c1', 'name': C1_NAME, 'phase': 'action',
     'condition': '一命：施放战技时立即触发一次引力干涉（15 秒一次）；满辉时按类型提供额外效果',
     'effect': '月感电：当前场上角色恢复 6 点能量；月结晶：雨海护盾（只保护哥伦比娅自身）；月绽放：抗打断（不模拟）',
     'implementation': 'gi_simulator.skills.columbina.mechanics:interference'},
    {'id': 'character:columbina.c2', 'name': C2_NAME, 'phase': 'action / buffs',
     'condition': '二命，触发引力干涉', 'effect': '引力值积攒速度提升 34%；生命值上限提升 40%，持续 8 秒；满辉时当前场上角色按类型获得攻击力 / 元素精通 / 防御力',
     'implementation': 'gi_simulator.skills.columbina.mechanics:collect_buffs'},
    {'id': 'character:columbina.c4', 'name': C4_NAME, 'phase': 'action / before_hit',
     'condition': '四命，触发引力干涉，15 秒一次', 'effect': '恢复 4 点能量，本次引力干涉伤害提升（生命值上限 12.5% / 2.5% / 12.5%）',
     'implementation': 'gi_simulator.skills.columbina.mechanics:interference'},
    {'id': 'character:columbina.c6', 'name': C6_NAME, 'phase': 'on_event / buffs',
     'condition': '六命，月之领域中触发月曜反应', 'effect': '八秒内全队对应元素伤害的暴击伤害提升 80%',
     'implementation': 'gi_simulator.skills.columbina.mechanics:on_event'},
    {'id': 'character:columbina.elevation', 'name': '命座擢升', 'phase': 'prepare_reaction_damage',
     'condition': '一至六命', 'effect': '全队月曜反应伤害擢升，累计 1.5% / 8.5% / 10% / 11.5% / 13% / 20%',
     'implementation': 'gi_simulator.skills.columbina.mechanics:prepare_reaction_damage'},
    {'id': 'character:columbina.expire', 'name': '哥伦比娅状态到期', 'phase': 'expiry',
     'condition': '引力涟漪、月之领域、月诱、皎辉、六命或限频结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.columbina.mechanics:expire_columbina'},
    {'id': 'character:columbina.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.columbina.definition:talent_level'},
)

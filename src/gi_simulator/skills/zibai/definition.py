"""兹白：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import ZIBAI

CHARACTER_ID = ZIBAI.character_id
ENERGY_MAX = 60

# 「月转时隙」模式的普攻与重击按元素战技等级计算（上游 combat2 param6~12），伤害类型仍为普攻 / 重击。
# 直接月结晶伤害（模式第四段额外伤害、灵驹飞踏第二段、爆发第二段）在 mechanics 中标记 reaction_damage，
# damage_type 为 None。gcsim 的模式普攻与第四段额外伤害按普攻等级取倍率，本项目按上游参数所属的战技等级。
DEFINITION = CharacterDefinition.for_character(ZIBAI, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack_hit_1': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_attack_hit_2': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'phase_normal_attack_1': DamageComponent('combat2', 'param6', 'geo', 'defense', 'normal'),
    'phase_normal_attack_2': DamageComponent('combat2', 'param7', 'geo', 'defense', 'normal'),
    'phase_normal_attack_3_hit_1': DamageComponent('combat2', 'param8', 'geo', 'defense', 'normal'),
    'phase_normal_attack_3_hit_2': DamageComponent('combat2', 'param9', 'geo', 'defense', 'normal'),
    'phase_normal_attack_4': DamageComponent('combat2', 'param10', 'geo', 'defense', 'normal'),
    'phase_charged_attack_hit_1': DamageComponent('combat2', 'param11', 'geo', 'defense', 'charged'),
    'phase_charged_attack_hit_2': DamageComponent('combat2', 'param12', 'geo', 'defense', 'charged'),
    'phase_extra': DamageComponent('combat2', 'param3', 'geo', 'defense', None),
    'stride_1': DamageComponent('combat2', 'param1', 'geo', 'defense', 'skill'),
    'stride_2': DamageComponent('combat2', 'param2', 'geo', 'defense', None),
    'burst_1': DamageComponent('combat3', 'param1', 'geo', 'defense', 'burst'),
    'burst_2': DamageComponent('combat3', 'param2', 'geo', 'defense', None),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'phase_duration': ('combat2', 'param4'),
    'skill_cooldown': ('combat2', 'param5'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '天地忽然身'
BURST_NAME = '三垣威仪法'
A1_NAME = '月下素娥降仙'
A4_NAME = '叠嶂峦岫出云'
LUNAR_PASSIVE_NAME = '月兆祝赐·浮明若流'
TALENT_NAMES = {'combat1': '金铗点桂', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME, 'passive3': LUNAR_PASSIVE_NAME}
C1_NAME = '出勃然而入寥然'
C2_NAME = '化于生而死于尸'
C4_NAME = '魂魄往而身从之'
C6_NAME = '天地忽如一远行'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
PHASE_NAME = '月转时隙'
RADIANCE_NAME = '时隙浮光'
STRIDE_NAME = '灵驹飞踏'
DESCENT_NAME = '太阴降'
SPLENDOR_NAME = '月涣华'
TERMS = {PHASE_NAME: ('talents', 'combat2'), RADIANCE_NAME: ('talents', 'combat2'),
         STRIDE_NAME: ('talents', 'combat2'), DESCENT_NAME: ('talents', 'passive1'),
         SPLENDOR_NAME: ('constellations', 'c4')}

# 天赋与命座描述中的数值（百分点、点数或秒）；validation.py 核对描述。
BURST_EXTENSION = 1.7
A1_DURATION = 4
A1_DEFENSE_RATIO = 60
A4_GEO_DEFENSE = 15
A4_HYDRO_MASTERY = 60
LUNAR_BASE_PER_100 = .7
LUNAR_BASE_MAX = 14
C1_RADIANCE = 100
C1_STRIDES = 5
C1_BONUS = 220
C2_BONUS = 30
C2_DEFENSE_RATIO = 550
C4_RATIO = 250
C6_RATE = 50
C6_ELEVATION_PER_POINT = 1.6
C6_DURATION = 3

# 「时隙浮光」（本地描述只写机制，数值按 gcsim）：上限 100；施放灵驹飞踏消耗 70；模式中每秒 10 点（gcsim 每 6 帧 1 点，
# 自战技第 18 帧起）；模式普攻命中 5 点（0.5 秒一次）；队伍触发月结晶 35 点（4 秒一次，施放灵驹飞踏重置）。
# 灵驹飞踏每次模式至多 4 次（一命 5 次）。
MAX_RADIANCE = 100
STRIDE_COST = 70
RADIANCE_TICK = 1
RADIANCE_TICK_FRAMES = 6
RADIANCE_NORMAL_HIT = 5
RADIANCE_NORMAL_GATE_FRAMES = 30
RADIANCE_LUNAR = 35
RADIANCE_LUNAR_GATE_FRAMES = 240
STRIDES = 4
# 按帧战斗（gcsim）：战技第 18 帧进入模式（模式 15 秒，即施放后 918 帧结束），冷却在第 18 帧开始；
# 模式普攻与灵驹飞踏命中产球：67% 概率 1 个岩元素微粒，成功后 2 秒内不再产球（失败不进入冷却）；
# 四命「月涣华」持续 30 秒。
PHASE_START_FRAME = 18
PARTICLE_CHANCE = .67
PARTICLE_GATE_FRAMES = 120
C4_DURATION = 30

LUNAR_CRYSTALLIZE = 'lunar_crystallize'


MECHANISMS = (
    {'id': 'character:zibai.lunar_enable', 'name': LUNAR_PASSIVE_NAME, 'phase': 'reaction_capabilities',
     'condition': '兹白在队伍中', 'effect': '队伍的水元素结晶转为月结晶；兹白计为月兆角色，队伍月兆提升一级',
     'implementation': 'gi_simulator.skills.zibai.mechanics:reaction_capabilities'},
    {'id': 'character:zibai.lunar_base', 'name': '月结晶基础伤害提升', 'phase': 'prepare_reaction_damage',
     'condition': '队伍角色造成月结晶伤害（含直接月结晶）',
     'effect': '基于兹白防御力，每 100 点提升 0.7% 基础伤害，至多 14%',
     'implementation': 'gi_simulator.skills.zibai.mechanics:prepare_reaction_damage'},
    {'id': 'character:zibai.phase_shift', 'name': PHASE_NAME, 'phase': 'action / resolve_action',
     'condition': '施放元素战技天地忽然身',
     'effect': '15 秒内普攻与重击转为按战技等级、基于防御力的岩元素伤害，元素战技替换为灵驹飞踏；离场或灵驹飞踏用尽时结束',
     'implementation': 'gi_simulator.skills.zibai.mechanics:enter_phase'},
    {'id': 'character:zibai.radiance', 'name': RADIANCE_NAME, 'phase': 'battle adapter',
     'condition': '处于月转时隙：每秒、模式普攻命中（0.5 秒一次）、队伍触发月结晶（4 秒一次，施放灵驹飞踏重置）',
     'effect': '分别获得 10 / 5 / 35 点时隙浮光，至多 100 点',
     'implementation': 'gi_simulator.skills.zibai.mechanics:add_radiance'},
    {'id': 'character:zibai.gleam_extra', 'name': '月转时隙·月兆·满辉', 'phase': 'action',
     'condition': '处于月转时隙，队伍月兆为满辉，普攻第四段',
     'effect': '额外造成一次直接月结晶伤害（1U 岩元素附着）',
     'implementation': 'gi_simulator.skills.zibai.mechanics:build_effects'},
    {'id': 'character:zibai.stride', 'name': STRIDE_NAME, 'phase': 'action',
     'condition': '月转时隙中施放元素战技，需要至少 70 点时隙浮光',
     'effect': '消耗 70 点时隙浮光，造成岩元素战技伤害与一次直接月结晶伤害；施放次数达到上限时模式结束',
     'implementation': 'gi_simulator.skills.zibai.mechanics:stride'},
    {'id': 'character:zibai.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '岩元素爆发伤害与一次直接月结晶伤害；处于月转时隙时模式延长 1.7 秒',
     'implementation': 'gi_simulator.skills.zibai.mechanics:build_effects'},
    {'id': 'character:zibai.a1', 'name': A1_NAME, 'phase': 'action / on_reaction_state / before_hit',
     'condition': '突破一；施放天地忽然身或队伍触发月笼谐奏后 4 秒内',
     'effect': '灵驹飞踏第二段伤害提升兹白防御力的 60%（二命且满辉时为 550%）',
     'implementation': 'gi_simulator.skills.zibai.mechanics:apply_hit_modifiers'},
    {'id': 'character:zibai.a4', 'name': A4_NAME, 'phase': 'buffs',
     'condition': '突破四', 'effect': '每名其他岩元素角色使防御力提升 15%，每名其他水元素角色使元素精通提升 60 点',
     'implementation': 'gi_simulator.skills.zibai.mechanics:collect_buffs'},
    {'id': 'character:zibai.c1', 'name': C1_NAME, 'phase': 'action / before_hit',
     'condition': '一命',
     'effect': '施放天地忽然身后获得 100 点时隙浮光，灵驹飞踏至多 5 次；每次进入模式后首次灵驹飞踏的第二段月结晶伤害提升 220%',
     'implementation': 'gi_simulator.skills.zibai.mechanics:apply_hit_modifiers'},
    {'id': 'character:zibai.c2', 'name': C2_NAME, 'phase': 'prepare_reaction_damage',
     'condition': '二命，处于月转时隙', 'effect': '队伍角色的月结晶伤害提升 30%；满辉时强化突破一',
     'implementation': 'gi_simulator.skills.zibai.mechanics:prepare_reaction_damage'},
    {'id': 'character:zibai.c4', 'name': C4_NAME, 'phase': 'after_hit / before_hit / keep_combo',
     'condition': '四命，处于月转时隙',
     'effect': '普攻段数不会重置；灵驹飞踏命中后获得月涣华，下一次普攻第四段额外伤害变为原本的 250%',
     'implementation': 'gi_simulator.skills.zibai.mechanics:after_own_hit'},
    {'id': 'character:zibai.c6', 'name': C6_NAME, 'phase': 'action / prepare_reaction_damage',
     'condition': '六命，处于月转时隙',
     'effect': '时隙浮光获取效率提升 50%；灵驹飞踏消耗全部时隙浮光，超过 70 点的部分每点使本次与 3 秒内兹白的月结晶伤害擢升 1.6%',
     'implementation': 'gi_simulator.skills.zibai.mechanics:prepare_reaction_damage'},
    {'id': 'character:zibai.expire', 'name': '兹白状态到期', 'phase': 'expiry',
     'condition': '月转时隙、太阴降、月涣华、六命擢升结束；或兹白离场', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.zibai.mechanics:expire_zibai'},
    {'id': 'character:zibai.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.zibai.definition:talent_level'},
)

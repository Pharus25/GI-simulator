"""希诺宁：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import XILONEN

CHARACTER_ID = XILONEN.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(XILONEN, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2_1': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_2_2': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param7', 'none', 'defense', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'none', 'defense', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'none', 'defense', 'plunge'),
    'roller_attack_1': DamageComponent('combat1', 'param10', 'geo', 'defense', 'normal', nightsoul=True),
    'roller_attack_2': DamageComponent('combat1', 'param11', 'geo', 'defense', 'normal', nightsoul=True),
    'roller_attack_3': DamageComponent('combat1', 'param12', 'geo', 'defense', 'normal', nightsoul=True),
    'roller_attack_4': DamageComponent('combat1', 'param13', 'geo', 'defense', 'normal', nightsoul=True),
    'skill': DamageComponent('combat2', 'param1', 'geo', 'defense', 'skill', nightsoul=True),
    'burst': DamageComponent('combat3', 'param1', 'geo', 'defense', 'burst', nightsoul=True),
    'burst_beat': DamageComponent('combat3', 'param5', 'geo', 'defense', 'burst', nightsoul=True),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'sampler_shred': ('combat2', 'param2'),
    'sampler_duration': ('combat2', 'param3'),
    'time_limit': ('combat2', 'param4'),
    'nightsoul_max': ('combat2', 'param5'),
    'skill_cooldown': ('combat2', 'param6'),
    'rhythm_heal_def': ('combat3', 'param2'),
    'rhythm_heal_flat': ('combat3', 'param3'),
    'rhythm_duration': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param6'),
    'burst_energy': ('combat3', 'param7'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '音火锻淬'
BURST_NAME = '豹烈律动！'
A1_NAME = '四境四象回声'
A4_NAME = '便携铠装护层'
TALENT_NAMES = {'combat1': '锐锋攫猎', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '献予慵眠的休假日'
C2_NAME = '献予灼原的五重奏'
C4_NAME = '献予午后的花之梦'
C6_NAME = '献予永夜的狂欢舞'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
C4_BUFF_NAME = '荣花之赐'
C6_BUFF_NAME = '永夜的祝福'
SAMPLER_NAME = '源音采样'
ROLLER_NAME = '刃轮巡猎'
TERMS = {SAMPLER_NAME: ('talents', 'combat2'), ROLLER_NAME: ('talents', 'combat1'), '欢兴': ('talents', 'combat3'),
         '燥烈': ('talents', 'combat3'), C4_BUFF_NAME: ('constellations', 'c4'), C6_BUFF_NAME: ('constellations', 'c6')}

SKILL_NIGHTSOUL = 45
A1_NIGHTSOUL = 35
A1_INTERVAL = .1
A1_BONUS = 30
A4_DEFENSE = 20
A4_DURATION = 15
A4_INTERVAL = 14
C1_CONSUMPTION = 30  # 夜魂值消耗降低 30%
C1_TIME_LIMIT = 45   # 时间限制延长 45%
C4_DEFENSE = 65     # 荣花之赐：伤害提升希诺宁防御力的 65%
C4_STACKS = 6
C4_DURATION = 15
C4_DAMAGE_TYPES = ('normal', 'charged', 'plunge')
C6_DEFENSE = 300    # 永夜的祝福：夜魂加持下的普攻与下落伤害提升防御力的 300%
C6_DURATION = 5
C6_INTERVAL = 15
C6_HEAL_DEFENSE = 120
C6_HEAL_INTERVAL = 1.5
C6_HEALS = 3        # gcsim：获得后第 90、180、270 帧治疗，「永夜的祝福」已结束则不治疗
C6_DAMAGE_TYPES = ('normal', 'plunge')
C2_BONUSES = {'geo': {'damage_bonus': 50}, 'pyro': {'attack_percent': 45}, 'hydro': {'hp_percent': 45},
              'cryo': {'crit_damage': 60}}

# 按帧战斗（gcsim）：夜魂加持期间每 6 帧消耗 0.5 点夜魂值，耗尽或 9 秒时间限制到达时结束，退场或再次施放战技也结束；
# 结束时战技进入 7 秒冷却。采样减抗每 18 帧施加一次 60 帧的效果：夜魂加持期间（且有未转化的采样时）为岩元素，
# 夜魂值达到上限后 15 秒内为全部采样元素。战技命中产 4 个岩元素微粒；「欢兴」第 185 帧起共治疗 8 次。
DRAIN_INTERVAL = 6
DRAIN_PER_TICK = .5
SAMPLER_INTERVAL = 18
SAMPLER_LINGER = 1
RHYTHM_FIRST = 185
RHYTHM_LAST = 805
RHYTHM_TICKS = 8
# gcsim：夜魂加持中冲刺消耗 5 点夜魂值，冲刺中跳跃消耗 20 点（一命同样降低 30%）；本地数据没有这两个数值。
DASH_NIGHTSOUL = 5
DASH_JUMP_NIGHTSOUL = 20
PARTICLE_GATE_FRAMES = 30
PARTICLES = 4


MECHANISMS = (
    {'id': 'character:xilonen.blessing', 'name': '夜魂加持', 'phase': 'action / battle',
     'condition': '施放音火锻淬', 'effect': '获得 45 点夜魂值进入夜魂加持，普通攻击转为刃轮巡猎（防御力岩元素伤害）',
     'implementation': 'gi_simulator.skills.xilonen.mechanics:enter_blessing'},
    {'id': 'character:xilonen.samplers', 'name': SAMPLER_NAME, 'phase': 'battle',
     'condition': '夜魂加持期间（岩元素采样），或夜魂值达到上限后 15 秒（全部采样）', 'effect': '附近敌人对应元素抗性降低',
     'implementation': 'gi_simulator.skills.xilonen.mechanics:sampler_effects'},
    {'id': 'character:xilonen.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '岩元素伤害；转化采样至少两枚时「欢兴」治疗当前场上角色，否则「燥烈」追加两次节拍伤害',
     'implementation': 'gi_simulator.skills.xilonen.mechanics:build_effects'},
    {'id': 'character:xilonen.a1', 'name': A1_NAME, 'phase': 'before_hit / after_hit',
     'condition': '突破一，夜魂加持期间的普通攻击与下落攻击', 'effect': '转化采样至少两枚：命中获得 35 点夜魂值（0.1 秒一次）；否则伤害提升 30%',
     'implementation': 'gi_simulator.skills.xilonen.mechanics:after_hit'},
    {'id': 'character:xilonen.a4', 'name': A4_NAME, 'phase': 'after_hit / on_event',
     'condition': '突破四，夜魂值达到上限（14 秒一次）；队伍触发夜魂迸发', 'effect': '触发一次夜魂迸发；防御力提升 20%，持续 15 秒',
     'implementation': 'gi_simulator.skills.xilonen.mechanics:on_event'},
    {'id': 'character:xilonen.c1', 'name': C1_NAME, 'phase': 'battle',
     'condition': '一命', 'effect': '夜魂值消耗降低 30%，时间限制延长 45%（抗打断不模拟）',
     'implementation': 'gi_simulator.skills.xilonen.mechanics:time_limit'},
    {'id': 'character:xilonen.c2', 'name': C2_NAME, 'phase': 'buffs',
     'condition': '二命，采样激活', 'effect': '岩元素采样始终激活；同元素角色获得增伤 / 攻击力 / 生命值 / 暴伤（雷元素回能不模拟）',
     'implementation': 'gi_simulator.skills.xilonen.mechanics:collect_buffs'},
    {'id': 'character:xilonen.c4', 'name': C4_NAME, 'phase': 'action / before_hit',
     'condition': '四命，施放音火锻淬', 'effect': f'全队获得{C4_BUFF_NAME} 15 秒：普攻、重击、下落伤害提升希诺宁防御力的 65%，每名角色 6 次',
     'implementation': 'gi_simulator.skills.xilonen.mechanics:apply_c4'},
    {'id': 'character:xilonen.c6', 'name': C6_NAME, 'phase': 'battle / before_hit',
     'condition': '六命，夜魂加持中的希诺宁在场上冲刺、腾跃、普通攻击、下落攻击（15 秒一次）',
     'effect': f'{C6_BUFF_NAME} 5 秒：夜魂值不消耗、时间限制顺延；夜魂性质的普攻与下落伤害提升防御力的 300%；每 1.5 秒治疗全队',
     'implementation': 'gi_simulator.skills.xilonen.mechanics:apply_c6'},
    {'id': 'character:xilonen.expire', 'name': '希诺宁状态到期', 'phase': 'expiry',
     'condition': '夜魂加持时间限制、采样、突破限频、防御力提升、荣花之赐、永夜的祝福或其限频结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.xilonen.mechanics:expire_xilonen'},
    {'id': 'character:xilonen.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.xilonen.definition:talent_level'},
)

"""卡齐娜：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import KACHINA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = KACHINA.character_id
ENERGY_MAX = 70

C6_NAME = '这一次，我一定要赢'
C6_MULTIPLIER = 200

# 冲天转转搭乘伤害（combat2.param1）与独立伤害（combat2.param2）均为基于防御力的岩元素战技伤害，且具有夜魂性质。
# 爆发（combat3.param1）不具有夜魂性质；六命（c6_blast）为固定 200% 防御力岩元素范围伤害（无战技/爆发伤害类型）。
DEFINITION = CharacterDefinition.for_character(KACHINA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2_hit_1': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_2_hit_2': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'twirly_ride': DamageComponent('combat2', 'param1', 'geo', 'defense', 'skill', nightsoul=True),
    'twirly_independent': DamageComponent('combat2', 'param2', 'geo', 'defense', 'skill', nightsoul=True),
    'burst': DamageComponent('combat3', 'param1', 'geo', 'defense', 'burst'),
    'c6_blast': DamageComponent(None, None, 'geo', 'defense', None, fixed_multiplier=C6_MULTIPLIER, name=C6_NAME),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'nightsoul_max': ('combat2', 'param3'),
    'skill_cooldown': ('combat2', 'param4'),
    'burst_duration': ('combat3', 'param2'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '出击，冲天转转！'
BURST_NAME = '现在，认真时间！'
A1_NAME = '山的回声'
A4_NAME = '坚岩之重'
TALENT_NAMES = {
    'combat1': '嵴之啮咬',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}

C1_NAME = '晶片，也是一种宝石'
C2_NAME = '不能少了…冲天转转'
C4_NAME = '敌人越多，越要小心'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}

TWIRLY_NAME = '冲天转转'
FIELD_NAME = '超级钻钻领域'
TERMS = {
    TWIRLY_NAME: ('talents', 'combat2'),
    '夜魂加持': ('talents', 'combat2'),
    FIELD_NAME: ('talents', 'combat3'),
}

# 上游描述中的数值（百分点、点数或秒）；validation.py 核对描述。
NIGHTSOUL_INITIAL = 60.0
A1_GEO_BONUS = 20
A1_DURATION = 12.0
A4_DEF_RATIO = 20
C1_ENERGY = 3
C1_ENERGY_COOLDOWN = 5.0
C2_NIGHTSOUL = 20.0
# 四命按单目标模拟器计 1 名敌人，防御力提升 8%（2/3/4 名为 12%/16%/20%）。
C4_DEFENSE_SINGLE = 8
C6_COOLDOWN = 5.0

# 夜魂值消耗来源：KQM Kachina Quick Guide (https://keqingmains.com/q/kachina-quickguide/) 指出独立冲天转转每次加持共 6 次冲击（60 点夜魂值耗尽，即每次 10 点）；
# 搭乘普攻每次冲击消耗 10 点夜魂值（移动/攀爬消耗与燃素机制不在本模拟器建模）。
NIGHTSOUL_COST_PER_SLAM = 10.0

# ellen.wiki：独立冲天转转每 2 秒冲击一次；0~1 个岩微粒/次/0.2s（1:2，即 2/3 概率产 1 个）；
# 独立与搭乘共用 1U / 3 hits / 2.5s 标准 ICD；爆发与六命均 1U 独立附着。
TWIRLY_INTERVAL_FRAMES = 120
PARTICLE_GATE_FRAMES = 12
PARTICLE_CHANCE = 2 / 3

# gcsim 无卡齐娜：普攻与重击帧借用托马（四星长柄，四段普攻，二段多段命中参考香菱/托马），下落借用香菱，
# 战技与爆发动作帧参考希诺宁等，全部在 timings.json 标为 provisional=true。

MECHANISMS = (
    {'id': 'character:kachina.skill', 'name': SKILL_NAME, 'phase': 'action / battle adapter',
     'condition': '点按召唤独立冲天转转，长按召唤并搭乘；冲天转转存在时再按战技切换搭乘/脱离（不再进入冷却）',
     'effect': '获得 60 点夜魂值并进入夜魂加持；独立冲天转转每 2 秒冲击地面，搭乘时普攻改为冲击地面，每次消耗 10 点夜魂值，耗尽时结束加持并消失',
     'implementation': 'gi_simulator.skills.kachina.mechanics:build_effects'},
    {'id': 'character:kachina.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发',
     'effect': '基于防御力造成岩元素范围伤害，并展开持续 12 秒的超级钻钻领域',
     'implementation': 'gi_simulator.skills.kachina.mechanics:build_effects'},
    {'id': 'character:kachina.a1', 'name': A1_NAME, 'phase': 'on_event / buffs',
     'condition': '突破一，队伍触发「夜魂迸发」后 12 秒内',
     'effect': '卡齐娜获得 20% 岩元素伤害加成',
     'implementation': 'gi_simulator.skills.kachina.mechanics:on_nightsoul_burst'},
    {'id': 'character:kachina.a4', 'name': A4_NAME, 'phase': 'before_hit',
     'condition': '突破四，冲天转转（搭乘或独立）造成伤害时',
     'effect': '基础伤害提高卡齐娜当前防御力的 20%',
     'snapshot': 'live',
     'implementation': 'gi_simulator.skills.kachina.mechanics:apply_hit_modifiers'},
    {'id': 'character:kachina.c1', 'name': C1_NAME, 'phase': 'battle cast / on_event',
     'condition': '一命，搭乘或脱离冲天转转时；队伍角色获取结晶晶片或触发月结晶反应时（每 5 秒至多一次）',
     'effect': '拾取附近结晶晶片；为卡齐娜恢复 3 点元素能量',
     'implementation': 'gi_simulator.skills.kachina.mechanics:on_crystallize_event'},
    {'id': 'character:kachina.c2', 'name': C2_NAME, 'phase': 'action',
     'condition': '二命，施放元素爆发时',
     'effect': '恢复 20 点夜魂值；若场上没有冲天转转，则进入夜魂加持并召唤独立冲天转转',
     'implementation': 'gi_simulator.skills.kachina.mechanics:build_effects'},
    {'id': 'character:kachina.c4', 'name': C4_NAME, 'phase': 'buffs',
     'condition': '四命，超级钻钻领域存在期间（单目标模型按 1 名敌人计算）',
     'effect': '当前场上角色防御力提升 8%',
     'implementation': 'gi_simulator.skills.kachina.mechanics:collect_buffs'},
    {'id': 'character:kachina.c6', 'name': C6_NAME, 'phase': 'on_event / battle adapter',
     'condition': '六命，当前场上角色的护盾被替换或摧毁时（每 5 秒至多一次）',
     'effect': '造成相当于卡齐娜防御力 200% 的岩元素范围伤害（1U 独立附着）',
     'implementation': 'gi_simulator.skills.kachina.mechanics:on_shield_end'},
    {'id': 'character:kachina.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或普攻/战技受队伍天赋加成',
     'effect': '战技在 3 命提升 3 级；爆发在 5 命提升 3 级；总等级封顶 15，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.kachina.definition:talent_level'},
    # 固有天赋「夜域赐礼·团结炉心」：燃素续航、依赖冲刺/攀爬/空中状态的夜魂传递及攀爬体力降低不模拟。
    # 非战斗探索天赋「晶焰之祝」（采集回体力、小地图显示纳塔特产）不模拟。
)

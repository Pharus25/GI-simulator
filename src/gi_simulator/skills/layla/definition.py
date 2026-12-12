"""莱依拉：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import LAYLA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = LAYLA.character_id
ENERGY_MAX = 40

TALENT_NAMES = {
    'combat1': '熠辉轨度剑',
    'combat2': '垂裳端凝之夜',
    'combat3': '星流摇床之梦',
    'passive1': '如光骤现',
    'passive2': '勿扰沉眠',
}
CONSTELLATION_NAMES = {
    'c1': '寐领围垣',
    'c2': '归芒携信',
    'c3': '长宵宣秘',
    'c4': '星示昭明',
    'c5': '悬神系流',
    'c6': '曜光灵炬',
}
TERMS = {
    '安眠帷幕护盾': ('talents', 'combat2'),
    '晚星': ('talents', 'combat2'),
    '飞星': ('talents', 'combat2'),
    '饰梦天球': ('talents', 'combat3'),
    '星光弹': ('talents', 'combat3'),
    '深眠': ('talents', 'passive1'),
    '启明': ('constellations', 'c4'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
SHIELD_NAME = '安眠帷幕护盾'
A1_NAME = TALENT_NAMES['passive1']
A1_BUFF_NAME = '深眠'
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C4_BUFF_NAME = '启明'
C6_NAME = CONSTELLATION_NAMES['c6']

SHIELD_KEY = 'layla.curtain_of_slumber'
C4_EFFECT_ID = 'layla.c4_dawn_star'

# 战技与晚星/飞星时序常量（gcsim skill.go / shield.go）
SKILL_EFFECT_FRAME = 19
SKILL_HIT_FRAME = 32
SKILL_SELF_AURA_FRAMES = 6  # 0.1 秒自身冰附着
STAR_INTERVAL_FRAMES = 90  # 1.5 秒
C6_STAR_INTERVAL_FRAMES = 72  # 1.5 * 0.8 = 1.2 秒
STAR_MAX = 4
STAR_SKILL_ICD_FRAMES = 18  # 0.3 秒
STAR_BURST_ICD_FRAMES = 30  # 0.5 秒
STAR_ACQUIRE_DELAY_FRAMES = 6  # 满 4 星后 0.1 秒索敌
STAR_SHOOT_DELAY_FRAMES = 30  # 索敌后 0.5 秒开始发射第一枚
STAR_SHOOT_INTERVAL_FRAMES = 27  # 每枚间隔 0.45 秒
STAR_TRAVEL_FRAMES = (35, 33, 30, 28)
PARTICLE_ICD_FRAMES = 210  # 3.5 秒交替双限频
PARTICLE_BONUS_CHANCE = 0.33

# 突破与命座常量
A1_SHIELD_STRENGTH_PER_STACK = 6.0  # 百分点
A1_MAX_STACKS = 4
A4_HP_RATIO = 0.015

BURST_FIRST_SEARCH_FRAME = 36
BURST_SEARCH_INTERVAL_FRAMES = 90
BURST_TICK_RELEASE_FRAMES = 56
BURST_DEFAULT_TRAVEL_FRAMES = 22
BURST_ENERGY_FRAME = 6
BURST_PARAMS = frozenset(('travel',))

C1_SHIELD_MULTIPLIER = 1.2
C2_ENERGY_RESTORE = 1.0
C4_DURATION_SECONDS = 3.0
C4_REMOVE_DELAY_FRAMES = 3  # 0.05 秒
C4_HP_RATIO = 0.05
C6_DMG_BONUS = 40.0  # 百分点
C6_INTERVAL_MULTIPLIER = 0.8

DEFINITION = CharacterDefinition.for_character(
    LAYLA,
    components={
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'charged_1': DamageComponent('combat1', 'param4', 'none', 'attack', 'charged'),
        'charged_2': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'skill_initial': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill'),
        'shooting_star': DamageComponent('combat2', 'param2', 'cryo', 'attack', 'skill'),
        'starlight_slug': DamageComponent('combat3', 'param1', 'cryo', 'hp', 'burst'),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        'shield_hp_ratio': ('combat2', 'param3'),
        'shield_hp_flat': ('combat2', 'param4'),
        'shield_duration': ('combat2', 'param5'),
        'skill_cooldown': ('combat2', 'param6'),
        'burst_duration': ('combat3', 'param2'),
        'burst_cooldown': ('combat3', 'param3'),
        'burst_energy': ('combat3', 'param4'),
    },
)

MECHANISMS = (
    {
        'id': 'character:layla.normal_attack',
        'name': '熠辉轨度剑',
        'phase': 'build_effects',
        'condition': '施放普通攻击、重击或下落攻击',
        'effect': '造成物理伤害；重击两段与普攻共用附着冷却；gcsim 无下落帧表，下落帧数参考同类单手剑角色。',
        'implementation': 'gi_simulator.skills.layla.mechanics:build_effects',
    },
    {
        'id': 'character:layla.skill_shield',
        'name': '垂裳端凝之夜 · 安眠帷幕护盾',
        'phase': 'build_effects',
        'condition': '施放元素战技',
        'effect': '施放时锁定面板并在第 32 帧造成冰元素范围伤害（无 ICD）；第 19 帧展开 12 秒冰元素护盾并施加 0.1 秒自身冰附着，护盾已存在时仅刷新到期时间、不恢复剩余吸收量，同时重启晚星周期计时。',
        'implementation': 'gi_simulator.skills.layla.mechanics:skill_effects',
    },
    {
        'id': 'character:layla.night_stars',
        'name': '晚星与飞星',
        'phase': 'battle',
        'condition': '安眠帷幕护盾存在且未在发射飞星',
        'effect': '每 1.5 秒产生 1 枚晚星，任意队员施放战技产生 2 枚（共用 0.3 秒限频），星光弹命中产生 1 枚（0.5 秒限频），至多 4 枚；满 4 枚后依次发射 4 枚飞星，每轮首次命中产 1 枚冰微粒（33% 概率 2 枚，双 3.5 秒交替限频）。',
        'implementation': 'gi_simulator.skills.layla.battle:battle_adapter',
    },
    {
        'id': 'character:layla.a1_deep_sleep',
        'name': '如光骤现',
        'phase': 'buffs',
        'condition': '突破 1 级且安眠帷幕护盾存在',
        'effect': '每获得 1 枚晚星使受护盾庇护的当前场上角色获得 6% 护盾强效，至多 4 层，护盾消失时清空；按本地描述计入实际获得的晚星数，已满 4 星时不叠加。',
        'implementation': 'gi_simulator.skills.layla.mechanics:collect_buffs',
    },
    {
        'id': 'character:layla.a4_sweet_slumber',
        'name': '勿扰沉眠',
        'phase': 'before_hit',
        'condition': '突破 4 级且飞星命中',
        'effect': '飞星基础伤害提高莱依拉生命值上限的 1.5%，在飞星发射帧取值。',
        'implementation': 'gi_simulator.skills.layla.mechanics:before_hit',
    },
    {
        'id': 'character:layla.burst',
        'name': '星流摇床之梦',
        'phase': 'build_effects',
        'condition': '施放元素爆发',
        'effect': '施放时消耗 40 能量（第 6 帧）并锁定生命值上限倍率；第 36 帧起每 90 帧索敌一次（共 8 次），索敌后 56 帧发射并锁面板、78 帧命中（默认飞行 22 帧），退场后仍继续。',
        'implementation': 'gi_simulator.skills.layla.mechanics:burst_effects',
    },
    {
        'id': 'character:layla.c1',
        'name': '寐领围垣',
        'phase': 'build_effects',
        'condition': '解锁第 1 命座',
        'effect': '安眠帷幕护盾伤害吸收量提高 20%；联机时为不处于帷幕庇护下的队员生成 35% 护盾，单人队伍中帷幕始终保护场上角色故不模拟。',
        'implementation': 'gi_simulator.skills.layla.mechanics:compute_shield_absorption',
    },
    {
        'id': 'character:layla.c2',
        'name': '归芒携信',
        'phase': 'after_hit',
        'condition': '解锁第 2 命座且飞星命中敌人',
        'effect': '每枚飞星命中为莱依拉恢复 1 点元素能量。',
        'implementation': 'gi_simulator.skills.layla.mechanics:after_hit',
    },
    {
        'id': 'character:layla.c3',
        'name': '长宵宣秘',
        'phase': 'definition',
        'condition': '解锁第 3 命座',
        'effect': '「垂裳端凝之夜」技能等级提高 3 级。',
        'implementation': 'gi_simulator.skills.layla.mechanics:build_effects',
    },
    {
        'id': 'character:layla.c4',
        'name': '星示昭明',
        'phase': 'before_hit',
        'condition': '解锁第 4 命座，一轮飞星开始发射时赋予全队启明（3 秒）',
        'effect': '普通攻击与重击命中时基础伤害提高莱依拉实时生命值上限的 5%（命中时读取），造成伤害后 0.05 秒（3 帧）移除。',
        'implementation': 'gi_simulator.skills.layla.mechanics:before_hit',
        'snapshot': 'live',
    },
    {
        'id': 'character:layla.c5',
        'name': '悬神系流',
        'phase': 'definition',
        'condition': '解锁第 5 命座',
        'effect': '「星流摇床之梦」技能等级提高 3 级。',
        'implementation': 'gi_simulator.skills.layla.mechanics:build_effects',
    },
    {
        'id': 'character:layla.c6',
        'name': '曜光灵炬',
        'phase': 'before_hit',
        'condition': '解锁第 6 命座',
        'effect': '飞星与星光弹伤害提高 40%，产生晚星的间隔缩短 20%（90 帧缩短为 72 帧）。',
        'implementation': 'gi_simulator.skills.layla.mechanics:before_hit',
    },
)

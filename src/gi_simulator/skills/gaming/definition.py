"""嘉明：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import GAMING
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = GAMING.character_id

DEFINITION = CharacterDefinition.for_character(
    GAMING,
    {
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'charged_attack': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
        'charged_attack_finish': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
        # 瑞兽登高楼：下落攻击·踏云献瑞造成火元素伤害，视为下落攻击伤害，无法被附魔覆盖。
        'charmed_cloudstrider': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'plunge'),
        # 璨焰金猊舞：猊兽·文仔砸击目标造成火元素范围伤害。
        'suanni_smash': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        'skill_hp_cost': ('combat2', 'param2'),
        'skill_cooldown': ('combat2', 'param3'),
        'burst_heal_percent': ('combat3', 'param2'),
        'burst_duration': ('combat3', 'param3'),
        'burst_cooldown': ('combat3', 'param4'),
    },
)

TALENT_NAMES = {
    'combat1': '刃爪悬星',
    'combat2': '瑞兽登高楼',
    'combat3': '璨焰金猊舞',
    'passive1': '舞起升平',
    'passive2': '祥烟瑞气',
    'passive3': '醒兽锐行',
}

CONSTELLATION_NAMES = {
    'c1': '通明庇佑',
    'c2': '步踏梅花',
    'c4': '云里翻山',
    'c6': '百兽俱驯',
}

TERMS = {
    '下落攻击·踏云献瑞': ('talents', 'combat2'),
    '舞兽态势': ('talents', 'combat3'),
    '猊兽·文仔': ('talents', 'combat3'),
}

# 战技踏云献瑞消耗 15% 最大生命值，至多降至 10%。
HP_DRAIN_MIN_RATIO = 0.1
MAN_CHAI_HP_THRESHOLD = 0.5
SKILL_PARTICLE_COUNT = 2
SKILL_PARTICLE_ICD_FRAMES = 180
SKILL_PLUNGE_EFFECT_DELAY_FRAMES = 1  # hitmark + 1 帧判定召唤文仔与扣血（gcsim）

# 爆发：第 36 帧（0.6 秒）进入舞兽态势并治疗，第 60 帧砸击命中，第 61 帧唤出文仔。
BURST_STANCE_START_FRAME = 36
BURST_DURATION_SECONDS = 12.0
BURST_DURATION_FRAMES = 720
BURST_SELF_AURA_FRAMES = 30  # 本地描述「施加短暂的火元素附着」，暂定 0.5 秒
BURST_MAN_CHAI_SPAWN_DELAY_FRAMES = 1  # hitmark + 1 帧唤出文仔

DEFAULT_MAN_CHAI_PLUNGE_DELAY = 92
DEFAULT_MAN_CHAI_BURST_DELAY = 100
PLUNGE_PARAMS = frozenset({'man_chai_delay'})
BURST_PARAMS = frozenset({'man_chai_delay'})

# 突破一：踏云献瑞命中后每 0.2 秒恢复 1.5% 最大生命值，持续 0.8 秒（4 次）。
A1_HEAL_PERCENT = 1.5
A1_INTERVAL_SECONDS = 0.2
A1_DURATION_SECONDS = 0.8
A1_INTERVAL_FRAMES = 12
A1_TICK_COUNT = 4

# 突破四：低于 50% 生命值获 20% 受治疗加成；不低于 50% 时踏云献瑞伤害提高 20%。
A4_HP_THRESHOLD = 0.5
A4_INCOMING_HEAL_BONUS = 20.0
A4_PLUNGE_DMG_BONUS = 20.0

# 命座数值
C1_HEAL_PERCENT = 15.0
C2_ATK_PERCENT = 20.0
C2_DURATION_SECONDS = 5.0
C2_DURATION_FRAMES = 300
C4_ENERGY = 2.0
C4_ICD_SECONDS = 0.2
C4_ICD_FRAMES = 12
C6_CRIT_RATE = 20.0
C6_CRIT_DMG = 40.0

MECHANISMS = (
    {
        'id': 'character:gaming.skill',
        'name': '瑞兽登高楼',
        'phase': 'action / after_hit',
        'condition': '施放元素战技跃起后立即施放下落攻击，转化为火元素「下落攻击·踏云献瑞」',
        'effect': '造成火元素下落攻击伤害（无法被附魔覆盖），命中后产 2 颗火微粒（3 秒冷却），落地后消耗 15% 最大生命值（至多降至 10%）',
        'implementation': 'gi_simulator.skills.gaming.mechanics:build_effects',
    },
    {
        'id': 'character:gaming.burst',
        'name': '璨焰金猊舞',
        'phase': 'action',
        'condition': '施放元素爆发，第 36 帧进入「舞兽态势」并恢复 30% 最大生命值、施加短暂火附着；第 60 帧砸击命中；第 61 帧唤出「猊兽·文仔」',
        'effect': '舞兽态势持续 12 秒（退场解除）；期间踏云献瑞落地且生命值高于 50% 时再次唤出文仔；文仔会合时（在场）刷新战技冷却',
        'implementation': 'gi_simulator.skills.gaming.mechanics:build_effects',
    },
    {
        'id': 'character:gaming.a1',
        'name': '舞起升平',
        'phase': 'after_hit / periodic',
        'condition': '解锁突破一且踏云献瑞命中敌人',
        'effect': '每 0.2 秒恢复 1.5% 最大生命值，持续 0.8 秒（共 4 次）',
        'implementation': 'gi_simulator.skills.gaming.mechanics:on_charmed_cloudstrider_hit',
    },
    {
        'id': 'character:gaming.a4_heal',
        'name': '祥烟瑞气（受治疗）',
        'phase': 'buffs',
        'condition': '解锁突破四且当前生命值低于 50%',
        'effect': '获得 20% 受治疗加成',
        'implementation': 'gi_simulator.skills.gaming.mechanics:collect_buffs',
    },
    {
        'id': 'character:gaming.a4_dmg',
        'name': '祥烟瑞气（增伤）',
        'phase': 'before_hit',
        'snapshot': 'live',
        'condition': '解锁突破四且当前生命值不低于 50%',
        'effect': '下落攻击·踏云献瑞造成的伤害提升 20%',
        'implementation': 'gi_simulator.skills.gaming.mechanics:apply_hit_modifiers',
    },
    {
        'id': 'character:gaming.passive3',
        'name': '醒兽锐行',
        'phase': 'not_modeled',
        'condition': '大世界白天移动速度加成',
        'effect': '移速/大世界类天赋，战斗模型不模拟',
        'implementation': 'gi_simulator.skills.gaming.mechanics:build_effects',
    },
    {
        'id': 'character:gaming.c1',
        'name': '通明庇佑',
        'phase': 'battle / action',
        'condition': '解锁一命且猊兽·文仔成功与嘉明会合',
        'effect': '为嘉明恢复 15% 最大生命值',
        'implementation': 'gi_simulator.skills.gaming.mechanics:link_man_chai',
    },
    {
        'id': 'character:gaming.c2',
        'name': '步踏梅花',
        'phase': 'on_health_events / buffs',
        'condition': '解锁二命且嘉明受到的治疗溢出',
        'effect': '攻击力提升 20%，持续 5 秒',
        'implementation': 'gi_simulator.skills.gaming.mechanics:on_health_events',
    },
    {
        'id': 'character:gaming.c4',
        'name': '云里翻山',
        'phase': 'after_hit',
        'condition': '解锁四命且踏云献瑞命中敌人（0.2 秒冷却）',
        'effect': '恢复 2 点元素能量',
        'implementation': 'gi_simulator.skills.gaming.mechanics:on_charmed_cloudstrider_hit',
    },
    {
        'id': 'character:gaming.c6',
        'name': '百兽俱驯',
        'phase': 'before_hit',
        'snapshot': 'live',
        'condition': '解锁六命且造成下落攻击·踏云献瑞伤害',
        'effect': '暴击率提升 20%，暴击伤害提升 40%（攻击范围提升在单目标模型中不模拟）',
        'implementation': 'gi_simulator.skills.gaming.mechanics:apply_hit_modifiers',
    },
)

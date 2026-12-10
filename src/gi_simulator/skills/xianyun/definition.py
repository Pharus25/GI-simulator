"""闲云：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import XIANYUN
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = XIANYUN.character_id

DEFINITION = CharacterDefinition.for_character(
    XIANYUN,
    {
        'normal_attack_1': DamageComponent('combat1', 'param1', 'anemo', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'anemo', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'anemo', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param4', 'anemo', 'attack', 'normal'),
        'charged_attack': DamageComponent('combat1', 'param5', 'anemo', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param7', 'anemo', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param8', 'anemo', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param9', 'anemo', 'attack', 'plunge'),
        'skyladder': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
        'driftcloud_wave_1': DamageComponent('combat2', 'param2', 'anemo', 'attack', 'plunge',
                                            name='朝起鹤云 · 闲云冲击波伤害（步天梯 1 段）'),
        'driftcloud_wave_2': DamageComponent('combat2', 'param3', 'anemo', 'attack', 'plunge',
                                            name='朝起鹤云 · 闲云冲击波伤害（步天梯 2 段）'),
        'driftcloud_wave_3': DamageComponent('combat2', 'param4', 'anemo', 'attack', 'plunge',
                                            name='朝起鹤云 · 闲云冲击波伤害（步天梯 3 段）'),
        'burst': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
        'starwicker': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst'),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        'skill_cooldown': ('combat2', 'param5'),
        'burst_heal_flat': ('combat3', 'param3'),
        'burst_heal_percent': ('combat3', 'param4'),
        'burst_dot_heal_flat': ('combat3', 'param5'),
        'burst_dot_heal_percent': ('combat3', 'param6'),
        'burst_duration': ('combat3', 'param9'),
        'burst_cooldown': ('combat3', 'param10'),
    },
)

TALENT_NAMES = {
    'combat1': '清风散花词',
    'combat2': '朝起鹤云',
    'combat3': '暮集竹星',
    'passive1': '霜翎高逐祥风势',
    'passive2': '细想应是洞中仙',
}
CONSTELLATION_NAMES = {
    'c1': '借风洗尘缘',
    'c2': '鹤唳远人间',
    'c4': '奥妙烹黍珠',
    'c6': '知是留云僊',
}
TERMS = {
    '鹤云幻化': ('talents', 'combat2'),
    '步天梯': ('talents', 'combat2'),
    '闲云冲击波': ('talents', 'combat2'),
    '竹星': ('talents', 'combat3'),
    '仙力助推': ('talents', 'combat3'),
    '风翎': ('talents', 'passive1'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 时序与机制常量（帧数据、产球、内置冷却照 gcsim）
SKILL_COOLDOWN = 12.0
SKILL_COOLDOWN_FRAMES = 720
SKILL_CANCEL_CD_REDUCTION = 3.0
SKILL_CANCEL_CD_REDUCTION_FRAMES = 180
SKILL_STATE_DURATIONS = (220, 238, 179)
SKILL_MAX_LEAPS = 3
SKILL_PARTICLES = 5
PARTICLE_ICD_FRAMES = 12

BURST_HITMARK = 75
BURST_DURATION = 16.0
BURST_DURATION_FRAMES = 960
ADEPTAL_ASSIST_MAX_STACKS = 8
BURST_HEAL_FIRST_OFFSET = 4
BURST_HEAL_INTERVAL_FRAMES = 150
BURST_HEAL_TICKS = 7
STARWICKER_DELAY_FRAMES = 5

A1_DURATION = 20.0
A1_DURATION_FRAMES = 1200
A1_MAX_STACKS = 4
A1_CRIT_RATES = (0.0, 4.0, 6.0, 8.0, 10.0)

A4_ATK_UPDATE_INTERVAL_FRAMES = 30
A4_ICD_DURATION = 0.4
A4_ICD_FRAMES = 24
A4_RATIO = 2.0
A4_CAP = 9000.0
A4_C2_RATIO = 4.0
A4_C2_CAP = 18000.0

C1_SKILL_CHARGES = 2
C2_ATK_PERCENT = 20.0
C2_DURATION = 15.0
C2_DURATION_FRAMES = 900
C4_HEAL_RATIOS = (0.0, 0.5, 0.8, 1.5)
C4_ICD_DURATION = 5.0
C4_ICD_FRAMES = 300
C6_CRIT_DAMAGE = (0.0, 15.0, 35.0, 70.0)
C6_DURATION = 16.0
C6_DURATION_FRAMES = 960
C6_MAX_CHARGES = 8

NORMAL_TRAVEL_DEFAULT = 10
CHARGE_WINDUP_FRAMES = 14
AIRBORNE_JUMP_DURATION = 60
AIRBORNE_JUMP_TRANSITIONS = {'low_plunge': 4.0, 'high_plunge': 8.0}
# 仙力助推期间其他角色跳跃接下落攻击为 5 / 9 帧的武器类型（gcsim 通用 Jump），其余 4 / 8 帧。
AIRBORNE_LONG_WEAPONS = frozenset(('WEAPON_SWORD_ONE_HAND', 'WEAPON_POLE'))

TRAVEL_PARAMS = frozenset(('travel',))

MECHANISMS = (
    {
        'id': 'character:xianyun.skill',
        'name': SKILL_NAME,
        'phase': 'action / battle adapter',
        'condition': '施放元素战技进入鹤云幻化状态，至多连续施放 3 次步天梯（第 1/2/3 次持续 220/238/179 帧）',
        'effect': '步天梯对同一敌人仅造成 1 次战技风元素伤害（无附着）；状态下坠地冲击转为对应段数的闲云冲击波（视为下落攻击伤害，1U 风元素，独立附着），命中产生 5 个风元素微粒（六命免冷却施放除外）；未释放闲云冲击波而结束状态时战技冷却减少 3 秒',
        'implementation': 'gi_simulator.skills.xianyun.mechanics:build_effects',
    },
    {
        'id': 'character:xianyun.burst',
        'name': BURST_NAME,
        'phase': 'action / before_hit / battle adapter',
        'condition': '施放元素爆发（第 75 帧生效），召唤持续 16 秒的竹星与 8 层仙力助推',
        'effect': '造成 1U 风元素爆发伤害并为全队恢复生命值，之后每 2.5 秒持续治疗全队（共 7 次）；当前场上角色造成下落攻击坠地冲击伤害时消耗 1 层仙力助推，5 帧后造成 1U 风元素竹星协同伤害（标准爆发 ICD）',
        'implementation': 'gi_simulator.skills.xianyun.mechanics:apply_adeptal_assistance',
    },
    {
        'id': 'character:xianyun.a1',
        'name': A1_NAME,
        'phase': 'after_hit / buffs',
        'condition': '解锁突破一后，闲云冲击波命中敌人',
        'effect': '每命中一名敌人使全队获得 1 层「风翎」，持续 20 秒（各层独立计时），至多 4 层，下落攻击暴击率提升 4%/6%/8%/10%',
        'implementation': 'gi_simulator.skills.xianyun.mechanics:collect_buffs',
    },
    {
        'id': 'character:xianyun.a4',
        'name': A4_NAME,
        'phase': 'before_hit',
        'condition': '解锁突破四且竹星拥有仙力助推时，当前场上角色的下落攻击坠地冲击命中',
        'effect': '按闲云攻击力的 200%（二命 400%）提高该次坠地冲击基础伤害，上限 9000（二命 18000）；单次攻击仅对一名敌人生效，每个角色每 0.4 秒至多触发一次',
        'implementation': 'gi_simulator.skills.xianyun.mechanics:apply_adeptal_assistance',
    },
    {
        'id': 'character:xianyun.c1',
        'name': C1_NAME,
        'phase': 'battle adapter',
        'condition': '解锁一命',
        'effect': '朝起鹤云可用次数增加 1 次（共 2 次充能）',
        'implementation': 'gi_simulator.skills.xianyun.battle:battle_adapter',
    },
    {
        'id': 'character:xianyun.c2',
        'name': C2_NAME,
        'phase': 'action / buffs / before_hit',
        'condition': '解锁二命后施放步天梯',
        'effect': '闲云攻击力提升 20%，持续 15 秒；并将突破四的坠地冲击附加基础伤害倍率提升至 400%、上限提升至 18000',
        'implementation': 'gi_simulator.skills.xianyun.mechanics:collect_buffs',
    },
    {
        'id': 'character:xianyun.c4',
        'name': C4_NAME,
        'phase': 'after_hit',
        'condition': '解锁四命后，鹤云幻化期间的闲云冲击波命中敌人（每 5 秒至多一次）',
        'effect': '根据施展的 1/2/3 次步天梯，为全队恢复闲云攻击力 50%/80%/150% 的生命值',
        'implementation': 'gi_simulator.skills.xianyun.mechanics:after_hit',
    },
    {
        'id': 'character:xianyun.c6',
        'name': C6_NAME,
        'phase': 'before_hit / action / battle adapter',
        'condition': '解锁六命',
        'effect': '闲云冲击波暴击伤害按步天梯段数（1/2/3）提升 15%/35%/70%；施放元素爆发后 16 秒内至多 8 次施放朝起鹤云不进入冷却（此类施放的闲云冲击波不产球）',
        'implementation': 'gi_simulator.skills.xianyun.mechanics:apply_c6_crit_damage',
    },
)

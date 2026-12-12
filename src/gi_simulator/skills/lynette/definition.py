"""琳妮特：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import LYNETTE
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = LYNETTE.character_id

DEFINITION = CharacterDefinition.for_character(
    LYNETTE,
    {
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
        'skill_thrust': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
        'skill_blade': DamageComponent('combat2', 'param3', 'anemo', 'attack', 'skill'),
        'burst_initial': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
        'bogglecat_tick': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst'),
        # 彩练术弹元素随惊奇猫猫盒转化元素而定（冰/火/水/雷），实际构造时覆写。
        'vivid_shot': DamageComponent('combat3', 'param3', 'none', 'attack', 'burst'),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        'charged_stamina': ('combat1', 'param8'),
        'skill_heal_percent': ('combat2', 'param4'),
        'skill_drain_percent': ('combat2', 'param6'),
        'skill_cooldown': ('combat2', 'param7'),
        'skill_blade_interval': ('combat2', 'param8'),
        'skill_hold_max_duration': ('combat2', 'param9'),
        'burst_duration': ('combat3', 'param4'),
        'burst_cooldown': ('combat3', 'param5'),
        'burst_energy': ('combat3', 'param6'),
    },
)

TALENT_NAMES = {
    'combat1': '迅捷礼刺剑',
    'combat2': '谜影障身法',
    'combat3': '魔术·运变惊奇',
}

CONSTELLATION_NAMES = {
    'c1': '如影流露的冷刃',
    'c2': '层见叠出的谜象',
    'c4': '灵犀默应的配合',
    'c6': '示辨真意的眼',
}

TERMS = {
    '流涌之刃': ('talents', 'combat2'),
    '刺影征标': ('talents', 'combat2'),
    '惊奇猫猫盒': ('talents', 'combat3'),
    '彩练术弹': ('talents', 'combat3'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = '巧施协同'
A4_NAME = '道具完备'
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 战技参数与时序常量（来自 gcsim internal/characters/lynette/skill.go）
SKILL_PARAMS = frozenset({'hold'})
SKILL_HOLD_MIN = 1
SKILL_HOLD_MAX = 150
SKILL_HOLD_OFFSET_FRAMES = 34
SKILL_PRESS_HITMARK = 28
SKILL_PRESS_ALIGNED_HITMARK = 58
SKILL_PRESS_C6_START = 17
SKILL_HOLD_END_HITMARK = 16
SKILL_HOLD_END_ALIGNED_HITMARK = 44
SKILL_HOLD_END_C6_START = 5  # 14 - 9
SKILL_PARTICLES = 4
SKILL_PARTICLE_ICD_FRAMES = 36  # 0.6 * 60
SKILL_ALIGNED_ICD_FRAMES = 600  # 10 * 60
# 本地描述为「此后的 4 秒内，每秒消耗」，故第 1~4 秒共 4 次；gcsim 的 skillDrain 在 count == 4 时返回，仅扣 3 次。
SKILL_DRAIN_TICKS = 4
SKILL_DRAIN_INTERVAL_SECONDS = 1.0
SKILL_DRAIN_INTERVAL_FRAMES = 60

# 爆发与惊奇猫猫盒时序常量（来自 gcsim burst.go / bogglecatbox.go）
BURST_SPAWN_FRAME = 14
BURST_FIRST_TICK_FRAME = 136
BURST_TICK_INTERVAL_FRAMES = 59
BURST_ABSORB_INTERVAL_FRAMES = 18  # 0.3 * 60
BURST_SWIRL_CONTACT_FRAMES = 5  # 扩散范围伤害比扩散晚 5 帧命中盒子
BURST_VIVID_INTERVAL_FRAMES = 134
BURST_VIVID_TRAVEL_FRAMES = 15
ABSORB_PRIORITY = ('cryo', 'pyro', 'hydro', 'electro')

# 突破与命座常量
A1_DURATION = 10.0
A1_ATK_BONUSES = (8.0, 12.0, 16.0, 20.0)
A4_BURST_DMG_BONUS = 15.0
C2_EXTRA_SHOTS = 1
C4_SKILL_CHARGES = 2
# 本地描述为「持续 6 秒」；gcsim 使用 (6 + 0.4) * 60 = 384 帧。
C6_DURATION = 6.0
C6_ANEMO_BONUS = 20.0

MECHANISMS = (
    {
        'id': 'character:lynette.basic_attacks',
        'name': TALENT_NAMES['combat1'],
        'phase': 'action',
        'condition': '施放普攻、重击或下落攻击',
        'effect': '4 段普攻（第 3 段 2 次命中）、2 段重击及下落攻击；与普攻共用标准附着冷却',
        'implementation': 'gi_simulator.skills.lynette.mechanics:build_effects',
    },
    {
        'id': 'character:lynette.skill',
        'name': SKILL_NAME,
        'phase': 'action / battle',
        'condition': '施放点按或长按战技（hold=1~150，整体推迟 hold+34 帧）',
        'effect': '击出谜影突刺造成风元素伤害，命中时产 4 个风微粒（0.6 秒限频）、恢复 25% 生命值上限，并在之后 4 秒内每秒损失当前生命值的 6%；每 10 秒可额外唤出荒性流涌之刃（0 元素量）',
        'implementation': 'gi_simulator.skills.lynette.mechanics:build_effects',
    },
    {
        'id': 'character:lynette.burst',
        'name': BURST_NAME,
        'phase': 'action / battle',
        'condition': '施放元素爆发，第 14 帧召唤惊奇猫猫盒（持续 12 秒，嘲讽效果在单目标下不模拟）',
        'effect': '造成风元素范围伤害，猫猫盒第 136 帧起每 59 帧造成风元素伤害；接触冰/火/水/雷附着或被我方对应元素攻击（含扩散 5 帧后的范围伤害）命中时转化，之后每 134 帧发射彩练术弹（持续至盒子结束）',
        'implementation': 'gi_simulator.skills.lynette.mechanics:build_effects',
    },
    {
        'id': 'character:lynette.a1',
        'name': A1_NAME,
        'phase': 'action / buffs',
        'condition': '突破等级 >= 1 且施放元素爆发后 10 秒内',
        'effect': '按队伍元素种类数（1/2/3/4）使全队攻击力提升 8%/12%/16%/20%',
        'implementation': 'gi_simulator.skills.lynette.mechanics:collect_buffs',
    },
    {
        'id': 'character:lynette.a4',
        'name': A4_NAME,
        'phase': 'buffs / battle',
        'condition': '突破等级 >= 4 且惊奇猫猫盒发生元素转化后，持续至盒子持续时间结束',
        'effect': '琳妮特元素爆发伤害提升 15%（命中时读取）',
        'snapshot': 'live',
        'implementation': 'gi_simulator.skills.lynette.mechanics:collect_buffs',
    },
    {
        'id': 'character:lynette.c1',
        'name': C1_NAME,
        'phase': 'action',
        'condition': '解锁一命，谜影突刺命中带有刺影征标的敌人（单目标模型不模拟）',
        'effect': '生成风涡牵引附近敌人；无伤害数值变化，单目标模型下不模拟',
        'implementation': 'gi_simulator.skills.lynette.mechanics:build_effects',
    },
    {
        'id': 'character:lynette.c2',
        'name': C2_NAME,
        'phase': 'action / battle',
        'condition': '解锁二命',
        'effect': '惊奇猫猫盒发射彩练术弹时额外发射 1 枚（共 2 枚）',
        'implementation': 'gi_simulator.skills.lynette.mechanics:build_effects',
    },
    {
        'id': 'character:lynette.c4',
        'name': C4_NAME,
        'phase': 'battle',
        'condition': '解锁四命',
        'effect': '谜影障身法可使用次数增加 1 次（共 2 次）',
        'implementation': 'gi_simulator.skills.lynette.battle:battle_adapter',
    },
    {
        'id': 'character:lynette.c6',
        'name': C6_NAME,
        'phase': 'before_hit / buffs / battle',
        'condition': '解锁六命，施放谜影突刺后 6 秒内',
        'effect': '获得风元素附魔（普攻、重击、下落）且风元素伤害加成提升 20%',
        'implementation': 'gi_simulator.skills.lynette.mechanics:apply_c6_infusion',
    },
)

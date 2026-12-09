"""瑶瑶：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import YAOYAO
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = YAOYAO.character_id
ENERGY_MAX = 80

TALENT_NAMES = {
    'combat1': '颠扑连环枪',
    'combat2': '云台团团降芦菔',
    'combat3': '玉颗珊珊月中落',
    'passive1': '天星漫散',
    'passive2': '推己及人',
    'passive3': '踮脚·蹑影轻踪',
}
CONSTELLATION_NAMES = {
    'c1': '妙受琼阁',
    'c2': '正思无邪',
    'c3': '墩墩善道',
    'c4': '爰爰可亲',
    'c5': '恻隐本义',
    'c6': '慈惠仁心',
}
TERMS = {
    '月桂·抛掷型': ('talents', 'combat2'),
    '白玉萝卜': ('talents', 'combat2'),
    '桂子仙机': ('talents', 'combat3'),
    '月桂·弹跳型': ('talents', 'combat3'),
    '超厉害·大萝卜': ('constellations', 'c6'),
}

NORMAL_NAME = TALENT_NAMES['combat1']
SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
A3_NAME = TALENT_NAMES['passive3']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 机制与帧数常量（帧数、快照、ICD 与产球参考 gcsim internal/characters/yaoyao/）
SKILL_MAX_THROWING = 2
SKILL_CD_START_FRAME = 15
SKILL_SPAWN_DELAY_FRAMES = 48  # 召唤延迟 48 帧，自施放第 15 + 48 = 63 帧出场并锁定面板
SKILL_SPAWN_FRAME = SKILL_CD_START_FRAME + SKILL_SPAWN_DELAY_FRAMES  # 63
SKILL_FIRST_THROW_OFFSET = 29  # 出场后 29 帧首次投掷
SKILL_THROW_INTERVAL_FRAMES = 60  # 之后每 60 帧投掷 1 次
SKILL_DURATION_FRAMES = 600  # 本地数据 10.0 秒
SKILL_PARTICLE_ICD_FRAMES = 90  # 1.5 秒产球冷却（仅月桂·抛掷型产 1 颗草元素微粒）

RADISH_TRAVEL_FRAMES = 13  # 白玉萝卜投掷后 13 帧命中并治疗（gcsim travelDelay - 1 + 1）
C6_MEGA_RADISH_TRAVEL_FRAMES = 20  # 超厉害·大萝卜投掷后 20 帧命中并治疗
# gcsim yuegui.go：投掷时场上角色生命值高于 70% 且 8 米内有敌人则砸向敌人，否则砸向角色；突破一的萝卜总砸向敌人。
# 按 gcsim 对照的默认站位（同甘雨、艾梅莉埃：玩家在原点，敌人在前方 2.4 米），砸向敌人时 2 米的炸裂范围
# 覆盖不到角色，不治疗、不触发一命与突破四（伤害与二命照常）；六命大萝卜炸裂范围 4 米，始终覆盖角色。
RADISH_TARGET_PLAYER_HP_RATIO = 0.7

BURST_INITIAL_HITMARK = 16
BURST_MAX_JUMPING = 3
BURST_JUMP_SPAWN_FRAMES = (104, 162, 221)  # 三只月桂·弹跳型分别于第 104 / 162 / 221 帧出场并锁定面板
# 桂子仙机持续时间按本地数据 5.0 秒（300 帧）；gcsim burst.go 使用 6.0 秒（360 帧），上游已有数值以本地为准。
BURST_DURATION_SECONDS = 5.0
BURST_DURATION_FRAMES = 300
BURST_COOLDOWN_FRAMES = 1200  # 20.0 秒

A1_TICK_INTERVAL_FRAMES = 36  # 0.6 秒检查一次冲刺/跳跃状态并投掷白玉萝卜
A4_TICK_INTERVAL_FRAMES = 60  # 1.0 秒治疗一次当前场上角色
A4_DURATION_SECONDS = 5.0
A4_DURATION_FRAMES = 300
A4_HEAL_HP_RATIO = 0.008  # 瑶瑶生命值上限的 0.8%

C1_DENDRO_DMG_BONUS = 15.0
C1_DURATION_SECONDS = 8.0
# 15 点体力恢复（5 秒冷却）不模拟

C2_ENERGY = 3.0
C2_ICD_FRAMES = 48  # 0.8 秒冷却

C4_HP_TO_EM_RATIO = 0.003
C4_EM_CAP = 120.0
# 四命持续时间按本地数据 8.0 秒（480 帧）；gcsim cons.go 使用 8.8 秒（528 帧，含卡肉），以本地为准。
C4_DURATION_SECONDS = 8.0

C6_THROW_INDICES = (2, 5)  # 每投掷 2 次白玉萝卜后的第 3 次（索引 2）与第 6 次（索引 5）额外投掷大萝卜
C6_MAX_MEGA_RADISHES = 2
C6_DMG_MULTIPLIER = 75.0
C6_HEAL_HP_RATIO = 0.075

DEFINITION = CharacterDefinition.for_character(
    YAOYAO,
    components={
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
        'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
        'skill_radish': DamageComponent('combat2', 'param1', 'dendro', 'attack', 'skill', name='白玉萝卜'),
        'burst_initial': DamageComponent('combat3', 'param4', 'dendro', 'attack', 'burst', name=f'{BURST_NAME}·技能伤害'),
        'burst_radish': DamageComponent('combat3', 'param1', 'dendro', 'attack', 'burst', name=f'{BURST_NAME}·白玉萝卜'),
        'c6_mega_radish': DamageComponent(
            None,
            None,
            'dendro',
            'attack',
            None,
            fixed_multiplier=C6_DMG_MULTIPLIER,
            name='超厉害·大萝卜',
        ),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        'charged_stamina': ('combat1', 'param7'),
        'skill_heal_hp_percent': ('combat2', 'param2'),
        'skill_heal_flat': ('combat2', 'param3'),
        'skill_yuegui_duration': ('combat2', 'param4'),
        'skill_radish_duration': ('combat2', 'param5'),
        'skill_cooldown': ('combat2', 'param6'),
        'burst_heal_hp_percent': ('combat3', 'param2'),
        'burst_heal_flat': ('combat3', 'param3'),
        'burst_dendro_res': ('combat3', 'param5'),
        'burst_duration': ('combat3', 'param6'),
        'burst_cooldown': ('combat3', 'param7'),
        'burst_energy': ('combat3', 'param8'),
    },
)

MECHANISMS = (
    {
        'id': 'character:yaoyao.normal_attack',
        'name': f'{NORMAL_NAME}·普通攻击、重击与下落',
        'phase': 'build_effects',
        'condition': '施放普通攻击（四段五击）、重击或下落攻击',
        'effect': '造成物理伤害',
        'implementation': 'gi_simulator.skills.yaoyao.mechanics:build_effects',
    },
    {
        'id': 'character:yaoyao.skill',
        'name': SKILL_NAME,
        'phase': 'build_effects / battle_adapter',
        'condition': '施放元素战技，至多同时存在 2 个月桂·抛掷型',
        'effect': '第 63 帧召唤月桂·抛掷型并锁定面板，持续 10 秒；第 92 帧起每 60 帧投掷白玉萝卜（13 帧后命中），造成草元素战技伤害（2.5 秒/6 击 ICD，命中产 1 颗草微粒，1.5 秒冷却）并治疗当前场上角色（按帧战斗按 gcsim：投掷时场上角色生命值高于 70% 则砸向敌人，按默认站位炸裂范围覆盖不到角色，不治疗、不触发一命与突破四）；桂子仙机期间改为投掷爆发白玉萝卜',
        'implementation': 'gi_simulator.skills.yaoyao.mechanics:build_effects',
    },
    {
        'id': 'character:yaoyao.burst',
        'name': BURST_NAME,
        'phase': 'build_effects / battle_adapter',
        'condition': '施放元素爆发并保持瑶瑶在场（按本地数据持续 5.0 秒；gcsim 为 6.0 秒）',
        'effect': '第 16 帧造成草元素爆发伤害；第 104 / 162 / 221 帧依次召唤至多 3 个月桂·弹跳型并各自锁定面板，投掷爆发白玉萝卜（1.5 秒/6 击 ICD，不产球）治疗全队；移速 +15% 与草元素抗性 +50% 不模拟；退场立即结束桂子仙机并移除月桂·弹跳型',
        'implementation': 'gi_simulator.skills.yaoyao.mechanics:build_effects',
    },
    {
        'id': 'character:yaoyao.a1',
        'name': f'{A1_NAME}（突破一）',
        'phase': 'battle_adapter',
        'condition': '处于桂子仙机状态且瑶瑶正在冲刺或跳跃',
        'effect': '每 0.6 秒向敌人投掷 1 枚白玉萝卜（13 帧后命中）',
        'implementation': 'gi_simulator.skills.yaoyao.battle:battle_adapter',
    },
    {
        'id': 'character:yaoyao.a4',
        'name': f'{A4_NAME}（突破四）',
        'phase': 'build_effects / battle_adapter',
        'condition': '白玉萝卜炸裂治疗角色（不含六命大萝卜）',
        'effect': '当前场上角色每秒恢复瑶瑶实时生命值上限 0.8% 的生命值，持续 5 秒（刷新重置计时）',
        'implementation': 'gi_simulator.skills.yaoyao.mechanics:radish_hit_effects',
    },
    {
        'id': 'character:yaoyao.a3',
        'name': f'{A3_NAME}（生活天赋）',
        'phase': 'documentation_only',
        'condition': '瑶瑶在队伍中',
        'effect': '接近晶蝶等部分生物时不惊动（探索类天赋不模拟）',
        'implementation': 'gi_simulator.skills.yaoyao.mechanics:build_effects',
    },
    {
        'id': 'character:yaoyao.c1',
        'name': f'{C1_NAME}（一命）',
        'phase': 'build_effects',
        'condition': '一命，白玉萝卜炸裂治疗角色（不含六命大萝卜）',
        'effect': '当前场上角色获得 +15% 草元素伤害加成，持续 8 秒（恢复 15 点体力不模拟）',
        'implementation': 'gi_simulator.skills.yaoyao.mechanics:radish_hit_effects',
    },
    {
        'id': 'character:yaoyao.c2',
        'name': f'{C2_NAME}（二命）',
        'phase': 'build_effects / battle_adapter',
        'condition': '二命，处于桂子仙机状态且白玉萝卜命中敌人（不含六命大萝卜），0.8 秒冷却',
        'effect': '瑶瑶恢复 3 点元素能量',
        'implementation': 'gi_simulator.skills.yaoyao.mechanics:radish_hit_effects',
    },
    {
        'id': 'character:yaoyao.c4',
        'name': f'{C4_NAME}（四命）',
        'phase': 'build_effects',
        'condition': '四命，施放元素战技或元素爆发',
        'effect': '基于瑶瑶生命值上限的 0.3% 提升瑶瑶元素精通（Extra 属性，上限 120 点），持续 8 秒',
        'implementation': 'gi_simulator.skills.yaoyao.mechanics:apply_c4_buff',
    },
    {
        'id': 'character:yaoyao.c6',
        'name': f'{C6_NAME}（六命）',
        'phase': 'build_effects / battle_adapter',
        'condition': '六命，月桂·抛掷型每投掷 2 次白玉萝卜后的下一次投掷（每个至多 2 次）',
        'effect': '额外投掷超厉害·大萝卜（20 帧后命中），沿用月桂面板造成 75% 攻击力草元素伤害（无伤害类型、无 ICD），并基于瑶瑶实时生命值上限的 7.5% 治疗当前场上角色（不触发一命与突破四）',
        'implementation': 'gi_simulator.skills.yaoyao.mechanics:build_effects',
    },
    {
        'id': 'character:yaoyao.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到三命或五命',
        'effect': '三命提升云台团团降芦菔 3 级；五命提升玉颗珊珊月中落 3 级；上限 15 级',
        'implementation': 'gi_simulator.skills.yaoyao.mechanics:build_effects',
    },
)

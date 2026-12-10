"""赛诺：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import CYNO
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = CYNO.character_id
ENERGY_MAX = 80

DEFINITION = CharacterDefinition.for_character(CYNO, {
    # 常态：七圣枪术（物理）
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    # 元素战技：秘仪·律渊渡魂
    'skill': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
    'mortuary_rite': DamageComponent('combat2', 'param2', 'electro', 'attack', 'skill'),
    # 启途誓使形态（倍率来自 combat3，伤害类型仍按普攻/重击/下落结算，雷元素且不可被附魔覆盖）
    'pactsworn_normal_1': DamageComponent('combat3', 'param1', 'electro', 'attack', 'normal'),
    'pactsworn_normal_2': DamageComponent('combat3', 'param2', 'electro', 'attack', 'normal'),
    'pactsworn_normal_3': DamageComponent('combat3', 'param3', 'electro', 'attack', 'normal'),
    'pactsworn_normal_4_hit_1': DamageComponent('combat3', 'param4', 'electro', 'attack', 'normal'),
    'pactsworn_normal_4_hit_2': DamageComponent('combat3', 'param5', 'electro', 'attack', 'normal'),
    'pactsworn_normal_5': DamageComponent('combat3', 'param6', 'electro', 'attack', 'normal'),
    'pactsworn_charged': DamageComponent('combat3', 'param7', 'electro', 'attack', 'charged'),
    'pactsworn_plunge_collision': DamageComponent('combat3', 'param9', 'electro', 'attack', 'plunge'),
    'pactsworn_low_plunge': DamageComponent('combat3', 'param10', 'electro', 'attack', 'plunge'),
    'pactsworn_high_plunge': DamageComponent('combat3', 'param11', 'electro', 'attack', 'plunge'),
    # 突破天赋一：落羽的裁择 · 渡荒之雷（视为元素战技伤害）
    'duststalker_bolt': DamageComponent(
        None, None, 'electro', 'attack', 'skill', fixed_multiplier=100, name='渡荒之雷',
    ),
    # 六命：羽仪·裁落钧衡 · 渡荒之雷（不产球，与突破一渡荒之雷使用不同 ICD 组）
    'c6_duststalker_bolt': DamageComponent(
        None, None, 'electro', 'attack', 'skill', fixed_multiplier=100, name='渡荒之雷（六命）',
    ),
    # 启示版（gcsim revelation=1，本地数据未收录）：渡荒之雷·星超导（直接星超导伤害，200% 攻击力）
    'duststalker_bolt_stellar': DamageComponent(
        None, None, 'electro', 'attack', None, fixed_multiplier=200, name='渡荒之雷·星超导',
    ),
    'c6_duststalker_bolt_stellar': DamageComponent(
        None, None, 'electro', 'attack', None, fixed_multiplier=200, name='渡荒之雷·星超导（六命）',
    ),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param7'),
    'pactsworn_extension': ('combat2', 'param3'),
    'skill_cooldown': ('combat2', 'param4'),
    'mortuary_cooldown': ('combat2', 'param5'),
    'pactsworn_charged_stamina': ('combat3', 'param8'),
    'burst_em_bonus': ('combat3', 'param12'),
    'burst_duration': ('combat3', 'param13'),
    'burst_cooldown': ('combat3', 'param14'),
    'burst_energy': ('combat3', 'param15'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '秘仪·律渊渡魂'
MORTUARY_RITE_NAME = '冥祭'
BURST_NAME = '圣仪·煟煌随狼行'
PACTSWORN_NAME = '启途誓使'
A1_NAME = '落羽的裁择'
A4_NAME = '九弓的执命'
ENDSEER_NAME = '末途真眼'
JUDICATION_NAME = '裁定'
DUSTSTALKER_BOLT_NAME = '渡荒之雷'
TALENT_NAMES = {
    'combat1': '七圣枪术',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}

C1_NAME = '立仪·俯览昼冥'
C2_NAME = '令仪·引谒归灵'
C3_NAME = '律仪·行度誓惩'
C4_NAME = '巡仪·蒇护禁罔'
C5_NAME = '幽仪·逝往星芒'
C6_NAME = '羽仪·裁落钧衡'
CONSTELLATION_NAMES = {
    'c1': C1_NAME,
    'c2': C2_NAME,
    'c3': C3_NAME,
    'c4': C4_NAME,
    'c5': C5_NAME,
    'c6': C6_NAME,
}
JACKAL_NAME = '豺祭'
TERMS = {
    MORTUARY_RITE_NAME: ('talents', 'combat2'),
    PACTSWORN_NAME: ('talents', 'combat3'),
    ENDSEER_NAME: ('talents', 'passive1'),
    JUDICATION_NAME: ('talents', 'passive1'),
    DUSTSTALKER_BOLT_NAME: ('talents', 'passive1'),
    JACKAL_NAME: ('constellations', 'c6'),
}

# 上游数值常量（供 validation.py 核对）
SKILL_COOLDOWN = 7.5
MORTUARY_COOLDOWN = 3.0
PACTSWORN_EXTENSION = 4.0
MAX_BURST_EXTENSIONS = 2
BURST_DURATION = 10.0
BURST_COOLDOWN = 20.0
BURST_EM_BONUS = 100.0

A1_MORTUARY_BONUS = 35.0
A1_BOLT_COUNT = 3
A1_BOLT_MULTIPLIER = 100.0

A4_NORMAL_EM_RATIO = 150.0
A4_BOLT_EM_RATIO = 250.0

C1_ATK_SPD = 20.0
C1_DURATION = 10.0

C2_ELECTRO_PER_STACK = 10.0
C2_DURATION = 4.0
C2_ICD = 0.1
C2_MAX_STACKS = 5

C4_ENERGY = 3.0
C4_MAX_PROCS = 5

C6_STACKS_GAINED = 4
C6_MAX_STACKS = 8
C6_DURATION = 8.0
C6_ICD = 0.4

# 按帧战斗时序（取自 gcsim）
BURST_DURATION_FRAMES = 712  # 10s 基础 + 112 帧动画缓冲
BURST_EXTENSION_FRAMES = 240
MORTUARY_HITMARK = 28
SKILL_CD_DELAY = 17
MORTUARY_CD_DELAY = 26
PARTICLE_ICD_FRAMES = 30  # 0.5s
PARTICLE_BONUS_CHANCE = 0.33  # 冥祭 33% 额外产 1 球
ENDSEER_FIRST_DELAY = 328
ENDSEER_REVELATION_FIRST_DELAY = 265
ENDSEER_INTERVAL = 234
ENDSEER_DURATION_FRAMES = 84
ENDSEER_DASH_EXTEND_FRAMES = 17

# 「启示」变体（gcsim revelation=1；本地 genshin-db 未收录，数值与时序取自 gcsim）
REVELATION_NAME = '启示'
REVELATION_PACTSWORN_FRAMES = 379
REVELATION_BOLT_MULTIPLIER = 200.0
A4_REVELATION_BOLT_EM_RATIO = 600.0
C1_REV_NAME = '并肩而起'
C1_REV_EM = 200.0
C2_REV_STELLAR_PER_STACK = 16.0
C4_REV_ENERGY = 20.0
C4_REV_ICD = 18.0

MECHANISMS = (
    {'id': 'character:cyno.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '施放元素战技', 'effect': '常态造成雷元素战技伤害；启途誓使状态下转而施展「冥祭」，延长启途誓使 4 秒（至多 2 次）',
     'implementation': 'gi_simulator.skills.cyno.mechanics:build_effects'},
    {'id': 'character:cyno.burst', 'name': BURST_NAME, 'phase': 'action / buffs',
     'condition': '施放元素爆发', 'effect': '进入「启途誓使」状态（基础 10 秒，至多延至 18 秒，退场解除）：元素精通 +100，普攻/重击/下落转为不可覆盖的雷元素伤害与爆发倍率',
     'implementation': 'gi_simulator.skills.cyno.mechanics:build_effects'},
    {'id': 'character:cyno.a1', 'name': A1_NAME, 'phase': 'action / before_hit',
     'condition': '突破一，启途誓使期间间歇进入「末途真眼」时施放战技', 'effect': '触发「裁定」：本次冥祭伤害 +35%，并发射 3 道 100% 攻击力的渡荒之雷（视为战技伤害）',
     'implementation': 'gi_simulator.skills.cyno.mechanics:apply_hit_modifiers'},
    {'id': 'character:cyno.a4', 'name': A4_NAME, 'phase': 'before_hit',
     'condition': '突破四', 'effect': '启途誓使普攻附加元素精通 150% 的基础伤害；渡荒之雷附加元素精通 250% 的基础伤害',
     'implementation': 'gi_simulator.skills.cyno.mechanics:apply_hit_modifiers'},
    {'id': 'character:cyno.c1', 'name': C1_NAME, 'phase': 'action / battle',
     'condition': '一命（需突破一），施放元素爆发或触发「裁定」', 'effect': '普通攻击攻速 +20%，持续 10 秒；只作用于在上一段普通攻击动画内开始的下一段普通攻击'
               '（gcsim 的普通攻击状态，首段不加速）',
     'implementation': 'gi_simulator.skills.cyno.battle:attack_speed'},
    {'id': 'character:cyno.c2', 'name': C2_NAME, 'phase': 'after_hit / buffs',
     'condition': '二命，普通攻击命中敌人（0.1 秒一次）', 'effect': '雷元素伤害加成 +10%，持续 4 秒，至多 5 层',
     'implementation': 'gi_simulator.skills.cyno.mechanics:after_hit'},
    {'id': 'character:cyno.c4', 'name': C4_NAME, 'phase': 'on_event',
     'condition': '四命，启途誓使期间触发感电/月感电/超导/星超导/超载/原激化/超激化/超绽放/雷扩散',
     'effect': '为除赛诺外所有队友恢复 3 点元素能量，每次爆发至多 5 次',
     'implementation': 'gi_simulator.skills.cyno.mechanics:on_event'},
    {'id': 'character:cyno.c6', 'name': C6_NAME, 'phase': 'after_hit',
     'condition': '六命（需突破一），施放爆发或触发「裁定」获得 4 层「豺祭」（至多 8 层，8 秒，退场/结束移除）',
     'effect': '普攻命中消耗 1 层发射 1 道渡荒之雷（0.4 秒一次）',
     'implementation': 'gi_simulator.skills.cyno.mechanics:after_hit'},
    {'id': 'character:cyno.revelation', 'name': f'{REVELATION_NAME}·律渊渡魂与渡荒之雷', 'phase': 'action / before_hit',
     'condition': '启示版（revelation）：非启途誓使时施放战技；或处于辉映·星超导时触发渡荒之雷',
     'effect': '战技使赛诺进入 6.32 秒（379 帧）启途誓使（不可延长）；辉映·星超导下渡荒之雷改为 200% 攻击力 + 600% 精通的直接星超导伤害',
     'implementation': 'gi_simulator.skills.cyno.mechanics:build_effects'},
    {'id': 'character:cyno.c1_revelation', 'name': f'{C1_NAME}·{REVELATION_NAME}', 'phase': 'action / buffs / battle',
     'condition': '启示版、一命，处于辉映·星超导进入启途誓使',
     'effect': '获得「并肩而起」（元素精通 +200）；切人时将剩余时间转移给新前台角色',
     'implementation': 'gi_simulator.skills.cyno.mechanics:collect_buffs'},
    {'id': 'character:cyno.c2_revelation', 'name': f'{C2_NAME}·{REVELATION_NAME}', 'phase': 'after_hit / buffs',
     'condition': '启示版、二命，持有「并肩而起」的角色普攻或重击命中（0.1 秒一次）',
     'effect': '持有者的直接星超导伤害 +16%，至多 5 层，随「并肩而起」持续',
     'implementation': 'gi_simulator.skills.cyno.mechanics:after_hit'},
    {'id': 'character:cyno.c4_revelation', 'name': f'{C4_NAME}·{REVELATION_NAME}', 'phase': 'on_event',
     'condition': '启示版、四命，持有「并肩而起」的队友触发相关反应（18 秒一次）',
     'effect': '为赛诺恢复 20 点元素能量',
     'implementation': 'gi_simulator.skills.cyno.mechanics:on_event'},
)

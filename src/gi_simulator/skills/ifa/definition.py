"""伊法：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import IFA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = IFA.character_id

TALENT_NAMES = {
    'combat1': '祛风妙仪',
    'combat2': '空天疾护',
    'combat3': '复合镇静域',
    'passive1': '场中医者视野',
    'passive2': '互助救援协议',
}
CONSTELLATION_NAMES = {
    'c1': '藤典药剂的备制',
    'c2': '祈祷弹道的助灵',
    'c4': '糜烂应体的置换',
    'c6': '羽结所庇的诺言',
}
TERMS = {
    '夜魂加持': ('talents', 'combat2'),
    '援护射击': ('talents', 'combat2'),
    '镇静标记': ('talents', 'combat3'),
    '救援要义': ('talents', 'passive1'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']
RESCUE_TERM = '救援要义'

NIGHTSOUL_MAX = 80.0
DRAIN_FIRST_DELAY = 4
DRAIN_INTERVAL = 6
DRAIN_PER_TICK = 0.8
DASH_NIGHTSOUL = 13.5
EXIT_EPSILON = 0.001
PLUNGE_WINDOW = 26

SKILL_PLUNGE_HITMARK = 39
BURST_HITMARK = 41
SEDATION_MARK_DELAY = 38
HEAL_ICD_FRAMES = 6
PARTICLES_LOW = 4
PARTICLES_HIGH = 5
PARTICLES_HIGH_CHANCE = 0.3

# 突破一「场中医者视野」与命座数值（gcsim asc.go / cons.go；本地描述未列出具体百分比系数）
A1_CAP = 150.0
A1_SWIRL_EC_PER_POINT = 1.5
A1_LUNAR_STELLAR_PER_POINT = 0.2
A4_EM = 80
A4_DURATION = 10.0

C1_ENERGY = 6.0
C1_ICD_FRAMES = 480
C2_THRESHOLD = 60.0
C2_EXTRA_MULTIPLIER = 3.0  # 超过 60 的部分按 4 倍计入（基础 1 倍 + 额外 3 倍）
C2_CAP_BONUS = 50.0
C4_EM = 100
C4_DURATION = 15.0
C6_CHANCE = 0.5
C6_MULT = 120
C6_EXTENSION_FRAMES = 11
C6_FOLLOWUP_DELAY = 12

SEDATION_ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo')

DEFINITION = CharacterDefinition.for_character(
    IFA,
    components={
        'normal_attack_1': DamageComponent('combat1', 'param1', 'anemo', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'anemo', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'anemo', 'attack', 'normal'),
        'charged_attack': DamageComponent('combat1', 'param4', 'anemo', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param6', 'anemo', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param7', 'anemo', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param8', 'anemo', 'attack', 'plunge'),
        'blessing_plunge_collision': DamageComponent('combat1', 'param6', 'anemo', 'attack', 'plunge', nightsoul=True),
        'blessing_low_plunge': DamageComponent('combat1', 'param7', 'anemo', 'attack', 'plunge', nightsoul=True),
        'tonic_shot': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'normal', nightsoul=True),
        'c6_tonic_shot': DamageComponent(
            None,
            None,
            'anemo',
            'attack',
            'normal',
            fixed_multiplier=C6_MULT,
            name=f'{C6_NAME} · 额外秘药弹',
            nightsoul=True,
        ),
        'burst_skill': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst', nightsoul=True),
        'sedation_mark': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst', nightsoul=True),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        'charged_stamina': ('combat1', 'param5'),
        'tonic_shot_heal_em': ('combat2', 'param2'),
        'tonic_shot_heal_flat': ('combat2', 'param3'),
        'nightsoul_max': ('combat2', 'param4'),
        'skill_cooldown': ('combat2', 'param5'),
        'burst_cooldown': ('combat3', 'param3'),
        'burst_energy': ('combat3', 'param4'),
    },
)

MECHANISMS = (
    {
        'id': 'character:ifa.skill_blessing',
        'name': f'{SKILL_NAME} · 夜魂加持',
        'phase': 'action / battle adapter',
        'condition': '施放元素战技且不处于夜魂加持中；再次点按、冲刺消耗、夜魂值耗尽、长按战技下落落地或退场时结束',
        'effect': '获得 80 点夜魂值并进入夜魂加持（每 6 帧消耗 0.8 点）；普攻与重击转为点按/长按「援护射击」发射秘药弹，命中产 4～5 颗风元素微粒（每次加持一次）并治疗全队；结束时进入 7.5 秒冷却并开放 26 帧低空下落窗口',
        'implementation': 'gi_simulator.skills.ifa.mechanics:build_effects',
    },
    {
        'id': 'character:ifa.skill_plunge',
        'name': f'{SKILL_NAME} · 夜魂下落',
        'phase': 'action / battle adapter',
        'condition': '夜魂加持中长按施放元素战技',
        'effect': '造成具有夜魂性质的风元素下落攻击伤害，第 39 帧落地结束夜魂加持并进入 7.5 秒冷却',
        'implementation': 'gi_simulator.skills.ifa.mechanics:build_effects',
    },
    {
        'id': 'character:ifa.burst_sedation',
        'name': f'{BURST_NAME} · 镇静标记',
        'phase': 'action / battle adapter',
        'condition': '元素爆发命中时敌人带有火/水/雷/冰元素附着',
        'effect': '按火 > 水 > 雷 > 冰优先级选定元素，38 帧后对敌人造成对应元素的具有夜魂性质的爆发伤害（2 秒内每 2 击附着一次）；四命固缚风场牵引延长不模拟',
        'implementation': 'gi_simulator.skills.ifa.battle:battle_adapter',
    },
    {
        'id': 'character:ifa.a1',
        'name': A1_NAME,
        'phase': 'prepare_reaction_damage',
        'condition': '突破一且伊法处于夜魂加持中',
        'effect': '按全队当前夜魂值总和获得「救援要义」（上限 150，命中时实时读取）：每点使全队扩散、感电伤害提高 1.5%，月感电、星扩散伤害提高 0.2%',
        'implementation': 'gi_simulator.skills.ifa.mechanics:prepare_reaction_damage',
    },
    {
        'id': 'character:ifa.a4',
        'name': A4_NAME,
        'phase': 'on_event / buffs',
        'condition': '突破四且队伍触发夜魂迸发',
        'effect': '伊法元素精通提升 80 点，持续 10 秒',
        'implementation': 'gi_simulator.skills.ifa.mechanics:on_event',
    },
    {
        'id': 'character:ifa.c1',
        'name': C1_NAME,
        'phase': 'battle resolved',
        'condition': '解锁一命且「援护射击」秘药弹命中敌人（8 秒冷却）',
        'effect': '为伊法恢复 6 点元素能量',
        'implementation': 'gi_simulator.skills.ifa.battle:battle_adapter',
    },
    {
        'id': 'character:ifa.c2',
        'name': C2_NAME,
        'phase': 'prepare_reaction_damage',
        'condition': '解锁二命与突破一，且伊法处于夜魂加持中',
        'effect': '全队夜魂值总和超过 60 的部分按 4 倍计入「救援要义」，且「救援要义」上限提升 50 点至 200',
        'implementation': 'gi_simulator.skills.ifa.mechanics:prepare_reaction_damage',
    },
    {
        'id': 'character:ifa.c4',
        'name': C4_NAME,
        'phase': 'action / buffs',
        'condition': '解锁四命并施放元素爆发',
        'effect': '伊法元素精通提升 100 点，持续 15 秒',
        'implementation': 'gi_simulator.skills.ifa.mechanics:build_effects',
    },
    {
        'id': 'character:ifa.c6',
        'name': C6_NAME,
        'phase': 'battle adapter / action',
        'condition': '解锁六命且长按进行「援护射击」',
        'effect': '50% 几率追加一发 120% 攻击力的风元素秘药弹（视为普通攻击伤害，具有夜魂性质，共用援护射击附着冷却，不产球不治疗）并延长动作 11 帧',
        'implementation': 'gi_simulator.skills.ifa.battle:battle_adapter',
    },
)

"""流浪者：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import WANDERER
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = WANDERER.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(WANDERER, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'anemo', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'anemo', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'anemo', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'anemo', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param5', 'anemo', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param7', 'anemo', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'anemo', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'anemo', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
    'a4_arrow': DamageComponent(
        None, None, 'anemo', 'attack', None, fixed_multiplier=35, name='梦迹一风·风矢',
    ),
    'a4_arrow_c1': DamageComponent(
        None, None, 'anemo', 'attack', None, fixed_multiplier=60, name='梦迹一风·风矢（一命）',
    ),
    'c6_extra': DamageComponent(
        None, None, 'anemo', 'attack', 'normal', fixed_multiplier=0, name='祝言·霞幕倾松风',
    ),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param6'),
    'windfavored_normal_ratio': ('combat2', 'param2'),
    'windfavored_charged_ratio': ('combat2', 'param3'),
    'initial_points': ('combat2', 'param4'),
    'skill_cooldown': ('combat2', 'param5'),
    'burst_cooldown': ('combat3', 'param2'),
    'burst_energy': ('combat3', 'param3'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '羽画·风姿华歌'
WINDFAVORED_NAME = '优风倾姿'
WINDFAVORED_NORMAL_NAME = '空居·不生断'
WINDFAVORED_CHARGED_NAME = '空居·刀风界'
POINTS_NAME = '空居力'
BURST_NAME = '狂言·式乐五番'
A1_NAME = '拾玉得花'
A4_NAME = '梦迹一风'
DESCENT_NAME = '倾落'
TALENT_NAMES = {
    'combat1': '行幡鸣弦',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}

C1_NAME = '初番·茂风流羽行'
C2_NAME = '二番·箙岛廓白浪'
C3_NAME = '三番·久世舞夕颜'
C4_NAME = '四番·花月歌浮舟'
C5_NAME = '末番·今昔渡来殿'
C6_NAME = '祝言·霞幕倾松风'
CONSTELLATION_NAMES = {
    'c1': C1_NAME,
    'c2': C2_NAME,
    'c3': C3_NAME,
    'c4': C4_NAME,
    'c5': C5_NAME,
    'c6': C6_NAME,
}

TERMS = {
    WINDFAVORED_NAME: ('talents', 'combat2'),
    WINDFAVORED_NORMAL_NAME: ('talents', 'combat2'),
    WINDFAVORED_CHARGED_NAME: ('talents', 'combat2'),
    POINTS_NAME: ('talents', 'combat2'),
    DESCENT_NAME: ('talents', 'passive2'),
}

# 上游数值常量（供 validation.py 核对）
CHARGED_STAMINA = 50.0
INITIAL_POINTS = 100
SKILL_COOLDOWN = 6.0
BURST_COOLDOWN = 15.0
BURST_HITS = 5

A1_HYDRO_POINTS = 20
A1_PYRO_ATK_PERCENT = 30.0
A1_CRYO_CRIT_RATE = 20.0
A1_ELECTRO_ENERGY = 0.8
A1_ELECTRO_ICD = 0.2
A1_MAX_ELEMENTS = 2
A1_ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo')

A4_BASE_PROB = 0.16
A4_PROB_STEP = 0.12
A4_ICD = 0.1
A4_ARROW_COUNT = 4
A4_ARROW_MULTIPLIER = 35.0

C1_ATK_SPD = 10.0
C1_A4_ARROW_BONUS = 25.0
C1_A4_ARROW_MULTIPLIER = A4_ARROW_MULTIPLIER + C1_A4_ARROW_BONUS

C2_BURST_DMG_PER_POINT = 4.0
C2_BURST_DMG_MAX = 200.0

C4_MAX_ELEMENTS = 3

C6_EXTRA_RATIO = 0.4
C6_POINT_THRESHOLD = 40
C6_POINT_RESTORE = 4
C6_ICD = 0.2
C6_MAX_PROCS = 5

# 按帧战斗时序（取自 gcsim）
WINDFAVORED_DURATION = 20.0
WINDFAVORED_DURATION_FRAMES = 1200
DRAIN_INTERVAL_FRAMES = 6
DRAIN_PER_TICK = 1
DASH_POINT_COST = 15
FALL_DELAY_FRAMES = 26
PLUNGE_FALL_DELAY_FRAMES = 7
PLUNGE_AVAILABLE_FRAMES = 26
PARTICLE_ICD_FRAMES = 120
A1_ELECTRO_ICD_FRAMES = 12
A4_ICD_FRAMES = 6
A4_PREVENT_FRAMES = 20
A4_RELEASE_FRAMES = (16, 18, 21, 25)
A4_TRAVEL_FRAMES = 30
C6_EXTRA_DELAY_FRAMES = 8
C6_ICD_FRAMES = 12
BURST_SNAPSHOT_FRAME = 55
BURST_HIT_FRAMES = (92, 98, 104, 110, 116)
LOW_PLUNGE_HITMARK = 41
PLUNGE_COLLISION_HITMARK = 36
NORMAL_TRAVEL_DEFAULT = 5

PLUNGE_PARAMS = frozenset({'collision'})
NORMAL_PARAMS = frozenset({'travel'})

MECHANISMS = (
    {
        'id': 'character:wanderer.skill',
        'name': SKILL_NAME,
        'phase': 'action / battle',
        'condition': '施放元素战技',
        'effect': '造成 1 次风元素伤害并进入「优风倾姿」状态（最长 20 秒，空居力 100 点、每 6 帧消耗 1 点，期间不可切人）。'
                  '普攻与重击转为「空居·不生断」与「空居·刀风界」（重击不耗体力，倍率分别为战技倍率乘以对应普攻/重击倍率）。'
                  '点数归零（在下一个动作时）或再次施放战技时退出（结束时产生 26 帧下落延迟，再按战技后接低空下落为 7 帧），战技 6 秒冷却从退出时起算；状态内普重命中每 2 秒至多产 1 个风微粒。',
        'implementation': 'gi_simulator.skills.wanderer.mechanics:build_effects',
    },
    {
        'id': 'character:wanderer.burst',
        'name': BURST_NAME,
        'phase': 'action / battle',
        'condition': '施放元素爆发',
        'effect': '造成 5 段风元素范围伤害（第 55 帧锁面板，第 92/98/104/110/116 帧命中）。若处于优风倾姿状态，使用对应帧表并在施放时清零空居力；状态与突破一增益保留到下一个动作，下一个动作退出状态并计入 26 帧下落延迟（切人时直接退出，gcsim 同）。',
        'implementation': 'gi_simulator.skills.wanderer.mechanics:build_effects',
    },
    {
        'id': 'character:wanderer.a1',
        'name': A1_NAME,
        'phase': 'action / buffs / after_hit',
        'condition': '突破一，施放羽画·风姿华歌时接触水/火/冰/雷元素（至多 2 种）',
        'effect': '本次优风倾姿获得对应强化（状态结束时移除）：水=空居力上限与当前点数 +20；火=攻击力 +30%；冰=暴击率 +20%；雷=普攻/重击命中恢复 0.8 点能量（每 0.2 秒至多一次）。',
        'implementation': 'gi_simulator.skills.wanderer.mechanics:collect_buffs',
    },
    {
        'id': 'character:wanderer.a4',
        'name': A4_NAME,
        'phase': 'after_hit / action / battle',
        'condition': '突破四，优风倾姿下空居·不生断或空居·刀风界命中敌人（每 0.1 秒至多判定一次）',
        'effect': '基础 16% 概率获得「倾落」（未触发则下次 +12%）；按帧战斗使用战斗 RNG 抽样（期望模式下同样按状态路径抽样），显式模式可通过 trigger_a4 指定或使用确定性默认。'
                  '持有倾落时下次空中加速不消耗空居力，并在 16/18/21/25 帧发射 4 枚风矢（飞行 30 帧，独立 1 秒附着冷却），各造成 35% 攻击力风伤。',
        'implementation': 'gi_simulator.skills.wanderer.mechanics:after_hit',
    },
    {
        'id': 'character:wanderer.c1',
        'name': C1_NAME,
        'phase': 'battle / action',
        'condition': '一命，处于优风倾姿状态',
        'effect': '空居·不生断与空居·刀风界攻速 +10%；解锁突破四时，风矢倍率提升至 60% 攻击力。',
        'implementation': 'gi_simulator.skills.wanderer.battle:attack_speed',
    },
    {
        'id': 'character:wanderer.c2',
        'name': C2_NAME,
        'phase': 'before_hit',
        'condition': '二命，在优风倾姿状态下施放狂言·式乐五番',
        'effect': '依据（空居力上限 − 当前空居力）每点使本次元素爆发伤害 +4%，至多 +200%。',
        'implementation': 'gi_simulator.skills.wanderer.mechanics:apply_hit_modifiers',
    },
    {
        'id': 'character:wanderer.c4',
        'name': C4_NAME,
        'phase': 'action',
        'condition': '四命（需突破一），施放羽画·风姿华歌至少触发 1 种拾玉得花效果',
        'effect': '从剩余未触发元素中随机额外获得 1 种强化（至多同时持有 3 种；按帧战斗使用战斗 RNG，显式模式可通过 c4_element 指定）。',
        'implementation': 'gi_simulator.skills.wanderer.mechanics:build_effects',
    },
    {
        'id': 'character:wanderer.c6',
        'name': C6_NAME,
        'phase': 'after_hit / battle',
        'condition': '六命，优风倾姿下主动施放的空居·不生断命中敌人',
        'effect': '8 帧后额外造成原伤害 40% 的风元素普攻伤害（独立 2 秒附着冷却）；空居力低于 40 点时恢复 4 点（每 0.2 秒至多一次，每次状态至多 5 次）。',
        'implementation': 'gi_simulator.skills.wanderer.mechanics:after_hit',
    },
)

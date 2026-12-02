"""七七：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import QIQI

CHARACTER_ID = QIQI.character_id
ENERGY_MAX = 80

DEFINITION = CharacterDefinition.for_character(QIQI, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_1': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack_hit_1': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_attack_hit_2': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param8', 'cryo', 'attack', 'skill'),
    'herald_tick': DamageComponent('combat2', 'param5', 'cryo', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param3', 'cryo', 'attack', 'burst'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param7'),
    'skill_hit_heal_percent': ('combat2', 'param1'),
    'skill_hit_heal_flat': ('combat2', 'param2'),
    'skill_cont_heal_percent': ('combat2', 'param3'),
    'skill_cont_heal_flat': ('combat2', 'param4'),
    'skill_duration': ('combat2', 'param6'),
    'skill_cooldown': ('combat2', 'param7'),
    'burst_heal_percent': ('combat3', 'param1'),
    'burst_heal_flat': ('combat3', 'param2'),
    'burst_duration': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '仙法·寒病鬼差'
BURST_NAME = '仙法·救苦度厄'
A1_NAME = '延命妙法'
A4_NAME = '玉签偶开'
TALENT_NAMES = {'combat1': '云来古剑法', 'combat2': SKILL_NAME, 'combat3': BURST_NAME,
                'passive1': A1_NAME, 'passive2': A4_NAME}
C1_NAME = '寒苦回向'
C2_NAME = '冰寒蚀骨'
C4_NAME = '天威压众'
C6_NAME = '起死回骸'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
HERALD_NAME = '寒病鬼差'
TALISMAN_NAME = '度厄真符'
TERMS = {HERALD_NAME: ('talents', 'combat2'), TALISMAN_NAME: ('talents', 'combat3')}

# 描述中的数值；validation.py 核对描述。
HERALD_DURATION = 15
SKILL_COOLDOWN = 30
TALISMAN_DURATION = 15
BURST_COOLDOWN = 20
A1_INCOMING_HEALING = 20
A1_DURATION = 8
A4_CHANCE = .5
A4_DURATION = 6
A4_COOLDOWN = 30
C1_ENERGY = 2
C2_BONUS = 15

# 按帧战斗（gcsim，标准非启示版 revelation=0）：
# 寒病鬼差第 0 帧激活并持续 901 帧（15s+1f），第 3 帧进 30 秒冷却，第 32 帧锁定面板并造成初始伤害与首跳持续治疗；
# 之后每 270 帧（4.5s）持续治疗当前场上角色（共 4 次：32/302/572/842 帧）；
# 寒病鬼差路径伤害在初始命中后 64 帧首跳（第 96 帧），此后按 135/60 帧交替（共 9 跳：96/231/291/426/486/621/681/816/876 帧）；
# 仙法·救苦度厄第 0 帧进 20 秒冷却、第 8 帧耗 80 能量、第 40 帧施加 15 秒度厄真符、第 82 帧造成 2U 冰元素伤害；
# 度厄真符治疗冷却为 60 帧闭区间（gcsim Tag >= F，即至少间隔 61 帧）。
SKILL_HITMARK = 32
SKILL_DURATION_FRAMES = 901
SKILL_HEAL_INTERVAL = 270
SKILL_FIRST_TICK_DELAY = 64
SKILL_TICK_INTERVALS = (135, 60)
BURST_TALISMAN_FRAMES = 900
A4_TALISMAN_FRAMES = 360
A4_ICD_FRAMES = 1800
TALISMAN_HEAL_ICD_FRAMES = 61
COLLISION_OFFSET = 6
PLUNGE_PARAMS = frozenset(('collision',))

MECHANISMS = (
    {'id': 'character:qiqi.skill', 'name': SKILL_NAME, 'phase': 'action / battle adapter',
     'condition': '施放元素战技',
     'effect': '造成 1U 冰元素伤害并召唤持续 15 秒的寒病鬼差（第 32 帧锁面板）；立即与每 4.5 秒治疗当前场上角色（共 4 次），'
               '并交替按 135/60 帧造成 9 次寒病鬼差冰元素伤害（与初始伤害共用附着冷却）；原版战技不产球',
     'implementation': 'gi_simulator.skills.qiqi.mechanics:build_effects'},
    {'id': 'character:qiqi.skill_on_hit_heal', 'name': f'{HERALD_NAME}·命中治疗', 'phase': 'after_hit / battle adapter',
     'condition': '寒病鬼差存在期间，七七的普通攻击或重击命中敌人',
     'effect': '基于寒病鬼差锁定面板时的攻击力与治疗加成，为全队恢复生命值',
     'implementation': 'gi_simulator.skills.qiqi.mechanics:on_hit_heal_effect'},
    {'id': 'character:qiqi.burst', 'name': BURST_NAME, 'phase': 'action / battle adapter',
     'condition': '施放元素爆发',
     'effect': '第 40 帧为敌人施加持续 15 秒的度厄真符，第 82 帧造成 2U 冰元素伤害',
     'implementation': 'gi_simulator.skills.qiqi.mechanics:build_effects'},
    {'id': 'character:qiqi.talisman_heal', 'name': f'{TALISMAN_NAME}·受击治疗', 'phase': 'battle adapter / action',
     'condition': '处于度厄真符标记下的敌人受到伤害（间隔 61 帧，gcsim 同）',
     'effect': '基于七七当前攻击力与治疗加成，为造成伤害的角色恢复生命值',
     'implementation': 'gi_simulator.skills.qiqi.mechanics:talisman_heal_effect'},
    {'id': 'character:qiqi.a1', 'name': A1_NAME, 'phase': 'on_event',
     'condition': '突破一，寒病鬼差存在期间当前场上角色触发元素反应',
     'effect': '该角色受治疗加成提升 20%，持续 8 秒',
     'implementation': 'gi_simulator.skills.qiqi.mechanics:on_event'},
    {'id': 'character:qiqi.a4', 'name': A4_NAME, 'phase': 'after_hit / battle adapter',
     'condition': '突破四，七七的普通攻击或重击命中敌人（50% 几率，30 秒一次）',
     'effect': '为敌人施加持续 6 秒的度厄真符（不覆盖剩余时间不少于 6 秒的度厄真符）',
     'implementation': 'gi_simulator.skills.qiqi.mechanics:after_hit'},
    {'id': 'character:qiqi.c1', 'name': C1_NAME, 'phase': 'after_hit',
     'condition': '一命，寒病鬼差周期伤害命中被度厄真符标记的敌人',
     'effect': '为七七恢复 2 点元素能量',
     'implementation': 'gi_simulator.skills.qiqi.mechanics:after_hit'},
    {'id': 'character:qiqi.c2', 'name': C2_NAME, 'phase': 'before_hit', 'snapshot': 'live',
     'condition': '二命，七七的普通攻击或重击命中受冰元素或冻结影响的敌人',
     'effect': '造成的伤害提升 15%（命中时判定）',
     'implementation': 'gi_simulator.skills.qiqi.mechanics:before_hit'},
)

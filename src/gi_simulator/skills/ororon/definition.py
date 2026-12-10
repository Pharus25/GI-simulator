"""欧洛伦：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import ORORON

CHARACTER_ID = ORORON.character_id
ENERGY_MAX = 60

HYPERSENSE_MULTIPLIER = 160  # 突破一显象超感：攻击力的 160%
C6_HYPERSENSE_RATIO = 200    # 六命：施放爆发时触发原本 200% 伤害的显象超感

DEFINITION = CharacterDefinition.for_character(ORORON, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'aimed_shot': DamageComponent('combat1', 'param4', 'none', 'attack', 'charged'),
    'charged_attack': DamageComponent('combat1', 'param5', 'electro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param6', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill', nightsoul=True),
    'burst': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst', nightsoul=True),
    'soundwave': DamageComponent('combat3', 'param2', 'electro', 'attack', 'burst', nightsoul=True),
    # 显象超感不属于普攻 / 重击 / 下落 / 战技 / 爆发伤害（gcsim AttackTagNone）。
    'hypersense': DamageComponent(None, None, 'electro', 'attack', None, fixed_multiplier=HYPERSENSE_MULTIPLIER,
                                  name='显象超感', nightsoul=True),
    'c6_hypersense': DamageComponent(None, None, 'electro', 'attack', None,
                                     fixed_multiplier=HYPERSENSE_MULTIPLIER * C6_HYPERSENSE_RATIO / 100,
                                     name='显象超感（六命）', nightsoul=True),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'skill_cooldown': ('combat2', 'param2'),
    'oculus_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '暝色缒索'
BURST_NAME = '黯声回响'
A1_NAME = '夜翳的通感'
A4_NAME = '灵相的触媒'
TALENT_NAMES = {'combat1': '宿灵闪箭', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '林雾间的行迹'
C2_NAME = '藏蜜酒的王蜂'
C4_NAME = '如夜风的谜烟'
C6_NAME = '致深泉的颂赞'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
HYPERSENSE_NAME = '显象超感'
BLESSING_NAME = '夜魂加持·欧洛伦'
OCULUS_NAME = '超音灵眼'
SEAL_NAME = '灵相之印'
MARK_NAME = '夜暝'
C2_STATUS_NAME = '灵式超感'
TERMS = {HYPERSENSE_NAME: ('talents', 'passive1'), BLESSING_NAME: ('talents', 'passive1'),
         OCULUS_NAME: ('talents', 'combat3'), SEAL_NAME: ('talents', 'passive2'), MARK_NAME: ('constellations', 'c1'),
         C2_STATUS_NAME: ('constellations', 'c2')}

NIGHTSOUL_MAX = 80
A1_BURST_GAIN = 40
A1_HIT_GAIN = 5
A1_HIT_INTERVAL = .3
A1_HIT_LIMIT = 10
A1_WINDOW = 15
HYPERSENSE_COST = 10
HYPERSENSE_INTERVAL = 1.8
BLESSING_DURATION = 6
SEAL_DURATION = 15
SEAL_ENERGY = 3
SEAL_INTERVAL = 1
SEAL_LIMIT = 3
C1_DURATION = 12
C1_BONUS = 50
C2_DURATION = 9
C2_BONUS = 8
C2_MAX = 32
C4_SPEED = 25
C4_ENERGY = 8
C6_ATTACK = 10
C6_DURATION = 9
C6_MAX_STACKS = 3

# 按帧战斗（gcsim）：宿灵球第 31 帧出手、飞行 10 帧后命中，首次命中产 3 个雷元素微粒；显象超感在触发后 12 帧命中。
# 超音灵眼自施放起每 60 帧（四命 45 帧）攻击一次，持续 9 秒，到期当帧不再攻击（共 8 / 11 次）。
HYPERSENSE_DELAY = 12
OCULUS_INTERVAL = 60
C4_OCULUS_INTERVAL = 45
OCULUS_FRAMES = 540
PARTICLE_COUNT = 3


MECHANISMS = (
    {'id': 'character:ororon.skill', 'name': SKILL_NAME, 'phase': 'action / after_hit',
     'condition': '施放元素战技', 'effect': '宿灵球的雷元素伤害（单目标模型只命中一次，一命的额外弹跳不模拟）；命中产生 3 个雷元素微粒',
     'implementation': 'gi_simulator.skills.ororon.mechanics:build_effects'},
    {'id': 'character:ororon.burst', 'name': BURST_NAME, 'phase': 'action / periodic',
     'condition': '施放元素爆发', 'effect': '秘仪的雷元素范围伤害，并召唤超音灵眼：9 秒内每秒造成一次音波碰撞伤害',
     'implementation': 'gi_simulator.skills.ororon.mechanics:build_effects'},
    {'id': 'character:ororon.a1_gain', 'name': A1_NAME, 'phase': 'on_event / on_party_damage',
     'condition': '突破一；队伍触发夜魂迸发，或施放战技后 15 秒内其他角色的水 / 雷元素攻击命中（0.3 秒一次，至多 10 次）',
     'effect': '获得 40 / 5 点夜魂值（上限 80 点）',
     'implementation': 'gi_simulator.skills.ororon.mechanics:gain_nightsoul'},
    {'id': 'character:ororon.hypersense', 'name': HYPERSENSE_NAME, 'phase': 'on_event / on_party_damage',
     'condition': '突破一；敌人触发感电或月感电，或其他角色造成具有夜魂性质的伤害；拥有至少 10 点夜魂值（1.8 秒一次）',
     'effect': '消耗 10 点夜魂值进入夜魂加持（6 秒），12 帧后造成攻击力 160% 的雷元素伤害（具有夜魂性质）',
     'implementation': 'gi_simulator.skills.ororon.mechanics:trigger_hypersense'},
    {'id': 'character:ororon.a4', 'name': A4_NAME, 'phase': 'after_hit / on_party_damage',
     'condition': '突破四，宿灵球命中后 15 秒内当前场上角色的普攻、重击或下落攻击命中（1 秒一次，至多 3 次）',
     'effect': '为该角色恢复 3 点元素能量；欧洛伦在后台时也为欧洛伦恢复 3 点',
     'implementation': 'gi_simulator.skills.ororon.mechanics:seal_energy'},
    {'id': 'character:ororon.c1', 'name': C1_NAME, 'phase': 'after_hit / before_hit',
     'condition': '一命，突破一，宿灵球命中', 'effect': '敌人获得夜暝（12 秒），显象超感对其伤害提升 50%（不含六命的显象超感）',
     'implementation': 'gi_simulator.skills.ororon.mechanics:apply_hit_modifiers'},
    {'id': 'character:ororon.c2', 'name': C2_NAME, 'phase': 'action / buffs',
     'condition': '二命，施放元素爆发', 'effect': '9 秒内雷元素伤害加成提升 8%（额外命中其他敌人的提升在单目标模型中不触发）',
     'implementation': 'gi_simulator.skills.ororon.mechanics:collect_buffs'},
    {'id': 'character:ororon.c4', 'name': C4_NAME, 'phase': 'action / battle',
     'condition': '四命，施放元素爆发', 'effect': '超音灵眼攻击间隔缩短为 45 帧；秘仪命中时恢复 8 点元素能量',
     'implementation': 'gi_simulator.skills.ororon.mechanics:after_hit'},
    {'id': 'character:ororon.c6', 'name': C6_NAME, 'phase': 'action / buffs',
     'condition': '六命，突破一', 'effect': '触发显象超感后当前场上角色攻击力提升 10%（9 秒，至多 3 层，各层独立计时）；'
     '施放元素爆发时触发一次 200% 伤害的显象超感',
     'implementation': 'gi_simulator.skills.ororon.mechanics:collect_buffs'},
    {'id': 'character:ororon.expire', 'name': '欧洛伦状态到期', 'phase': 'expiry',
     'condition': '各窗口与限频到期', 'effect': '结束夜魂加持、战技后窗口、灵相之印、夜暝、灵式超感，恢复各限频',
     'implementation': 'gi_simulator.skills.ororon.mechanics:expire_ororon'},
    {'id': 'character:ororon.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.ororon.definition:talent_level'},
)

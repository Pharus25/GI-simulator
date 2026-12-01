"""阿罗夏：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import ALYOSHA

CHARACTER_ID = ALYOSHA.character_id
ENERGY_MAX = 70

DEFINITION = CharacterDefinition.for_character(ALYOSHA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'skill_press': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
    'skill_hold': DamageComponent('combat2', 'param2', 'electro', 'attack', 'skill'),
    'field': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
    'tugarin': DamageComponent('combat3', 'param2', 'electro', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'skill_cooldown': ('combat2', 'param3'),
    'mark_duration': ('combat2', 'param4'),
    'precision_attack': ('combat2', 'param5'),
    'precision_duration': ('combat2', 'param6'),
    'burst_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '伏袭霆击'
BURST_NAME = '守猎进踞'
A1_NAME = '惊醒沉睡的林线'
A4_NAME = '告别冬麦与残叶'
STELLAR_NAME = '星赴险域'
TALENT_NAMES = {'combat1': '角枪驰弋', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME, 'passive3': STELLAR_NAME}
C1_NAME = '寒谷轰雷'
C2_NAME = '长嗥远讯'
C4_NAME = '衔取猎品'
C6_NAME = '复夺旌幡'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
MARK_NAME = '弋猎印记'
PRECISION_NAME = '猎者之准'
TUGARIN_NAME = '图加林'
FIELD_NAME = '轰霆猎场'
RADIANCE_NAME = '辉映·星超导'
TERMS = {MARK_NAME: ('talents', 'combat2'), PRECISION_NAME: ('talents', 'passive3'),
         TUGARIN_NAME: ('talents', 'combat3'), FIELD_NAME: ('talents', 'combat3'),
         RADIANCE_NAME: ('talents', 'passive3')}

# 天赋与命座描述中的数值（百分点、点数或秒）；validation.py 核对描述。
A1_HEAL_ATTACK = 120            # 图加林攻击时治疗当前场上角色：攻击力的 120%
A4_PER_ER = .35                 # 每 1% 元素充能效率提升战技与爆发伤害 0.35%（gcsim 按含基础 100% 的总充能计）
A4_MAX = 70
STELLAR_BONUS = 20              # 辉映·星超导：猎者之准使场上角色的星超导反应伤害提升 20%（每层，gcsim）
C1_ENERGY = 15
C1_INTERVAL = 18
C2_DURATION = 6                 # 二命：爆发持续时间延长 6 秒
C4_HEAL_ATTACK = 60
C6_STACKS = 2
C6_MASTERY = 100

# 按帧战斗（gcsim）：
# 弋猎印记与猎者之准在命中后 6 帧结算：敌人已有印记时移除印记并获得（或叠加）猎者之准，否则施加印记（图加林的攻击只激活、
# 不施加）。普攻第四段、战技点按 / 长按施加印记；二命时轰霆猎场每次伤害后直接为敌人施加印记（gcsim 测试结论：不由图加林
# 施加）。战技命中产生 5 个雷元素微粒（0.5 秒一次）。
# 爆发不造成伤害：第 79 帧起每 118 帧（持续时间内）轰霆猎场造成一次伤害，图加林在每次猎场伤害后 39 帧攻击（不检查持续
# 时间），两者共用附着冷却组（1.6 秒内第 1 次附着，即只有猎场附着）。
MARK_DELAY_FRAMES = 6
SKILL_PARTICLES = 5
PARTICLE_GATE_FRAMES = 30
FIELD_FIRST_FRAMES = 79
FIELD_INTERVAL_FRAMES = 118
TUGARIN_DELAY_FRAMES = 39

MECHANISMS = (
    {
        'id': 'character:alyosha.skill', 'name': SKILL_NAME, 'phase': 'action',
        'condition': '点按或长按施放元素战技',
        'effect': '造成雷元素伤害（点按与长按倍率不同），对命中的敌人施加弋猎印记；命中产生 5 个雷元素微粒（0.5 秒一次）',
        'implementation': 'gi_simulator.skills.alyosha.mechanics:build_effects',
    },
    {
        'id': 'character:alyosha.mark', 'name': MARK_NAME, 'phase': 'after_hit / battle adapter',
        'condition': '普攻第四段、元素战技或图加林命中（按帧战斗在命中后 6 帧）',
        'effect': '敌人已处于弋猎印记时移除印记并获得猎者之准（未处于猎者之准时层数从 0 开始），否则施加弋猎印记'
                  '（图加林只激活、不施加）；印记持续 15 秒',
        'implementation': 'gi_simulator.skills.alyosha.mechanics:mark_hit',
    },
    {
        'id': 'character:alyosha.precision', 'name': PRECISION_NAME, 'phase': 'buffs',
        'condition': '处于猎者之准（15 秒）',
        'effect': '当前场上角色攻击力按战技等级提升（每层）',
        'implementation': 'gi_simulator.skills.alyosha.mechanics:collect_buffs',
    },
    {
        'id': 'character:alyosha.burst', 'name': BURST_NAME, 'phase': 'action / battle adapter',
        'condition': '施放元素爆发',
        'effect': '持续 14 秒：每 2 秒轰霆猎场造成雷元素范围伤害，图加林随后撕咬造成雷元素伤害并激活弋猎印记',
        'implementation': 'gi_simulator.skills.alyosha.battle:battle_adapter',
    },
    {
        'id': 'character:alyosha.a1', 'name': A1_NAME, 'phase': 'action',
        'condition': '突破一；图加林进行攻击',
        'effect': '为当前场上角色恢复阿罗夏攻击力 120% 的生命值',
        'implementation': 'gi_simulator.skills.alyosha.mechanics:tugarin_effects',
    },
    {
        'id': 'character:alyosha.a4', 'name': A4_NAME, 'phase': 'buffs',
        'condition': '突破四',
        'effect': '阿罗夏的元素战技与元素爆发伤害提升，每 1% 元素充能效率提升 0.35%，至多 70%（引擎换算）',
        'implementation': 'gi_simulator.skills.alyosha.mechanics:collect_buffs',
    },
    {
        'id': 'character:alyosha.stellar', 'name': STELLAR_NAME, 'phase': 'prepare_reaction_damage',
        'condition': '阿罗夏处于辉映·星超导（极星辉域中）且处于猎者之准',
        'effect': '当前场上角色造成的星超导反应伤害提升 20%（每层猎者之准）',
        'implementation': 'gi_simulator.skills.alyosha.mechanics:prepare_reaction_damage',
    },
    {
        'id': 'character:alyosha.c1', 'name': C1_NAME, 'phase': 'battle adapter',
        'condition': '一命；队伍中的角色对敌人触发雷元素相关反应',
        'effect': '为阿罗夏恢复 15 点元素能量，18 秒一次',
        'implementation': 'gi_simulator.skills.alyosha.battle:battle_adapter',
    },
    {
        'id': 'character:alyosha.c2', 'name': C2_NAME, 'phase': 'action',
        'condition': '二命',
        'effect': '爆发持续时间延长 6 秒；轰霆猎场每次造成伤害后为敌人施加弋猎印记（gcsim 测试结论，不激活已有印记）',
        'implementation': 'gi_simulator.skills.alyosha.mechanics:field_effects',
    },
    {
        'id': 'character:alyosha.c4', 'name': C4_NAME, 'phase': 'action',
        'condition': '四命；图加林进行攻击',
        'effect': '为生命值百分比最低的角色恢复阿罗夏攻击力 60% 的生命值',
        'implementation': 'gi_simulator.skills.alyosha.mechanics:tugarin_effects',
    },
    {
        'id': 'character:alyosha.c6', 'name': C6_NAME, 'phase': 'buffs',
        'condition': '六命',
        'effect': '猎者之准至多叠加 2 层；2 层时当前场上角色元素精通提升 100 点',
        'implementation': 'gi_simulator.skills.alyosha.mechanics:collect_buffs',
    },
    {
        'id': 'character:alyosha.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.alyosha.definition:talent_level',
    },
)

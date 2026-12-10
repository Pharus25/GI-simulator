"""宵宫：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import YOIMIYA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = YOIMIYA.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(YOIMIYA, {
    'normal_attack_1_hit_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_1_hit_2': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_1': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'aimed_shot': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_attack': DamageComponent('combat1', 'param7', 'pyro', 'attack', 'charged'),
    'kindling_arrow': DamageComponent('combat1', 'param8', 'pyro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'burst': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
    'aurous_blaze': DamageComponent('combat3', 'param2', 'pyro', 'attack', 'burst'),
    # 六命额外炽焰箭：一段与四段为 2 击连射，原伤害合计为单段倍率的 2 倍，故 60% 为单段倍率的 120%；其余三段为 60%。
    # 实际施放时再乘以焰硝庭火舞的炽焰箭倍率系数（combat2.param4）。
    'c6_kindling_1': DamageComponent('combat1', 'param1', 'pyro', 'attack', 'normal', ratio=1.2,
                                     name='炽焰箭·长野原龙势流星群（一段）'),
    'c6_kindling_2': DamageComponent('combat1', 'param2', 'pyro', 'attack', 'normal', ratio=0.6,
                                     name='炽焰箭·长野原龙势流星群（二段）'),
    'c6_kindling_3': DamageComponent('combat1', 'param3', 'pyro', 'attack', 'normal', ratio=0.6,
                                     name='炽焰箭·长野原龙势流星群（三段）'),
    'c6_kindling_4': DamageComponent('combat1', 'param4', 'pyro', 'attack', 'normal', ratio=1.2,
                                     name='炽焰箭·长野原龙势流星群（四段）'),
    'c6_kindling_5': DamageComponent('combat1', 'param5', 'pyro', 'attack', 'normal', ratio=0.6,
                                     name='炽焰箭·长野原龙势流星群（五段）'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'blazing_arrow_ratio': ('combat2', 'param4'),
    'skill_duration': ('combat2', 'param2'),
    'skill_cooldown': ('combat2', 'param3'),
    'burst_interval': ('combat3', 'param3'),
    'burst_duration': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '焰硝庭火舞'
BURST_NAME = '琉金云间草'
A1_NAME = '袖火百景图'
A4_NAME = '炎昼风物诗'
TALENT_NAMES = {
    'combat1': '烟火打扬',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}
C1_NAME = '赤玉琉金'
C2_NAME = '万灯送火'
C4_NAME = '花火职人心得'
C6_NAME = '长野原龙势流星群'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
NIWABI_TERM = '庭火焰硝'
BLAZING_ARROW_TERM = '炽焰箭'
KINDLING_ARROW_TERM = '焰硝矢'
AUROUS_BLAZE_TERM = '琉金火光'
TERMS = {
    NIWABI_TERM: ('talents', 'combat2'),
    BLAZING_ARROW_TERM: ('talents', 'combat2'),
    KINDLING_ARROW_TERM: ('talents', 'combat1'),
    AUROUS_BLAZE_TERM: ('talents', 'combat3'),
}

# 描述与上游常量；validation.py 核对。
SKILL_DURATION = 10.0
SKILL_COOLDOWN = 18.0
BURST_DURATION = 10.0
BURST_COOLDOWN = 15.0
AUROUS_BLAZE_ICD = 2.0
A1_PYRO_PER_STACK = 2.0
A1_DURATION = 3.0
A1_MAX_STACKS = 10
A4_BASE_ATK = 10.0
A4_PER_STACK_ATK = 1.0
A4_DURATION = 15.0
C1_DURATION_EXTENSION = 4.0
C1_DEFEAT_ATK = 20.0
C1_DEFEAT_DURATION = 20.0
C2_PYRO_BONUS = 25.0
C2_DURATION = 6.0
C4_CD_REDUCTION = 1.2
C6_CHANCE = 0.5
C6_DAMAGE_RATIO = 0.6

# 按帧战斗（gcsim）：
# - 普攻五段（1/4 段两击）：放箭帧锁面板（并判定庭火焰硝），默认飞行 travel=10 帧后命中；
#   庭火焰硝期间普攻转为火元素（1U、标准 2.5 秒 / 3 击附着冷却），命中产 1 个火元素微粒（2 秒 / 120 帧间隔）。
# - 瞄准射击：hold=0 物理瞄准（15 帧放箭、26 帧），hold=1 满蓄力火箭（86 帧放箭、97 帧，1U 无附着冷却），
#   hold=2/3/4 额外产生 1/2/3 枚焰硝矢（103/121/139 帧放箭、114/132/150 帧，焰硝矢默认 kindling_travel=30 帧后命中，
#   1U、标准附着冷却；庭火焰硝期间按天赋描述无法产生焰硝矢）。
# - 元素战技：第 11 帧进 18 秒（1080 帧）冷却，庭火焰硝持续 600 + 11 = 611 帧，退场解除。
# - 元素爆发：第 0 帧锁面板与进 15 秒冷却，第 5 帧扣 60 能量，第 75 帧造成 2U 火伤（钝击、与琉金火光共用标准附着冷却）
#   并施加琉金火光（10 秒，一命 14 秒）及突破四（其余队友 15 秒攻击力加成）；
#   队友的普攻/重击/下落/战技/爆发命中每 2 秒触发 1 次琉金火光爆炸（触发帧锁面板、1 帧后命中，1U 钝击）；四命每次减战技冷却 72 帧。
# - 六命：庭火焰硝期间普攻施放时 50% 几率于第 0 帧锁面板并在首击放箭帧 + travel + 5 帧后命中额外炽焰箭（与普攻共用标准附着冷却，不产球）。
SKILL_START_FRAMES = 11
SKILL_ACTIVE_FRAMES = 600 + SKILL_START_FRAMES  # 611
PARTICLE_ICD_FRAMES = 120
PARTICLE_COUNT = 1
BURST_HITMARK = 75
AUROUS_BLAZE_HIT_DELAY = 1
C4_CD_REDUCTION_FRAMES = 72
C6_EXTRA_DELAY = 5
DEFAULT_TRAVEL = 10
DEFAULT_KINDLING_TRAVEL = 30
NORMAL_HITMARKS = {
    1: (15, 24),
    2: (17,),
    3: (25,),
    4: (11, 26),
    5: (17,),
}
AIMED_HITMARKS = (15, 86, 103, 121, 139)
AIMED_DURATIONS = (26, 97, 114, 132, 150)
NORMAL_PARAMS = frozenset(('travel',))
AIM_PARAMS = frozenset(('hold', 'travel', 'kindling_travel'))

MECHANISMS = (
    {'id': 'character:yoimiya.skill', 'name': SKILL_NAME, 'phase': 'action / before_hit / battle adapter',
     'condition': '施放元素战技进入庭火焰硝状态（持续 10 秒，按帧战斗 611 帧，退场解除）',
     'effect': '将宵宫普通攻击转为火元素炽焰箭并按战技倍率系数提高伤害（1U、标准附着冷却），'
               '期间普通攻击命中每 2 秒产 1 个火元素微粒，二段蓄力无法产生焰硝矢',
     'implementation': 'gi_simulator.skills.yoimiya.mechanics:before_hit'},
    {'id': 'character:yoimiya.aimed', 'name': f'烟火打扬·{KINDLING_ARROW_TERM}', 'phase': 'action / battle adapter',
     'condition': '重击瞄准射击（hold=0 物理瞄准；hold=1 满蓄力火箭；hold=2～4 附加 1～3 枚焰硝矢，庭火焰硝期间不产生焰硝矢）',
     'effect': '满蓄力火箭造成 1U 火元素重击伤害（无附着冷却）；焰硝矢各自造成 1U 火元素重击伤害（标准附着冷却）',
     'implementation': 'gi_simulator.skills.yoimiya.mechanics:build_effects'},
    {'id': 'character:yoimiya.burst', 'name': BURST_NAME, 'phase': 'action / after_hit / on_party_damage / battle adapter',
     'condition': '施放元素爆发命中敌人，为敌人附上琉金火光（持续 10 秒，一命 14 秒）',
     'effect': '第 0 帧锁面板、第 75 帧造成 2U 火元素范围爆发伤害（钝击，与琉金火光共用标准附着冷却）；'
               '除宵宫外队友的普通攻击、重击、下落攻击、元素战技或元素爆发命中受琉金火光影响的敌人时，'
               '每 2 秒引发一次 1U 火元素爆发爆炸伤害（触发帧锁面板、1 帧后命中、钝击）；击败敌人转移与倒下解除不模拟',
     'implementation': 'gi_simulator.skills.yoimiya.mechanics:on_party_damage'},
    {'id': 'character:yoimiya.a1', 'name': A1_NAME, 'phase': 'after_hit / buffs',
     'condition': '突破一，庭火焰硝持续期间宵宫在场上以普通攻击（含六命额外炽焰箭）命中敌人',
     'effect': '每层为宵宫提供 2% 火元素伤害加成，持续 3 秒，至多叠加 10 层（20%），再次命中刷新持续时间',
     'implementation': 'gi_simulator.skills.yoimiya.mechanics:after_hit'},
    {'id': 'character:yoimiya.a4', 'name': A4_NAME, 'phase': 'action / battle adapter',
     'condition': '突破四，施放琉金云间草（按帧战斗于第 75 帧生效）',
     'effect': '队伍中所有其他角色（不含宵宫自己）攻击力提高 10%，并根据当前袖火百景图层数每层额外提高 1%（至多 20%），持续 15 秒',
     'implementation': 'gi_simulator.skills.yoimiya.mechanics:a4_effects'},
    {'id': 'character:yoimiya.c1', 'name': C1_NAME, 'phase': 'after_hit',
     'condition': '一命，施放琉金云间草附上琉金火光',
     'effect': '琉金火光持续时间延长 4 秒（10 秒 → 14 秒）；单目标模型下敌人不会被击败，击败敌人提高攻击力 20% 效果不模拟',
     'implementation': 'gi_simulator.skills.yoimiya.mechanics:after_hit'},
    {'id': 'character:yoimiya.c2', 'name': C2_NAME, 'phase': 'after_hit',
     'condition': '二命，宵宫造成的火元素伤害暴击（前台与后台均可触发）',
     'effect': '宵宫获得 25% 火元素伤害加成，持续 6 秒',
     'implementation': 'gi_simulator.skills.yoimiya.mechanics:after_hit'},
    {'id': 'character:yoimiya.c4', 'name': C4_NAME, 'phase': 'on_party_damage / battle adapter',
     'condition': '四命，宵宫自己的琉金火光引发爆炸',
     'effect': '焰硝庭火舞冷却时间减少 1.2 秒（72 帧）',
     'implementation': 'gi_simulator.skills.yoimiya.mechanics:on_party_damage'},
    {'id': 'character:yoimiya.c6', 'name': C6_NAME, 'phase': 'action / battle adapter',
     'condition': '六命，庭火焰硝持续期间宵宫主动进行普通攻击（按帧战斗 50% 几率，显式接口由 YoimiyaInputs.c6_extra_arrow 确认）',
     'effect': '额外发射一枚炽焰箭，造成原本普通攻击（含庭火焰硝倍率，一段/四段计两击之和）60% 的火元素普通攻击伤害'
               '（第 0 帧锁面板、首击放箭帧 + travel + 5 帧命中，与普攻共用标准附着冷却，不产球，可叠袖火百景图与触发二命）',
     'implementation': 'gi_simulator.skills.yoimiya.mechanics:build_effects'},
    {'id': 'character:yoimiya.expire', 'name': '宵宫状态到期', 'phase': 'expiry',
     'condition': '庭火焰硝、袖火百景图、琉金火光或琉金火光爆炸间隔到期',
     'effect': '清除或复位对应状态',
     'implementation': 'gi_simulator.skills.yoimiya.mechanics:expire'},
    {'id': 'character:yoimiya.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或普攻/战技受队伍天赋加成',
     'effect': '战技在 3 命提升三级；爆发在 5 命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.yoimiya.definition:talent_level'},
)

"""薇斯纳：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import VESNA

CHARACTER_ID = VESNA.character_id
ENERGY_MAX = 60

# 灵剑的星扩散版本（*_swirl）在命中时按辉映·星扩散替换，damage_type 为 None 并标记 reaction_damage。
DEFINITION = CharacterDefinition.for_character(VESNA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),  # ×2
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_6': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
    'windborne_1': DamageComponent('combat2', 'param2', 'anemo', 'attack', 'skill'),
    'windborne_2': DamageComponent('combat2', 'param3', 'anemo', 'attack', 'skill'),
    'blade_2': DamageComponent('combat2', 'param4', 'anemo', 'attack', 'skill'),
    'blade_2_swirl': DamageComponent('combat2', 'param5', 'anemo', 'attack', None),
    'blade_3': DamageComponent('combat2', 'param6', 'anemo', 'attack', 'skill'),
    'blade_3_swirl': DamageComponent('combat2', 'param7', 'anemo', 'attack', None),
    'blade_3_final': DamageComponent('combat2', 'param8', 'anemo', 'attack', 'skill'),
    'blade_3_final_swirl': DamageComponent('combat2', 'param9', 'anemo', 'attack', None),
    'pinion': DamageComponent('combat2', 'param10', 'anemo', 'attack', 'skill'),
    'burst_blade': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
    'burst_blade_swirl': DamageComponent('combat3', 'param2', 'anemo', 'attack', None),
    'transpose': DamageComponent(None, None, 'anemo', 'attack', 'skill', fixed_multiplier=150, name='翔风剑·变移'),
    'transpose_blade': DamageComponent(None, None, 'anemo', 'attack', 'skill', fixed_multiplier=200, name='翔风剑·变移·灵剑'),
    'transpose_blade_swirl': DamageComponent(None, None, 'anemo', 'attack', None, fixed_multiplier=200,
                                             name='翔风剑·变移·灵剑星扩散'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'mode_duration': ('combat2', 'param12'),
    'skill_cooldown': ('combat2', 'param14'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '操典·制胜有道'
BURST_NAME = '致礼·献予女皇陛下'
A1_NAME = '仪典·春之行列'
A4_NAME = '理典·冬之凯风'
STELLAR_PASSIVE_NAME = '星耀祝礼·散华序饰'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME, 'passive2': A4_NAME,
                'passive3': STELLAR_PASSIVE_NAME}
CONSTELLATION_NAMES = {'c1': '送冬的华宴', 'c2': '迎春的轮舞', 'c4': '先代的荣膺', 'c6': '不移的赤忱'}
MODE_NAME = '巡风列装'
ESSENCE_NAME = '剑气'
WINDBORNE_NAME = '翔风剑'
DISCIPLINE_NAME = '整肃'
TERMS = {MODE_NAME: ('talents', 'combat2'), ESSENCE_NAME: ('talents', 'combat2'), WINDBORNE_NAME: ('talents', 'combat2'),
         '风翎': ('talents', 'combat2'), DISCIPLINE_NAME: ('talents', 'passive1')}

# 描述中的数值；业务代码只引用这些名称。
MODE_DURATION = 15
SKILL_COOLDOWN = 18
SKILL_ESSENCE = 2
BURST_ESSENCE = 1
MAX_LEVEL = 3
MAX_LEVEL_CASTS = 3
C1_MAX_LEVEL_CASTS = 4
BLADE_3_HITS = 4
A1_MAX_STACKS = 6
A1_DURATION = 20
A1_BLADE_PER_STACK = 10
A4_ATTACK_PER_MEMBER = 6
A4_MASTERY_PER_MEMBER = 25
C1_STELLAR_BONUS = 20
C2_ATTACK = 40
C4_MULTIPLIER = 3
C6_WINDOW = 5
C6_ELEVATION = 20

# 本地数据与 gcsim 均未给出，按资料站（GameWith、Prydwen）取值；查不到的使用默认值：
MAX_ESSENCE = 3               # 剑气至多 3 层（GameWith）
PINIONS_PER_ESSENCE = 6       # 六次风翎恢复一层剑气（Prydwen）
WINDBORNE_COST = 1            # 每次翔风剑消耗一层剑气（资料站一致）
# 每段攻击唤出的风翎数：普攻三段、六段、重击与下落为 2，其余为 1（Prydwen）。
PINIONS = {'normal_attack_1': 1, 'normal_attack_2': 1, 'normal_attack_3': 2, 'normal_attack_4': 1, 'normal_attack_5': 1,
           'normal_attack_6': 2, 'charged_attack': 2, 'plunge_collision': 0, 'low_plunge': 2, 'high_plunge': 2}
PINION_DELAY_FRAMES = 10      # 未查到，使用默认值：风翎在该段攻击的最后命中后 10 帧命中
# 产球（ellen.wiki）：战技、风翎、各阶翔风剑与灵剑、元素爆发、六命变移每次命中产 1 个风元素微粒，共用 2.5 秒冷却。
# 辉映·星扩散下灵剑转为星扩散伤害时是否仍产球未查到，按仍产球处理。
PARTICLES = 1
PARTICLE_GATE_FRAMES = 150
PARTICLE_KEYS = frozenset({'skill', 'pinion', 'windborne_1', 'windborne_2', 'blade_2', 'blade_3', 'blade_3_final',
                           'burst_blade', 'transpose', 'transpose_blade', 'blade_2_swirl', 'blade_3_swirl',
                           'blade_3_final_swirl', 'burst_blade_swirl', 'transpose_blade_swirl'})


MECHANISMS = (
    {'id': 'character:vesna.stellar_enable', 'name': '星耀祝礼·散华序饰', 'phase': 'reaction_capabilities / prepare_reaction_damage',
     'condition': '薇斯纳在队伍中', 'effect': '冰扩散转为星扩散；按薇斯纳攻击力提升星扩散基础伤害，至多 14%；只进入辉映·星扩散',
     'implementation': 'gi_simulator.skills.vesna.mechanics:prepare_reaction_damage'},
    {'id': 'character:vesna.mode', 'name': '巡风列装', 'phase': 'action',
     'condition': '不处于巡风列装时施放元素战技', 'effect': '风元素伤害，进入十五秒巡风列装并获得两层剑气；清除整肃',
     'implementation': 'gi_simulator.skills.vesna.mechanics:enter_mode'},
    {'id': 'character:vesna.pinion', 'name': '风翎', 'phase': 'action',
     'condition': '巡风列装中普攻、重击、下落攻击', 'effect': '攻击转为风元素；唤出风翎造成风元素伤害并恢复剑气（六次一层，至多三层）',
     'implementation': 'gi_simulator.skills.vesna.mechanics:build_effects'},
    {'id': 'character:vesna.windborne', 'name': '翔风剑', 'phase': 'action',
     'condition': '巡风列装中再次施放元素战技且有剑气', 'effect': '消耗一层剑气；境界逐次提升至三阶，二、三阶唤出灵剑；三阶施放三次（一命四次）后退出',
     'implementation': 'gi_simulator.skills.vesna.mechanics:cast_windborne'},
    {'id': 'character:vesna.burst', 'name': '致礼·献予女皇陛下', 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '灵剑造成风元素伤害并获得一层剑气（突破一另获得一层整肃）',
     'implementation': 'gi_simulator.skills.vesna.mechanics:build_effects'},
    {'id': 'character:vesna.blade_swirl', 'name': '灵剑星扩散', 'phase': 'before_hit',
     'condition': '薇斯纳处于辉映·星扩散时灵剑命中', 'effect': '改为星扩散反应伤害',
     'implementation': 'gi_simulator.skills.vesna.mechanics:apply_hit_modifiers'},
    {'id': 'character:vesna.a1', 'name': '仪典·春之行列', 'phase': 'action / before_hit',
     'condition': '突破一，施放翔风剑或元素爆发', 'effect': '获得一层二十秒整肃（各自计时，至多六层）；灵剑伤害每层 +10%；施放战技或退场时清除',
     'implementation': 'gi_simulator.skills.vesna.mechanics:apply_hit_modifiers'},
    {'id': 'character:vesna.a4', 'name': '理典·冬之凯风', 'phase': 'buffs',
     'condition': '突破四，处于辉映·星扩散', 'effect': '每名冰或风元素队员攻击力 +6%，其他队员元素精通 +25；四命三倍',
     'implementation': 'gi_simulator.skills.vesna.mechanics:collect_buffs'},
    {'id': 'character:vesna.c1', 'name': '送冬的华宴', 'phase': 'action / prepare_reaction_damage',
     'condition': '一命', 'effect': '三阶翔风剑可施放四次，首次不消耗剑气；巡风列装中星扩散伤害 +20%',
     'implementation': 'gi_simulator.skills.vesna.mechanics:cast_windborne'},
    {'id': 'character:vesna.c2', 'name': '迎春的轮舞', 'phase': 'action / buffs',
     'condition': '二命且解锁突破一', 'effect': '进入巡风列装时获得最大层数整肃；整肃满层时攻击力 +40%',
     'implementation': 'gi_simulator.skills.vesna.mechanics:collect_buffs'},
    {'id': 'character:vesna.c6', 'name': '不移的赤忱', 'phase': 'action / prepare_reaction_damage',
     'condition': '六命，施放三阶翔风剑后五秒内点按普攻或战技', 'effect': '翔风剑·变移：攻击力 150% 风伤与 200% 灵剑（巡风列装中追加风翎）；星扩散擢升 20%',
     'implementation': 'gi_simulator.skills.vesna.mechanics:build_effects'},
    {'id': 'character:vesna.particles', 'name': '操典·制胜有道产球', 'phase': 'battle',
     'condition': '战技、风翎、翔风剑、灵剑、元素爆发或翔风剑·变移命中，且产球冷却已结束',
     'effect': '产生 1 个风元素微粒，进入 2.5 秒共用冷却',
     'implementation': 'gi_simulator.skills.vesna.battle:resolved'},
    {'id': 'character:vesna.expire', 'name': '薇斯纳状态到期', 'phase': 'expiry',
     'condition': '巡风列装、整肃层、六命窗口结束或退场', 'effect': '清除对应状态；退出巡风列装时清除剑气',
     'implementation': 'gi_simulator.skills.vesna.mechanics:expire_vesna'},
    {'id': 'character:vesna.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.vesna.definition:talent_level'},
)

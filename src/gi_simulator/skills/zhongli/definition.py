"""钟离：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import ZHONGLI

CHARACTER_ID = ZHONGLI.character_id
ENERGY_MAX = 40

DEFINITION = CharacterDefinition.for_character(ZHONGLI, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    # 五段为四次相同倍率的伤害（描述 {param5}*4）。
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_6': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'stele': DamageComponent('combat2', 'param1', 'geo', 'attack', 'skill'),
    'resonance': DamageComponent('combat2', 'param2', 'geo', 'attack', 'skill'),
    'hold': DamageComponent('combat2', 'param4', 'geo', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'geo', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'press_cooldown': ('combat2', 'param3'),
    'shield_flat': ('combat2', 'param5'),
    'shield_hp': ('combat2', 'param6'),
    'shield_duration': ('combat2', 'param7'),
    'hold_cooldown': ('combat2', 'param8'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '地心'
BURST_NAME = '天星'
A1_NAME = '悬岩宸断'
A4_NAME = '炊金馔玉'
TALENT_NAMES = {'combat1': '岩雨', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME, 'passive2': A4_NAME}
C1_NAME = '岩者，六合引之为骨'
C2_NAME = '石者，八荒韫玉而明'
C6_NAME = '金玉，礼予天地四方'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c6': C6_NAME}
SHIELD_NAME = '玉璋护盾'
STELE_NAME = '岩脊'
TERMS = {SHIELD_NAME: ('talents', 'combat2'), STELE_NAME: ('talents', 'combat2'), '原岩共鸣': ('talents', 'combat2')}

SHIELD_SHRED = 20
A4_ATTACKS = 1.39
A4_SKILL = 1.9
A4_BURST = 33
C1_STELES = 2
A1_FORTIFY = 5  # 坚璧：每层护盾强效 +5%
A1_MAX_STACKS = 5
C6_HEAL_RATIO = 40  # 六命：护盾受到伤害的 40% 转为治疗
C6_HEAL_CAP = 8  # 单次至多当前角色生命值上限的 8%
FORTIFY_NAME = '坚璧'

# 按帧战斗（gcsim）：点按第 24 帧、长按第 48 帧创造岩脊（造成 2U 岩伤并锁定共鸣面板），之后每 120 帧共鸣一次，
# 岩脊存在 1860 帧（15 次共鸣）；岩脊命中产球：1.5 秒内一次，50% 概率 1 个岩元素微粒。玉璋护盾存在期间
# 每 18 帧给附近敌人施加 60 帧的全抗 -20%，护盾 20 秒后最后一次减抗再保留到第 1248 帧；护盾被击破时，
# 最后一次施加的减抗保留 60 帧后结束。
PRESS_STELE_FRAME = 24
HOLD_FRAME = 48
# gcsim ``skill[hold_nostele=1]``：长按但不创造新岩脊（只有长按伤害与玉璋护盾），写作 ``skill_hold[nostele=1]``。
HOLD_PARAMS = frozenset({'nostele'})
RESONANCE_INTERVAL = 120
RESONANCE_TICKS = 15
SHRED_FRAMES = 1248
SHRED_TICK_FRAMES = 18
SHRED_HOLD_FRAMES = 60
PARTICLE_GATE_FRAMES = 90
PARTICLE_CHANCE = .5


MECHANISMS = (
    {'id': 'character:zhongli.stele', 'name': STELE_NAME, 'phase': 'action / periodic',
     'condition': '点按或长按地心（长按在岩脊未达上限时）', 'effect': '造成岩元素伤害并创造岩脊，岩脊间歇进行原岩共鸣（锁面板）；场上每个其他岩元素创造物各再造成一次共鸣伤害'
                '（钟离的岩脊之间不共鸣，gcsim；不模拟站位，视为都在范围内）',
     'implementation': 'gi_simulator.skills.zhongli.mechanics:build_effects'},
    {'id': 'character:zhongli.shield', 'name': SHIELD_NAME, 'phase': 'action',
     'condition': '长按地心（二命：天星）', 'effect': '岩元素护盾（按帧战斗中受击时吸收伤害）；附近敌人全元素与物理抗性降低 20%，'
                  '护盾被击破后最后一次减抗保留 60 帧',
     'implementation': 'gi_simulator.skills.zhongli.mechanics:jade_shield'},
    {'id': 'character:zhongli.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '造成 4U 岩元素伤害（石化不模拟）',
     'implementation': 'gi_simulator.skills.zhongli.mechanics:build_effects'},
    {'id': 'character:zhongli.a1', 'name': A1_NAME, 'phase': 'battle',
     'condition': '突破一，按帧战斗中玉璋护盾受到伤害', 'effect': '获得一层坚璧（至多五层）：受护盾庇护的角色护盾强效每层提升 5%，'
     '持续到玉璋护盾消失（被新的玉璋护盾覆盖时保留，gcsim）',
     'implementation': 'gi_simulator.skills.zhongli.battle:shield_damaged'},
    {'id': 'character:zhongli.a4', 'name': A4_NAME, 'phase': 'before_hit',
     'condition': '突破四', 'effect': '普攻、重击、下落 +1.39%、地心 +1.9%、天星 +33% 生命值上限的伤害',
     'implementation': 'gi_simulator.skills.zhongli.mechanics:apply_hit_modifiers'},
    {'id': 'character:zhongli.c1', 'name': C1_NAME, 'phase': 'action',
     'condition': '一命', 'effect': '岩脊至多同时存在 2 个（两块岩脊之间不共鸣，gcsim）',
     'implementation': 'gi_simulator.skills.zhongli.mechanics:build_effects'},
    {'id': 'character:zhongli.c2', 'name': C2_NAME, 'phase': 'action',
     'condition': '二命，施放天星', 'effect': '为当前场上角色赋予玉璋护盾',
     'implementation': 'gi_simulator.skills.zhongli.mechanics:jade_shield'},
    {'id': 'character:zhongli.c6', 'name': C6_NAME, 'phase': 'battle',
     'condition': '六命，按帧战斗中玉璋护盾受到伤害', 'effect': '为当前场上角色恢复伤害 40% 的生命值，单次至多其生命值上限的 8%',
     'implementation': 'gi_simulator.skills.zhongli.battle:shield_damaged'},
    {'id': 'character:zhongli.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.zhongli.definition:talent_level'},
)

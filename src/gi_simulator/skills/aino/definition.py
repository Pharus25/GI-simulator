"""爱诺：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import AINO

CHARACTER_ID = AINO.character_id
ENERGY_MAX = 50

# 重击：动作 charged_attack 只结算终结挥砍；旋转循环伤害 charged_spin 只提供单段计算（不模拟体力与旋转次数）。
DEFINITION = CharacterDefinition.for_character(AINO, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'charged_spin': DamageComponent('combat1', 'param4', 'none', 'attack', 'charged'),
    'charged_attack': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'skill_throw': DamageComponent('combat2', 'param1', 'hydro', 'attack', 'skill'),
    'skill_slam': DamageComponent('combat2', 'param2', 'hydro', 'attack', 'skill'),
    'water_bullet': DamageComponent('combat3', 'param1', 'hydro', 'attack', 'burst'),
    # 二命额外水弹：攻击力 25% + 元素精通 100%（精通部分在命中阶段追加），视为元素爆发伤害。
    'c2_bullet': DamageComponent(None, None, 'hydro', 'attack', 'burst', fixed_multiplier=25, name='冷静一下鸭·额外水弹'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'skill_cooldown': ('combat2', 'param3'),
    'burst_duration': ('combat3', 'param2'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '妙思捕手'
BURST_NAME = '精密水冷仪'
A1_NAME = '模块式高效运作'
A4_NAME = '结构化功率提升'
LUNAR_PASSIVE_NAME = '月兆祝赐·力极演算'
TALENT_NAMES = {'combat1': '敲打修理法', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME, 'passive3': LUNAR_PASSIVE_NAME}
C1_NAME = '灰与力场的平衡理论'
C2_NAME = '齿轮差分的进位原理'
C4_NAME = '黄油与猫与供能法则'
C6_NAME = '天才之为构造之责任'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
DUCK_NAME = '冷静一下鸭'
TERMS = {DUCK_NAME: ('talents', 'combat3')}

# 天赋与命座描述中的数值（百分点、点数或秒）；validation.py 核对描述。
A4_MASTERY_RATIO = 50
C1_MASTERY = 80
C1_DURATION = 15
C2_MASTERY_RATIO = 100
C2_INTERVAL = 5
C4_ENERGY = 10
C4_INTERVAL = 10
C6_DURATION = 15
C6_BONUS = 15
C6_GLEAM_BONUS = 20
C6_REACTIONS = ('electro_charged', 'bloom', 'lunar_charged', 'lunar_bloom', 'lunar_crystallize')

# 按帧战斗（gcsim）：战技两段在第 15 / 33 帧命中，第一次命中产生 3 个水元素微粒；爆发第 123 帧起每 1.5 秒
# （满辉 0.7 秒）发射一次水弹，飞行 10 帧，至 14.2 秒止（普通 10 发、满辉 21 发）；二命额外水弹飞行 10 帧。
BURST_START_FRAME = 123
BULLET_TRAVEL_FRAMES = 10
BURST_WINDOW_FRAMES = 852
BULLET_INTERVAL = 90
GLEAM_BULLET_INTERVAL = 42
C2_DELAY_FRAMES = 10


def bullet_count(interval):
    return -(-BURST_WINDOW_FRAMES // interval)


MECHANISMS = (
    {'id': 'character:aino.moonsign', 'name': LUNAR_PASSIVE_NAME, 'phase': 'reaction_capabilities',
     'condition': '爱诺在队伍中', 'effect': '爱诺计为月兆角色，队伍月兆提升一级（不开启月反应）',
     'implementation': 'gi_simulator.skills.aino.mechanics:reaction_capabilities'},
    {'id': 'character:aino.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '施放元素战技', 'effect': '两段水元素战技伤害',
     'implementation': 'gi_simulator.skills.aino.mechanics:build_effects'},
    {'id': 'character:aino.burst', 'name': DUCK_NAME, 'phase': 'action / periodic',
     'condition': '施放元素爆发', 'effect': '冷静一下鸭间歇发射水弹，造成水元素爆发伤害',
     'implementation': 'gi_simulator.skills.aino.mechanics:open_duck'},
    {'id': 'character:aino.a1', 'name': A1_NAME, 'phase': 'action',
     'condition': '突破一，队伍月兆为满辉', 'effect': '冷静一下鸭以 0.7 秒间隔发射水弹（附着按独立的 1.8 秒计时）',
     'implementation': 'gi_simulator.skills.aino.mechanics:open_duck'},
    {'id': 'character:aino.a4', 'name': A4_NAME, 'phase': 'before_hit',
     'condition': '突破四，爱诺造成元素爆发伤害', 'effect': '追加元素精通 50% 的基础伤害',
     'implementation': 'gi_simulator.skills.aino.mechanics:apply_hit_modifiers'},
    {'id': 'character:aino.c1', 'name': C1_NAME, 'phase': 'action / buffs',
     'condition': '一命，施放元素战技或元素爆发后 15 秒内',
     'effect': '爱诺与当前场上的其他角色元素精通提升 80 点（不叠加）',
     'implementation': 'gi_simulator.skills.aino.mechanics:collect_buffs'},
    {'id': 'character:aino.c2', 'name': C2_NAME, 'phase': 'after_hit',
     'condition': '二命，水冷域持续期间爱诺在后台，当前场上角色的攻击命中，5 秒一次',
     'effect': '额外一枚水弹：攻击力 25% + 元素精通 100%，视为元素爆发伤害',
     'implementation': 'gi_simulator.skills.aino.mechanics:after_hit'},
    {'id': 'character:aino.c4', 'name': C4_NAME, 'phase': 'after_hit',
     'condition': '四命，元素战技命中，10 秒一次', 'effect': '爱诺恢复 10 点元素能量',
     'implementation': 'gi_simulator.skills.aino.mechanics:after_hit'},
    {'id': 'character:aino.c6', 'name': C6_NAME, 'phase': 'prepare_reaction_damage',
     'condition': '六命，施放元素爆发后 15 秒内，当前场上角色触发感电、绽放或月反应',
     'effect': '对应反应伤害提升 15%；满辉时额外提升 20%',
     'implementation': 'gi_simulator.skills.aino.mechanics:prepare_reaction_damage'},
    {'id': 'character:aino.expire', 'name': '爱诺状态到期', 'phase': 'expiry',
     'condition': '水冷域、一命或六命窗口、二命或四命限频结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.aino.mechanics:expire_aino'},
    {'id': 'character:aino.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.aino.definition:talent_level'},
)

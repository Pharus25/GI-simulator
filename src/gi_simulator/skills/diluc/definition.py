"""迪卢克：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import DILUC

CHARACTER_ID = DILUC.character_id
ENERGY_MAX = 40
CONSTELLATION_ID = 1601

DEFINITION = CharacterDefinition.for_character(DILUC, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    # 重击：charged_attack 只结算终结挥砍，旋转循环 charged_spin 只提供单段计算（不模拟体力与旋转次数）。gcsim 未实现
    # 迪卢克的重击，未查到帧数据：按帧战斗使用暂定默认值（第 40 帧命中、60 帧，同爱诺）。突破一（体力）因此不模拟。
    'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_spin': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'skill_1': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill'),
    'skill_2': DamageComponent('combat2', 'param2', 'pyro', 'attack', 'skill'),
    'skill_3': DamageComponent('combat2', 'param3', 'pyro', 'attack', 'skill'),
    'burst_slash': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
    'burst_dot': DamageComponent('combat3', 'param2', 'pyro', 'attack', 'burst'),
    'burst_explosion': DamageComponent('combat3', 'param3', 'pyro', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param7'),
    'charged_max_duration': ('combat1', 'param8'),
    'skill_cooldown': ('combat2', 'param4'),
    'burst_cooldown': ('combat3', 'param4'),
    'infusion_duration': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '逆焰之刃'
BURST_NAME = '黎明'
A1_NAME = '永不休止'
A4_NAME = '熔毁之翼'
C1_NAME = '罪罚裁断'
C2_NAME = '炙热余烬'
C4_NAME = '流火焦灼'
C6_NAME = '清算黑暗的炎之剑'
INFUSION_NAME = '火元素附魔'
TALENT_NAMES = {'combat1': '淬炼之剑', 'combat2': SKILL_NAME, 'combat3': BURST_NAME,
                'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
TERMS = {INFUSION_NAME: ('talents', 'combat3')}

# 描述中的数值；业务代码只引用这些名称。
SKILL_CASTS = 3
SKILL_COOLDOWN = 10
BURST_COOLDOWN = 12
INFUSION_SECONDS = 8
A4_EXTRA_SECONDS = 4
A4_PYRO_BONUS = 20
C1_HP_THRESHOLD = 50
C1_DAMAGE_BONUS = 15
C2_ATTACK = 10
C2_ATTACK_SPEED = 5
C2_DURATION = 10
C2_MAX_STACKS = 3
C2_INTERVAL = 1.5
C4_DELAY = 2
C4_DAMAGE_BONUS = 40
C4_DURATION = 2
C6_DURATION = 6
C6_HITS = 2
C6_ATTACK_SPEED = 30
C6_DAMAGE_BONUS = 30

# 按帧战斗（gcsim）：逆焰之刃三段分别在第 24 / 28 / 46 帧命中（每段 1U 火，钝击，无附着冷却）；首段施放时进入
# 10 秒冷却，每次施放后 4 秒内可施放下一段（``skill`` 自动按段数解析为 skill_2 / skill_3，后两段不受冷却限制），
# 第三段后或超时回到第一段。每段命中产 1 个火元素微粒，33% 几率 2 个（0.3 秒一次）。
SKILL_WINDOW_SECONDS = 4
SKILL_STAGE_KEYS = ('skill', 'skill_2', 'skill_3')
SKILL_PARTICLE_GATE_FRAMES = 18
SKILL_DOUBLE_PARTICLE_CHANCE = .33
# 黎明（gcsim）：施放时获得火元素附魔（8 秒，突破四 12 秒）；第 100 帧锁定面板，第 101 帧斩击，之后每 12 帧
# 一次持续伤害（火之鸟飞行中至多 8 次），第 202 帧火之鸟在终点爆裂。全部 2U 火，共用附着冷却（每 5 次命中附着
# 一次，5 秒重置）。火之鸟向前飞行，命中次数取决于敌人位置：gcsim 默认敌人与角色重合，持续伤害命中前 4 次、
# 爆裂不命中，这里同样作为默认值；``burst[dot=N,explosion=0|1]`` 指定持续伤害次数（0～8）与爆裂是否命中。
BURST_SNAPSHOT_FRAME = 100
BURST_SLASH_FRAME = 101
BURST_DOT_INTERVAL = 12
BURST_EXPLOSION_FRAME = 202
BURST_DOT_HITS = 8
BURST_DEFAULT_DOT_HITS = 4
BURST_DEFAULT_EXPLOSION = 0
BURST_PARAMS = frozenset({'dot', 'explosion'})
C4_DELAY_FRAMES = C4_DELAY * 60


MECHANISMS = (
    {'id': 'character:diluc.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '施放元素战技（4 秒内可连续施放 3 段）', 'effect': '按当前段数造成一次火元素伤害；首段施放进入冷却',
     'implementation': 'gi_simulator.skills.diluc.mechanics:build_effects'},
    {'id': 'character:diluc.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发（按帧战斗用 burst[dot=N,explosion=0|1] 指定火之鸟的命中）',
     'effect': '斩击、持续伤害（默认 4 次）与爆裂伤害（默认不命中，同 gcsim 的敌人位置）；获得火元素附魔（第 100 帧锁定面板）',
     'implementation': 'gi_simulator.skills.diluc.mechanics:build_effects'},
    {'id': 'character:diluc.infusion', 'name': INFUSION_NAME, 'phase': 'before_hit',
     'condition': '黎明的火元素附魔持续期间（按命中时判断）',
     'effect': '迪卢克的普通攻击、重击与下落攻击转为火元素伤害（不能被其他附魔覆盖）',
     'implementation': 'gi_simulator.skills.diluc.mechanics:before_own_hit'},
    {'id': 'character:diluc.a4', 'name': A4_NAME, 'phase': 'buffs',
     'condition': '突破四，黎明的火元素附魔持续期间', 'effect': '附魔持续时间延长 4 秒；火元素伤害加成 +20%',
     'implementation': 'gi_simulator.skills.diluc.mechanics:collect_buffs'},
    {'id': 'character:diluc.c1', 'name': C1_NAME, 'phase': 'before_hit',
     'condition': '一命，敌人生命值高于 50%（无敌人生命值模型，由 DilucState.c1_enemy_above_half 显式开启）',
     'effect': '迪卢克造成的伤害 +15%', 'implementation': 'gi_simulator.skills.diluc.mechanics:before_own_hit'},
    {'id': 'character:diluc.c2', 'name': C2_NAME, 'phase': 'finalize_action',
     'condition': '二命，迪卢克在场上受到伤害（动作带 incoming_damage；每 1.5 秒至多一次）',
     'effect': '每层攻击力 +10%、攻击速度 +5%，10 秒，至多 3 层',
     'implementation': 'gi_simulator.skills.diluc.mechanics:on_incoming_damage'},
    {'id': 'character:diluc.c4', 'name': C4_NAME, 'phase': 'before_hit',
     'condition': '四命，逆焰之刃命中 2 秒后起 2 秒内（按帧战斗自动开启；显式接口由 activate_c4 确认）',
     'effect': '逆焰之刃伤害 +40%', 'implementation': 'gi_simulator.skills.diluc.mechanics:before_own_hit'},
    {'id': 'character:diluc.c6', 'name': C6_NAME, 'phase': 'before_hit',
     'condition': '六命，施放逆焰之刃后 6 秒内的 2 次普通攻击',
     'effect': '伤害 +30%，攻击速度 +30%（按帧战斗同 gcsim：只在上一动作也是普通攻击时生效）；逆焰之刃不重置普攻段数',
     'implementation': 'gi_simulator.skills.diluc.mechanics:before_own_hit'},
    {'id': 'character:diluc.expire', 'name': '迪卢克状态到期', 'phase': 'expiry',
     'condition': '逆焰之刃连续施放窗口、火元素附魔、二命、二命间隔、四命或六命到期',
     'effect': '清除对应状态', 'implementation': 'gi_simulator.skills.diluc.mechanics:expire_diluc'},
    {'id': 'character:diluc.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.diluc.definition:talent_level'},
)

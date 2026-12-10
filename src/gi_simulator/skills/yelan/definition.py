"""夜兰：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import YELAN

CHARACTER_ID = YELAN.character_id
ENERGY_MAX = 70

DEFINITION = CharacterDefinition.for_character(YELAN, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    # 四段为两支相同倍率的箭矢（描述 {param4}+{param4}）。
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'aimed_shot': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
    'charged_attack': DamageComponent('combat1', 'param6', 'hydro', 'attack', 'charged'),
    'breakthrough_barb': DamageComponent('combat1', 'param7', 'hydro', 'hp', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'hydro', 'hp', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'hydro', 'hp', 'burst'),
    'exquisite_throw': DamageComponent('combat3', 'param2', 'hydro', 'hp', 'burst'),
    # 二命额外水箭：生命值上限的 14%，随玄掷玲珑协同攻击发射，按元素爆发伤害处理（gcsim 同）。
    'c2_arrow': DamageComponent(None, None, 'hydro', 'hp', 'burst', fixed_multiplier=14,
                                name='玄掷玲珑·额外水箭'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'breakthrough_chance': ('combat2', 'param2'),
    'skill_hold_duration': ('combat2', 'param3'),
    'skill_cooldown': ('combat2', 'param4'),
    'burst_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

# 日志与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '萦络纵命索'
BURST_NAME = '渊图玲珑骰'
A1_NAME = '猜先有方'
A4_NAME = '妙转随心'
C1_NAME = '与谋者，以局入局'
C2_NAME = '入彀者，多多益善'
C4_NAME = '诓惑者，接树移花'
C6_NAME = '取胜者，大小通吃'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
BREAKTHROUGH_NAME = '破局'
THROW_NAME = '玄掷玲珑'
MASTERMIND_NAME = '运筹帷幄'
TERMS = {BREAKTHROUGH_NAME: ('talents', 'combat1'), THROW_NAME: ('talents', 'combat3'),
         MASTERMIND_NAME: ('constellations', 'c6')}

# 天赋与命座描述中的数值（百分点、次数或秒）；业务代码只引用这些名称。
A1_HP_BONUS = (6, 12, 18, 30)  # 队伍 1/2/3/4 种元素
A4_INITIAL = 1
A4_PER_SECOND = 3.5
A4_MAX = 50
C1_SKILL_CHARGES = 2
C2_INTERVAL = 1.8
C4_HP_PER_MARK = 10
C4_MAX_MARKS = 4
C4_DURATION = 25
C6_MULTIPLIER = 1.56
C6_ARROWS = 5
C6_DURATION = 20
THROW_HITS = 3
# 单目标：络命丝只标记一个敌人。
MARKED_ENEMIES = 1

# 按帧战斗（gcsim）：协同攻击由当前场上角色开始普通攻击触发，每 60 帧至多一次；持续普攻期间每 60 帧再触发；
# 三支水箭在触发后 20/26/32 帧命中，二命水箭 17 帧。
THROW_GATE_FRAMES = 60


MECHANISMS = (
    {
        'id': 'character:yelan.a1_hp',
        'name': '猜先有方',
        'phase': 'buffs',
        'condition': '突破一，按队伍元素类型数量',
        'effect': '夜兰生命值上限提高百分之六、十二、十八或三十',
        'implementation': 'gi_simulator.skills.yelan.mechanics:collect_buffs',
    },
    {
        'id': 'character:yelan.breakthrough',
        'name': '破局',
        'phase': 'action',
        'condition': '拥有破局状态时进行满蓄力瞄准射击',
        'effect': '改为发射破局矢，基于生命值上限造成水元素伤害并消耗破局；按帧战斗中战技命中时按概率重新获得',
        'implementation': 'gi_simulator.skills.yelan.mechanics:build_effects',
    },
    {
        'id': 'character:yelan.burst_start',
        'name': '玄掷玲珑',
        'phase': 'action',
        'condition': '施放元素爆发',
        'effect': '初始伤害后十五秒内，当前场上角色普通攻击（每秒一次）与夜兰战技命中时进行三次协同攻击',
        'implementation': 'gi_simulator.skills.yelan.mechanics:start_burst',
    },
    {
        'id': 'character:yelan.burst_expire',
        'name': '玄掷玲珑退场',
        'phase': 'expiry',
        'condition': '持续时间结束或重新施放元素爆发',
        'effect': '结束协同攻击与突破四增伤',
        'implementation': 'gi_simulator.skills.yelan.mechanics:expire_yelan',
    },
    {
        'id': 'character:yelan.a4_bonus',
        # gcsim 在伤害时结算（攻击修正，只对当时的场上角色），锁面板不冻结。
        'snapshot': 'live',
        'name': '妙转随心',
        'phase': 'buffs',
        'condition': '突破四，玄掷玲珑存在，角色为当前场上角色',
        'effect': '伤害提高百分之一，之后每秒再提高百分之三点五，至多百分之五十',
        'implementation': 'gi_simulator.skills.yelan.mechanics:collect_buffs',
    },
    {
        'id': 'character:yelan.c2_arrow',
        'name': '入彀者，多多益善',
        'phase': 'action',
        'condition': '二命，协同攻击且一点八秒内未发射',
        'effect': '额外发射一枚生命值上限百分之十四的水箭',
        'implementation': 'gi_simulator.skills.yelan.mechanics:build_effects',
    },
    {
        'id': 'character:yelan.c1_charges',
        'name': '与谋者，以局入局',
        'phase': 'battle',
        'condition': '一命，按帧战斗中施放元素战技',
        'effect': '元素战技拥有两次可使用次数，冷却依次恢复',
        'implementation': 'gi_simulator.skills.yelan.battle:charges',
    },
    {
        'id': 'character:yelan.c4_hp',
        'name': '诓惑者，接树移花',
        'phase': 'action / buffs',
        'condition': '四命，络命丝爆发命中（单目标标记一名敌人）',
        'effect': '全队生命值上限每次标记提高百分之十，持续二十五秒，至多百分之四十',
        'implementation': 'gi_simulator.skills.yelan.mechanics:collect_buffs',
    },
    {
        'id': 'character:yelan.c6_mastermind',
        'name': '运筹帷幄',
        'phase': 'action / before_hit',
        'condition': '六命施放元素爆发后二十秒内，至多五枚箭矢',
        'effect': '普通攻击改为发射破局矢，视为重击伤害，伤害为破局矢的百分之一百五十六',
        'implementation': 'gi_simulator.skills.yelan.mechanics:apply_mastermind',
    },
    {
        'id': 'character:yelan.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.yelan.definition:talent_level',
    },
)

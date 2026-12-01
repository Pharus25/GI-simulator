"""桑多涅：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import SANDRONE

CHARACTER_ID = SANDRONE.character_id
ENERGY_MAX = 60

# 星烁版本（*_conduct / *_swirl）在命中时按辉映状态替换，damage_type 为 None 并标记 reaction_damage。
DEFINITION = CharacterDefinition.for_character(SANDRONE, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'sweep': DamageComponent('combat1', 'param4', 'cryo', 'attack', 'charged'),
    'beam': DamageComponent('combat1', 'param5', 'cryo', 'attack', 'charged'),
    'beam_conduct': DamageComponent('combat1', 'param6', 'cryo', 'attack', None),
    'beam_swirl': DamageComponent('combat1', 'param11', 'cryo', 'attack', None),
    'overdrive': DamageComponent('combat1', 'param7', 'cryo', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'prism_shot': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill'),
    # 第二枚棱晶弹：辉映时转为星烁伤害（prism_conduct / prism_swirl）。
    'prism_second': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill'),
    'prism_conduct': DamageComponent('combat2', 'param2', 'cryo', 'attack', None),
    'prism_swirl': DamageComponent('combat2', 'param4', 'cryo', 'attack', None),
    'bombardment': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
    'ray': DamageComponent('combat3', 'param2', 'cryo', 'attack', 'burst'),
    'ray_conduct': DamageComponent('combat3', 'param3', 'cryo', 'attack', None),
    'ray_swirl': DamageComponent('combat3', 'param6', 'cryo', 'attack', None),
    'c4_conduct': DamageComponent(None, None, 'cryo', 'attack', None, fixed_multiplier=125, name='棱晶谐振炮·四命星超导'),
    'c4_swirl': DamageComponent(None, None, 'cryo', 'attack', None, fixed_multiplier=187.5, name='棱晶谐振炮·四命星扩散'),
    'cluster': DamageComponent(None, None, 'cryo', 'attack', 'charged', fixed_multiplier=100, name='集束型冷凝射线'),
    'cluster_conduct': DamageComponent(None, None, 'cryo', 'attack', None, fixed_multiplier=80, name='集束型冷凝射线·星超导'),
    'cluster_swirl': DamageComponent(None, None, 'cryo', 'attack', None, fixed_multiplier=120, name='集束型冷凝射线·星扩散'),
}, talent_upgrades={'combat1': 3, 'combat3': 5}, extra_parameters={
    'skill_cooldown': ('combat2', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '事象数式·游衍解析'
BURST_NAME = '事象数式·万理证毕'
A1_NAME = '悠久的演算机关'
A4_NAME = '淑女的行事准则'
STELLAR_PASSIVE_NAME = '星耀祝礼·唯理为光'
TALENT_NAMES = {'combat1': '事象数式·自明演绎', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME, 'passive3': STELLAR_PASSIVE_NAME}
CONSTELLATION_NAMES = {'c1': '鎏金未凋，夕暮已远', 'c2': '回望镜中，时岁翩然', 'c4': '世事皆数，昼来夜往',
                       'c6': '水仙梦醒，且望晨光'}
FAGIO_NAME = '法洁欧'
POWER_NAME = '解算功率'
TACTICS_NAME = '改进战术'
TERMS = {FAGIO_NAME: ('talents', 'combat1'), POWER_NAME: ('talents', 'combat1'), TACTICS_NAME: ('talents', 'passive1'),
         '极星辉域': ('talents', 'passive3')}

# 描述中的数值；业务代码只引用这些名称。
MAX_POWER = 100
OVERDRIVE_EXIT = 50
OFF_FIELD_DECAY_MULTIPLIER = 3
A1_POWER_THRESHOLD = 50
A1_SECOND_SHOT_MULTIPLIER = 4  # 原本 400%
A1_POWER_PER_STACK = 10
A1_MAX_STACKS = 10
A1_DURATION = 60
A1_RAY_PER_STACK = .1
A4_EM_PER_100_ATK = 8
A4_MAX_EM = 160
C1_DECODE_DIVISOR = 2
C1_STELLAR_BONUS = 30
C2_CRIT_DAMAGE = (40, 60, 80, 100)  # 基础 40%，每次冷凝射线 +20%，至多 3 层
C4_INTERVAL = 4
C6_ELEVATION = 20

# 以下来自 gcsim（本地描述未给出）：解算功率变化、射线节奏与上限。
GAIN_PER_TICK = 3.2          # 解算模式每 0.2 秒
GAIN_TICK_FRAMES = 12
BEAM_GAIN = 17               # 每次冷凝射线
DECAY_PER_TICK = 2.5         # 非解算模式每 0.5 秒（后台 ×3）
DECAY_TICK_FRAMES = 30
SKILL_POWER_REDUCTION = 100  # 浮行时快速降低（70 + 3×10）
MAX_BEAMS = 3
C1_MAX_BEAMS = 6
BEAM_POWER_NEEDED = (0, 12.8, 45.8, 78.8, 111.8, 144.8, 177.8)  # 发射 n 次射线前所需的剩余功率空间
OVERDRIVE_SHOTS = 3          # 功率过载时不指定参数的重击射击次数（gcsim 要求指定 frames；暂定值）
CA_WINDUP = 25               # 从待机、冲刺、跳跃或切人起手时的前摇
CA_FIRST_TICK = 18
OVERDRIVE_FIRST_TICK = 21
OVERDRIVE_INTERVAL = 24
OVERDRIVE_HIT_DELAY = 10      # 过载射击发出后命中
BEAM_INTERVAL = 60
SWEEP_INTERVALS = (24, 18, 25, 15, 18, 24, 18, 18, 22, 18, 18, 24, 18, 18, 24, 18, 18, 24, 18, 18, 24, 18, 18, 24)
CLUSTER_DELAY = 3
OVERDRIVE_SWITCH_DELAY = 19  # 功率达到上限后切换至功率过载的延迟
CA_ENDLAG = {'normal': 2, 'charged': 28, 'skill': 0, 'burst': 0, 'dash': 0, 'jump': 0, 'swap': 1}
CA_DEFAULT_ENDLAG = 20
C4_DELAY_FRAMES = 15


MECHANISMS = (
    {'id': 'character:sandrone.stellar_enable', 'name': '星耀祝礼·唯理为光', 'phase': 'reaction_capabilities / prepare_reaction_damage',
     'condition': '桑多涅在队伍中', 'effect': '超导/冰扩散转为星超导/星扩散；按桑多涅攻击力提升星烁基础伤害，至多 14%',
     'implementation': 'gi_simulator.skills.sandrone.mechanics:prepare_reaction_damage'},
    {'id': 'character:sandrone.decoding', 'name': '法洁欧·解算', 'phase': 'action',
     'condition': '重击且未处于功率过载', 'effect': '扫射与冷凝射线；射线次数按剩余解算功率空间决定或由 frames / beams 参数指定，结束时累计提升解算功率',
     'implementation': 'gi_simulator.skills.sandrone.mechanics:plan_charged_attack'},
    {'id': 'character:sandrone.overdrive', 'name': '功率过载', 'phase': 'action',
     'condition': '解算功率达到 100', 'effect': '重击改为间隔更长的冰元素射击；功率降至 50 以下退出',
     'implementation': 'gi_simulator.skills.sandrone.mechanics:change_power'},
    {'id': 'character:sandrone.power_decay', 'name': '解算功率降低', 'phase': 'battle',
     'condition': '不处于解算模式；按帧战斗每 0.5 秒，后台三倍', 'effect': '解算功率降低，每降低 10 点获得一层改进战术',
     'implementation': 'gi_simulator.skills.sandrone.mechanics:cool_fagio'},
    {'id': 'character:sandrone.stellar_hits', 'name': '辉映·星烁转化', 'phase': 'before_hit',
     'condition': '桑多涅处于辉映状态时，冷凝射线、第二枚棱晶弹、负温聚能光束命中', 'effect': '改为对应星烁反应伤害',
     'implementation': 'gi_simulator.skills.sandrone.mechanics:apply_hit_modifiers'},
    {'id': 'character:sandrone.a1', 'name': '悠久的演算机关', 'phase': 'action / before_hit',
     'condition': '突破一；辉映时施放战技且功率超过 50，或辉映时施放爆发',
     'effect': '第二枚棱晶弹造成原本 400% 伤害；爆发光束按改进战术层数每层 +10% 并清除层数',
     'implementation': 'gi_simulator.skills.sandrone.mechanics:apply_hit_modifiers'},
    {'id': 'character:sandrone.a4', 'name': '淑女的行事准则', 'phase': 'buffs',
     'condition': '突破四', 'effect': '每 100 点攻击力提高 8 点元素精通，至多 160 点',
     'implementation': 'gi_simulator.skills.sandrone.mechanics:collect_buffs'},
    {'id': 'character:sandrone.c1', 'name': '一命', 'phase': 'prepare_reaction_damage',
     'condition': '一命，解算模式期间', 'effect': '功率提升速度减半（射线至多 6 次），全队星烁反应伤害提升 30%',
     'implementation': 'gi_simulator.skills.sandrone.mechanics:prepare_reaction_damage'},
    {'id': 'character:sandrone.c2', 'name': '二命冷凝射线暴伤', 'phase': 'before_hit',
     'condition': '二命，辉映时冷凝射线命中', 'effect': '暴击伤害提升 40%，本次解算每次射线再 +20%，至多 3 层',
     'implementation': 'gi_simulator.skills.sandrone.mechanics:apply_hit_modifiers'},
    {'id': 'character:sandrone.c4', 'name': '四命协同攻击', 'phase': 'on_reaction_damage',
     'condition': '四命，桑多涅的星烁反应伤害命中，4 秒限频', 'effect': '造成攻击力 125% 星超导或 187.5% 星扩散伤害',
     'implementation': 'gi_simulator.skills.sandrone.mechanics:on_reaction_damage'},
    {'id': 'character:sandrone.c6', 'name': '六命集束射线', 'phase': 'action / prepare_reaction_damage',
     'condition': '六命，本次解算第三次及之后的冷凝射线', 'effect': '额外一段集束射线（辉映时为星烁伤害）；桑多涅的星烁伤害擢升 20%',
     'implementation': 'gi_simulator.skills.sandrone.mechanics:plan_charged_attack'},
    {'id': 'character:sandrone.expire', 'name': '桑多涅状态到期', 'phase': 'expiry',
     'condition': '改进战术或四命限频结束', 'effect': '清除层数或恢复就绪',
     'implementation': 'gi_simulator.skills.sandrone.mechanics:expire_sandrone'},
    {'id': 'character:sandrone.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '普攻在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.sandrone.definition:talent_level'},
)

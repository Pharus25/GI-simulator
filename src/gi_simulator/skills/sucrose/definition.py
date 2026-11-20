"""砂糖：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import SUCROSE

CHARACTER_ID = SUCROSE.character_id
ENERGY_MAX = 80

DEFINITION = CharacterDefinition.for_character(SUCROSE, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'anemo', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'anemo', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'anemo', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'anemo', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param5', 'anemo', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param7', 'anemo', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'anemo', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'anemo', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
    'field_tick': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
    # 元素转化后的附加伤害：元素在命中前替换为吸收的元素。
    'field_absorb': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'skill_cooldown': ('combat2', 'param2'),
    'burst_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '风灵作成·陆叁零捌'
BURST_NAME = '禁·风灵作成·柒伍同构贰型'
A1_NAME = '触媒置换术'
A4_NAME = '小小的慧风'
C1_NAME = '堆叠真空域'
C2_NAME = '不羁型贝特'
C4_NAME = '炼金的偏执'
C6_NAME = '混元熵增论'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
TERMS = {'元素转化': ('talents', 'combat3')}

ABSORB_ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo')
SWIRL_REACTIONS = ('swirl', 'stellar_swirl')

# 描述中的数值；业务代码只引用这些名称。
SKILL_COOLDOWN = 15
BURST_DURATION = 6
A1_MASTERY = 50
A1_DURATION = 8
A4_MASTERY_RATIO = .2
A4_DURATION = 8
C1_CHARGES = 2
C2_EXTENSION = 2
C4_HITS = 7
C4_MIN_REDUCTION = 1
C4_MAX_REDUCTION = 7
C4_COUNT_INTERVAL = .1
C6_BONUS = 20

# 魔导·秘仪（队伍至少两名魔女会成员，见 catalog.affiliations）：本地数据未收录，按 gcsim。
RITE_DAMAGE_TYPES = ('normal', 'charged', 'plunge', 'skill', 'burst')
RITE_SKILL_BONUS = 5.71428      # 施放元素战技：全队上述伤害 +5.71428%，15 秒
RITE_SKILL_DURATION = 15
RITE_BURST_BONUS = 7.14285      # 施放元素爆发：魔女会成员上述伤害 +7.14285%，20 秒
RITE_BURST_DURATION = 20
RITE_C6_BONUS = 8.5714          # 六命：魔女会成员的对应元素伤害加成另 +8.5714%

# 按帧战斗（gcsim）：首跳在施放后 137 帧、之后每 113 帧，持续到 6 秒（二命 8 秒）后 5 帧，即 3 跳（二命 4 跳）；
# 领域状态保持到最后一跳。吸收检查从第 136 帧起每 18 帧一次，持续期间至多 duration/18 次。
FIELD_FIRST_TICK = 137
FIELD_TICK_INTERVAL = 113
FIELD_TICK_GRACE = 5
ABSORB_START = 136
ABSORB_INTERVAL = 18
SKILL_PARTICLES = 4
CHARGED_WINDUP = 15            # 从普攻、重击衔接时省去的重击前摇


def field_ticks(cons):
    duration = (BURST_DURATION + (C2_EXTENSION if cons >= 2 else 0)) * 60
    return (duration + FIELD_TICK_GRACE - FIELD_FIRST_TICK) // FIELD_TICK_INTERVAL + 1


def field_frames(cons):
    """领域状态的帧数：到最后一跳为止。"""
    return FIELD_FIRST_TICK + (field_ticks(cons) - 1) * FIELD_TICK_INTERVAL + 1


MECHANISMS = (
    {'id': 'character:sucrose.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '施放元素战技', 'effect': '风元素伤害；一命两次可使用次数', 'implementation': 'gi_simulator.skills.sucrose.mechanics:build_effects'},
    {'id': 'character:sucrose.field', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '大型风灵持续 6 秒（二命 8 秒）造成风元素持续伤害；元素转化后每次附加对应元素伤害',
     'implementation': 'gi_simulator.skills.sucrose.mechanics:build_effects'},
    {'id': 'character:sucrose.absorb', 'name': '元素转化', 'phase': 'battle / explicit',
     'condition': '大型风灵存在期间接触火、水、雷、冰元素（每次施放一次）',
     'effect': '记录吸收的元素；按帧战斗按敌人当前附着检查，显式接口由调用方确认',
     'implementation': 'gi_simulator.skills.sucrose.mechanics:absorb_element'},
    {'id': 'character:sucrose.a1', 'name': A1_NAME, 'phase': 'on_event',
     'condition': '突破一，砂糖触发扩散或星扩散', 'effect': '队伍中对应元素的角色（不含砂糖）元素精通 +50，8 秒',
     'implementation': 'gi_simulator.skills.sucrose.mechanics:on_swirl'},
    {'id': 'character:sucrose.a4', 'name': A4_NAME, 'phase': 'after_hit',
     'condition': '突破四，元素战技或元素爆发命中敌人', 'effect': '其他队员获得砂糖元素精通 20% 的元素精通，8 秒（命中时取值）',
     'implementation': 'gi_simulator.skills.sucrose.mechanics:after_own_hit'},
    {'id': 'character:sucrose.c4', 'name': C4_NAME, 'phase': 'battle',
     'condition': '四命，普攻或重击累计命中 7 次（每 0.1 秒至多计数一次）', 'effect': '元素战技冷却随机缩短 1～7 秒（按帧战斗）',
     'implementation': 'gi_simulator.skills.sucrose.battle:battle_adapter'},
    {'id': 'character:sucrose.c6', 'name': C6_NAME, 'phase': 'buffs',
     'condition': '六命，大型风灵发生元素转化', 'effect': '技能持续期间全队对应元素伤害加成 +20%',
     'implementation': 'gi_simulator.skills.sucrose.mechanics:collect_buffs'},
    # gcsim 在伤害时结算（攻击修正），锁面板不冻结。
    {'id': 'character:sucrose.rite', 'snapshot': 'live', 'name': '魔导·秘仪', 'phase': 'action',
     'condition': '队伍至少两名魔女会成员（gcsim）', 'effect': '施放战技：全队普攻、重击、下落、战技、爆发伤害 +5.71% 15 秒；施放爆发：魔女会成员 +7.14% 20 秒；六命魔女会成员另 +8.57%',
     'implementation': 'gi_simulator.skills.sucrose.mechanics:rite_effects'},
    {'id': 'character:sucrose.expire', 'name': '砂糖状态到期', 'phase': 'expiry',
     'condition': '大型风灵结束', 'effect': '清除领域与吸收的元素', 'implementation': 'gi_simulator.skills.sucrose.mechanics:expire_sucrose'},
    {'id': 'character:sucrose.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.sucrose.definition:talent_level'},
)

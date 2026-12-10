"""叶洛亚：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import ILLUGA

CHARACTER_ID = ILLUGA.character_id
ENERGY_MAX = 60

# 元素战技与元素爆发的伤害同时基于元素精通与防御力：分量按元素精通部分建模，防御力部分（*_defense）在命中前
# 作为附加基础伤害加入（与 gcsim 的 FlatDmg 等价，同样受增伤、暴击与抗性影响）。
# 二命「阿咚」的追加伤害基于 400% 元素精通与 200% 防御力，视为元素爆发伤害。
DEFINITION = CharacterDefinition.for_character(ILLUGA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'skill_press': DamageComponent('combat2', 'param1', 'geo', 'elemental_mastery', 'skill', name='衔莺破晓 · 点按伤害'),
    'skill_hold': DamageComponent('combat2', 'param3', 'geo', 'elemental_mastery', 'skill', name='衔莺破晓 · 长按伤害'),
    'burst': DamageComponent('combat3', 'param1', 'geo', 'elemental_mastery', 'burst', name='鉴照无影 · 技能伤害'),
    'c2_hit': DamageComponent(None, None, 'geo', 'elemental_mastery', 'burst', fixed_multiplier=400,
                              name='噬枝之麋 · 阿咚'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'skill_press_defense': ('combat2', 'param2'),
    'skill_hold_defense': ('combat2', 'param4'),
    'skill_cooldown': ('combat2', 'param5'),
    'burst_defense': ('combat3', 'param2'),
    'song_geo_mastery': ('combat3', 'param3'),
    'song_lunar_mastery': ('combat3', 'param4'),
    'song_stacks': ('combat3', 'param5'),
    'song_construct_stacks': ('combat3', 'param6'),
    'song_duration': ('combat3', 'param7'),
    'burst_cooldown': ('combat3', 'param8'),
    'burst_energy': ('combat3', 'param9'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '衔莺破晓'
BURST_NAME = '鉴照无影'
A1_NAME = '铸灯者的盟约'
A4_NAME = '狩魔者的黄昏'
LUNAR_PASSIVE_NAME = '月兆祝赐·凌冬不凋'
TALENT_NAMES = {'combat1': '守誓枪术', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME, 'passive3': LUNAR_PASSIVE_NAME}
C1_NAME = '告警之雉'
C2_NAME = '噬枝之麋'
C4_NAME = '逐日之狼'
C6_NAME = '魇夜之莺'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
SONG_NAME = '魇夜的莺歌'
STACK_NAME = '夜莺之歌'
OATH_NAME = '执灯之誓'
BIRD_NAME = '阿咚'
TERMS = {SONG_NAME: ('talents', 'combat3'), STACK_NAME: ('talents', 'combat3'), OATH_NAME: ('talents', 'passive1'),
         BIRD_NAME: ('talents', 'combat2')}

# 天赋与命座描述中的数值（百分点、点数、层数或秒）；validation.py 核对描述。
MAX_CONSTRUCT_STACKS = 15
A1_DURATION = 20
A1_CRIT_RATE = 5
A1_CRIT_DAMAGE = 10
A1_MASTERY = 50
# 突破四：队伍中 1/2/3 名水元素或岩元素角色（含叶洛亚自己，gcsim 同）时追加的元素精通比例（百分点）。
A4_GEO_RATIOS = (7, 14, 24)
A4_LUNAR_RATIOS = (48, 96, 160)
C1_ENERGY = 12
C1_INTERVAL = 15
C2_STACKS = 7
C2_MASTERY_RATIO = 400
C2_DEFENSE_RATIO = 200
C4_DEFENSE = 200
C6_CRIT_RATE = 10
C6_CRIT_DAMAGE = 30
C6_MASTERY = 80
# 按帧战斗（gcsim）：点按 / 长按战技第 24 / 33 帧给予执灯之誓并开始冷却，第 27 / 36 帧命中；命中产生 4 或 5 个
# 岩元素微粒（各 50%），0.5 秒一次。元素爆发第 48 帧命中并获得魇夜的莺歌（执灯之誓在施放时给予，本项目在
# 第 48 帧的施放效果中给予）。二命阿咚在消耗第 7 层后 50 帧命中。
PARTICLE_GATE_FRAMES = 30
C2_DELAY_FRAMES = 50

LUNAR_CRYSTALLIZE = 'lunar_crystallize'


MECHANISMS = (
    {'id': 'character:illuga.lunar_moonsign', 'name': LUNAR_PASSIVE_NAME, 'phase': 'reaction_capabilities',
     'condition': '叶洛亚在队伍中', 'effect': '叶洛亚计为月兆角色，队伍月兆提升一级；不开启月反应',
     'implementation': 'gi_simulator.skills.illuga.mechanics:reaction_capabilities'},
    {'id': 'character:illuga.skill', 'name': SKILL_NAME, 'phase': 'action / before_hit',
     'condition': '点按或长按元素战技', 'effect': '基于元素精通与防御力的岩元素战技伤害',
     'implementation': 'gi_simulator.skills.illuga.mechanics:apply_hit_modifiers'},
    {'id': 'character:illuga.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发',
     'effect': '基于元素精通与防御力的岩元素爆发伤害；获得 20 秒魇夜的莺歌与 21 层夜莺之歌（场上每个岩元素创造物额外 5 层，'
               '每次爆发至多 15 层；月结晶的月笼计为 3 个），重置二命计数',
     'implementation': 'gi_simulator.skills.illuga.mechanics:start_song'},
    {'id': 'character:illuga.moondrift', 'name': '月笼与夜莺之歌', 'phase': 'on_reaction_state',
     'condition': '魇夜的莺歌期间，月结晶反应形成新的月笼（gcsim 一次生成 3 个岩元素创造物）',
     'effect': '额外获得 15 层夜莺之歌（与施放时的额外层数共用每次爆发 15 层的上限）',
     'implementation': 'gi_simulator.skills.illuga.mechanics:reaction_state'},
    {'id': 'character:illuga.song', 'name': STACK_NAME, 'phase': 'before_hit',
     'condition': '魇夜的莺歌期间，当前场上角色的普攻、重击、下落攻击、元素战技或元素爆发造成岩元素伤害，或造成直接月结晶伤害',
     'effect': '消耗 1 层，伤害提升叶洛亚元素精通的一定比例（直接月结晶使用更高的比例）；层数耗尽时效果解除',
     'implementation': 'gi_simulator.skills.illuga.mechanics:apply_song'},
    {'id': 'character:illuga.a1', 'name': A1_NAME, 'phase': 'action / before_hit / prepare_reaction_damage / buffs',
     'condition': '突破一；施放元素战技或元素爆发后 20 秒内，队伍中的其他角色',
     'effect': '岩元素伤害（含月结晶）暴击率提升 5%、暴击伤害提升 10%；月兆·满辉时元素精通提升 50 点（六命强化）',
     'implementation': 'gi_simulator.skills.illuga.mechanics:apply_oath'},
    {'id': 'character:illuga.a4', 'name': A4_NAME, 'phase': 'before_hit',
     'condition': '突破四；队伍中有 1/2/3 名水元素或岩元素角色',
     'effect': '夜莺之歌追加叶洛亚元素精通 7%/14%/24% 的伤害，直接月结晶为 48%/96%/160%',
     'implementation': 'gi_simulator.skills.illuga.mechanics:song_ratio'},
    {'id': 'character:illuga.c1', 'name': C1_NAME, 'phase': 'battle adapter',
     'condition': '一命；叶洛亚在场上时自身触发结晶或月结晶，15 秒一次', 'effect': '恢复 12 点元素能量',
     'implementation': 'gi_simulator.skills.illuga.battle:battle_adapter'},
    {'id': 'character:illuga.c2', 'name': C2_NAME, 'phase': 'before_hit / followup',
     'condition': '二命；魇夜的莺歌期间每消耗 7 层夜莺之歌',
     'effect': '阿咚造成一次基于 400% 元素精通与 200% 防御力的岩元素爆发伤害',
     'implementation': 'gi_simulator.skills.illuga.mechanics:apply_song'},
    {'id': 'character:illuga.c4', 'name': C4_NAME, 'phase': 'buffs',
     'condition': '四命；魇夜的莺歌期间，当前场上角色', 'effect': '防御力提升 200 点',
     'implementation': 'gi_simulator.skills.illuga.mechanics:collect_buffs'},
    {'id': 'character:illuga.c6', 'name': C6_NAME, 'phase': 'buffs / before_hit',
     'condition': '六命，执灯之誓', 'effect': '暴击率与暴击伤害提升变为 10% / 30%，满辉时元素精通提升变为 80 点',
     'implementation': 'gi_simulator.skills.illuga.mechanics:oath_values'},
    {'id': 'character:illuga.expire', 'name': '叶洛亚状态到期', 'phase': 'expiry',
     'condition': '魇夜的莺歌或执灯之誓持续时间结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.illuga.mechanics:expire_illuga'},
    {'id': 'character:illuga.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.illuga.definition:talent_level'},
)

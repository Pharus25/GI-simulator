"""菈乌玛：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import LAUMA

CHARACTER_ID = LAUMA.character_id
ENERGY_MAX = 60

# 重击动作 charged_attack 为「唤灵之祷」（不模拟灵使化形的奔行与体力）。霜林圣域攻击为攻击力倍率 +
# 元素精通附加基础伤害（命中阶段追加）。直接月绽放伤害在 mechanics 中标记 reaction_damage，damage_type 为 None。
DEFINITION = CharacterDefinition.for_character(LAUMA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'dendro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'dendro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'dendro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param9', 'dendro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param10', 'dendro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param11', 'dendro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param12', 'dendro', 'attack', 'plunge'),
    'skill_press': DamageComponent('combat2', 'param1', 'dendro', 'attack', 'skill'),
    'skill_hold': DamageComponent('combat2', 'param2', 'dendro', 'attack', 'skill'),
    'hold_bloom': DamageComponent('combat2', 'param3', 'dendro', 'elemental_mastery', None),
    'sanctuary': DamageComponent('combat2', 'param4', 'dendro', 'attack', 'skill'),
    'c6_sanctuary_bloom': DamageComponent(None, None, 'dendro', 'elemental_mastery', None, fixed_multiplier=185,
                                          name='霜林圣域·月绽放'),
    'c6_normal_bloom': DamageComponent(None, None, 'dendro', 'elemental_mastery', None, fixed_multiplier=150,
                                       name='苍色祷歌·普通攻击'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'sanctuary_mastery': ('combat2', 'param5'),
    'sanctuary_duration': ('combat2', 'param6'),
    'moon_song_duration': ('combat2', 'param7'),
    'resistance_shred': ('combat2', 'param8'),
    'shred_duration': ('combat2', 'param9'),
    'skill_cooldown': ('combat2', 'param10'),
    'burst_hymns': ('combat3', 'param1'),
    'hymns_per_song': ('combat3', 'param2'),
    'hymn_bloom_mastery': ('combat3', 'param3'),
    'hymn_lunar_mastery': ('combat3', 'param4'),
    'hymn_duration': ('combat3', 'param5'),
    'burst_cooldown': ('combat3', 'param6'),
    'burst_energy': ('combat3', 'param7'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '圣言述咏·终宵永眠'
BURST_NAME = '圣言述咏·众心为月'
A1_NAME = '奉向霜夜的明光'
A4_NAME = '奉向甘泉的沐濯'
LUNAR_PASSIVE_NAME = '月兆祝赐·千籁恩宠'
TALENT_NAMES = {'combat1': '林麓旅踏', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME, 'passive3': LUNAR_PASSIVE_NAME}
C1_NAME = '「唇啊，为我纺出歌与吟哦」'
C2_NAME = '「纺出那终北的告诫与述说」'
C4_NAME = '「汝、切莫贪恋巨熊的权柄」'
C6_NAME = '「我愿将这血与泪奉予月明」'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
SANCTUARY_NAME = '霜林圣域'
MOON_SONG_NAME = '月咏'
HYMN_NAME = '苍色祷歌'
THREAD_NAME = '生之纺线'
TERMS = {SANCTUARY_NAME: ('talents', 'combat2'), MOON_SONG_NAME: ('talents', 'combat2'),
         HYMN_NAME: ('talents', 'combat3'), THREAD_NAME: ('constellations', 'c1')}

# 天赋与命座描述中的数值（百分点、层数或秒）；validation.py 核对描述。
MAX_DEW = 3
A1_DURATION = 20
A1_FIXED_CRIT_RATE = 15
A1_FIXED_CRIT_DAMAGE = 100
A1_GLEAM_CRIT_RATE = 10
A1_GLEAM_CRIT_DAMAGE = 20
A4_SKILL_BONUS_PER_EM = .04
A4_SKILL_BONUS_MAX = 32
LUNAR_BASE_PER_EM = .0175
LUNAR_BASE_MAX = 14
C1_DURATION = 20
C1_HEAL_MASTERY = 500
C1_INTERVAL = 1.9
C2_BLOOM_MASTERY = 500
C2_LUNAR_MASTERY = 400
C2_GLEAM_BONUS = 40
C4_ENERGY = 4
C4_INTERVAL = 5
C6_HYMNS = 2
C6_MAX_STRIKES = 8
C6_GLEAM_ELEVATION = 25

BLOOM_REACTIONS = ('bloom', 'hyperbloom', 'burgeon')
LUNAR_BLOOM = 'lunar_bloom'

# 按帧战斗（gcsim）：点按第 16 帧命中；长按第 29 帧消耗草露、第 45 帧两段同时命中；霜林圣域自施放起第 62 帧
# 首跳，每 117 帧一次，共 8 次。爆发第 96 帧获得苍色祷歌并开始十五秒窗口。圣域命中产球：3.3 秒一次，
# 1 个草元素微粒（30% 为 2 个）。六命圣域月绽放在圣域命中后 16 帧；一命治疗在月绽放后 5 帧。
HOLD_DEW_FRAME = 29
SANCTUARY_FIRST = 62
SANCTUARY_INTERVAL = 117
SANCTUARY_TICKS = 8
BURST_EFFECT_FRAME = 96
PARTICLE_GATE_FRAMES = 198
PARTICLE_DOUBLE_CHANCE = .3
C6_DELAY_FRAMES = 16


MECHANISMS = (
    {'id': 'character:lauma.lunar_enable', 'name': LUNAR_PASSIVE_NAME, 'phase': 'reaction_capabilities',
     'condition': '菈乌玛在队伍中', 'effect': '队伍的绽放转为月绽放；菈乌玛计为月兆角色，队伍月兆提升一级',
     'implementation': 'gi_simulator.skills.lauma.mechanics:reaction_capabilities'},
    {'id': 'character:lauma.lunar_base', 'name': '月绽放基础伤害提升', 'phase': 'prepare_reaction_damage',
     'condition': '队伍角色造成月绽放伤害', 'effect': '基于菈乌玛元素精通，每点提升 0.0175% 基础伤害，至多 14%',
     'implementation': 'gi_simulator.skills.lauma.mechanics:prepare_reaction_damage'},
    {'id': 'character:lauma.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '点按，或拥有草露时长按（消耗至多 3 枚草露）',
     'effect': '草元素战技伤害；长按另造成按消耗草露数计算的直接月绽放伤害并获得等量月咏；展开霜林圣域',
     'implementation': 'gi_simulator.skills.lauma.mechanics:build_effects'},
    {'id': 'character:lauma.sanctuary', 'name': SANCTUARY_NAME, 'phase': 'periodic / before_hit',
     'condition': '施放元素战技后 15 秒内', 'effect': '每 117 帧造成攻击力与元素精通计算的草元素战技伤害',
     'implementation': 'gi_simulator.skills.lauma.mechanics:apply_hit_modifiers'},
    {'id': 'character:lauma.shred', 'name': '霜林圣域·减抗', 'phase': 'after_hit',
     'condition': '元素战技或霜林圣域命中', 'effect': '敌人草元素与水元素抗性降低，持续 10 秒',
     'implementation': 'gi_simulator.skills.lauma.mechanics:after_own_hit'},
    {'id': 'character:lauma.pale_hymn', 'name': HYMN_NAME, 'phase': 'prepare_reaction_damage',
     'condition': '队伍角色造成绽放、超绽放、烈绽放或月绽放伤害，且菈乌玛持有苍色祷歌',
     'effect': '消耗一层（六命圣域月绽放不消耗），按菈乌玛元素精通提升该次伤害',
     'implementation': 'gi_simulator.skills.lauma.mechanics:prepare_reaction_damage'},
    {'id': 'character:lauma.moon_song', 'name': MOON_SONG_NAME, 'phase': 'action',
     'condition': '施放爆发时持有月咏，或爆发后 15 秒内获得月咏（每次爆发一次）',
     'effect': '消耗全部月咏，每层获得 6 层苍色祷歌',
     'implementation': 'gi_simulator.skills.lauma.mechanics:convert_moon_song'},
    {'id': 'character:lauma.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '获得 18 层苍色祷歌（每层独立持续 15 秒）',
     'implementation': 'gi_simulator.skills.lauma.mechanics:build_effects'},
    {'id': 'character:lauma.a1', 'name': A1_NAME, 'phase': 'prepare_reaction_damage',
     'condition': '突破一，施放元素战技后 20 秒内',
     'effect': '月兆·初辉：绽放、超绽放、烈绽放可暴击（暴击率 15%、暴击伤害 100%）；满辉：月绽放暴击率 +10%、暴伤 +20%',
     'implementation': 'gi_simulator.skills.lauma.mechanics:prepare_reaction_damage'},
    {'id': 'character:lauma.a4', 'name': A4_NAME, 'phase': 'buffs',
     'condition': '突破四', 'effect': '元素战技伤害提升，每点元素精通 0.04%，至多 32%',
     'implementation': 'gi_simulator.skills.lauma.mechanics:collect_buffs'},
    {'id': 'character:lauma.c1', 'name': THREAD_NAME, 'phase': 'action',
     'condition': '一命，施放战技或爆发后 20 秒内，队伍触发月绽放，1.9 秒一次',
     'effect': '为当前场上角色恢复菈乌玛元素精通 500% 的生命值',
     'implementation': 'gi_simulator.skills.lauma.mechanics:build_effects'},
    {'id': 'character:lauma.c2', 'name': C2_NAME, 'phase': 'prepare_reaction_damage',
     'condition': '二命', 'effect': '苍色祷歌额外提升（绽放类精通 500%、月绽放精通 400%）；满辉时月绽放伤害提升 40%',
     'implementation': 'gi_simulator.skills.lauma.mechanics:prepare_reaction_damage'},
    {'id': 'character:lauma.c4', 'name': C4_NAME, 'phase': 'after_hit',
     'condition': '四命，霜林圣域命中，5 秒一次', 'effect': '恢复 4 点元素能量',
     'implementation': 'gi_simulator.skills.lauma.mechanics:after_own_hit'},
    {'id': 'character:lauma.c6', 'name': C6_NAME, 'phase': 'after_hit / action / prepare_reaction_damage',
     'condition': '六命：霜林圣域命中（每次圣域至多 8 次）；持有苍色祷歌时普通攻击',
     'effect': '圣域追加元素精通 185% 的直接月绽放并获得 2 层苍色祷歌；普攻消耗一层转为元素精通 150% 的直接月绽放；满辉时月绽放擢升 25%',
     'implementation': 'gi_simulator.skills.lauma.mechanics:after_own_hit'},
    {'id': 'character:lauma.expire', 'name': '菈乌玛状态到期', 'phase': 'expiry',
     'condition': '霜林圣域、月咏、苍色祷歌、爆发窗口、突破一或一命窗口、限频结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.lauma.mechanics:expire_lauma'},
    {'id': 'character:lauma.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.lauma.definition:talent_level'},
)

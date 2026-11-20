"""神里绫华：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import KAMISATOAYAKA

CHARACTER_ID = KAMISATOAYAKA.character_id
CONSTELLATION_RECORD_ID = 201
ENERGY_MAX = 80

DEFINITION = CharacterDefinition.for_character(KAMISATOAYAKA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    # 四段为 param4 × 3，重击为 param8 × 3（上游标签 “{param4}*3”、“{param8}*3”）。
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param7', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param8', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill'),
    'burst_cut': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
    'burst_bloom': DamageComponent('combat3', 'param2', 'cryo', 'attack', 'burst'),
    # 二命的小型霜见雪关扉：倍率同切割/绽放，命中前按 C2_DAMAGE_RATIO 修正（见 mechanics.scale_c2）。
    'burst_cut_c2': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
    'burst_bloom_c2': DamageComponent('combat3', 'param2', 'cryo', 'attack', 'burst'),
    # 霰步结束时的寒冰只施加冰元素附着，不造成伤害（gcsim 同，倍率为零）。
    'senho': DamageComponent(None, None, 'cryo', 'attack', None, fixed_multiplier=0, name='神里流·霰步'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'skill_cooldown': ('combat2', 'param2'),
    'burst_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

# 日志与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
NORMAL_NAME = '神里流·倾'  # combat1
SKILL_NAME = '神里流·冰华'  # combat2
SPRINT_NAME = '神里流·霰步'  # combatsp
BURST_NAME = '神里流·霜灭'  # combat3
A1_NAME = '天罪国罪镇词'  # passive1
A4_NAME = '寒天宣命祝词'  # passive2
C1_NAME = '霜杀墨染樱'
C2_NAME = '三重雪关扉'
C4_NAME = '盈缺流返'
C6_NAME = '间水月'
TALENT_NAMES = {'combat1': NORMAL_NAME, 'combat2': SKILL_NAME, 'combatsp': SPRINT_NAME, 'combat3': BURST_NAME,
                'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
FROSTFLAKE_NAME = '霜见雪关扉'
C6_TERM = '薄冰舞踏'
TERMS = {FROSTFLAKE_NAME: ('talents', 'combat3'), C6_TERM: ('constellations', 'c6')}

# 霰步附魔持续时间（combatsp param3，秒），只有一个取值，validation.py 核对。
INFUSION_DURATION = 5
INFUSION_DAMAGE_TYPES = ('normal', 'charged', 'plunge')

# 天赋与命座描述中的数值（百分点或秒）；业务代码只引用这些名称。
A1_DAMAGE_BONUS = 30
A1_DURATION = 6
A1_DAMAGE_TYPES = ('normal', 'charged')
A4_CRYO_BONUS = 18
A4_DURATION = 10
C1_CHANCE = 0.5
C1_COOLDOWN_REDUCTION = 0.3
C1_ICD = 0.1
C2_EXTRA_FROSTFLAKES = 2
C2_DAMAGE_RATIO = 20
C4_DEFENSE_SHRED = 30
C4_DURATION = 6
C6_CHARGED_BONUS = 298
C6_INTERVAL = 10
C6_CLEAR_DELAY = 0.5

# 按帧战斗（gcsim）：爆发在第 104 帧锁定面板并开始切割，共 19 次、每 15 帧一次；
# 绽放在第 404 帧（104 + 300）。首跳与间隔见 battle_timings.json periods。
BURST_CUTS = 19

MECHANISMS = (
    {
        'id': 'character:kamisatoayaka.senho',
        'name': '神里流·霰步',
        'phase': 'action',
        'condition': '施展霰步（按帧战斗中神里绫华的冲刺）',
        'effect': '结束时对周围敌人施加冰元素附着（不造成伤害），并获得五秒冰元素附魔',
        'implementation': 'gi_simulator.skills.ayaka.mechanics:start_infusion',
    },
    {
        'id': 'character:kamisatoayaka.infusion',
        'name': '霰步冰元素附魔',
        'phase': 'action',
        'condition': '附魔持续期间进行普通攻击、重击或下落攻击',
        'effect': '物理伤害转为冰元素伤害',
        'implementation': 'gi_simulator.skills.ayaka.mechanics:infuse',
    },
    {
        'id': 'character:kamisatoayaka.a1',
        'name': A1_NAME,
        'phase': 'action',
        'condition': '突破一，施放神里流·冰华',
        'effect': '六秒内普通攻击与重击造成的伤害提升百分之三十',
        'implementation': 'gi_simulator.skills.ayaka.mechanics:grant_a1',
    },
    {
        'id': 'character:kamisatoayaka.a4',
        'name': A4_NAME,
        'phase': 'after_hit',
        'condition': '突破四，霰步结束时释放的寒冰命中敌人',
        'effect': '获得百分之十八冰元素伤害加成，持续十秒（不模拟体力恢复）',
        'implementation': 'gi_simulator.skills.ayaka.mechanics:apply_a4',
    },
    {
        'id': 'character:kamisatoayaka.frostflake',
        'name': FROSTFLAKE_NAME,
        'phase': 'action',
        'condition': '施放元素爆发',
        'effect': '霜见雪关扉持续切割十九次，结束时绽放；按帧战斗在开始切割时锁定面板',
        'implementation': 'gi_simulator.skills.ayaka.mechanics:open_frostflake',
    },
    {
        'id': 'character:kamisatoayaka.c1',
        'name': C1_NAME,
        'phase': 'battle',
        'condition': '一命，按帧战斗中普通攻击或重击造成冰元素伤害',
        'effect': '百分之五十几率使神里流·冰华冷却缩减零点三秒，成功后零点一秒内不再触发',
        'implementation': 'gi_simulator.skills.ayaka.battle:resolved',
    },
    {
        'id': 'character:kamisatoayaka.c2',
        'name': C2_NAME,
        'phase': 'action / before_hit',
        'condition': '二命，霜见雪关扉每次切割与绽放',
        'effect': '两股较小的霜见雪关扉各造成原本百分之二十的伤害',
        'implementation': 'gi_simulator.skills.ayaka.mechanics:scale_c2',
    },
    {
        'id': 'character:kamisatoayaka.c4',
        'name': C4_NAME,
        'phase': 'action',
        'condition': '四命，霜见雪关扉造成伤害',
        'effect': '敌人防御力降低百分之三十，持续六秒（在该次伤害之后生效）',
        'implementation': 'gi_simulator.skills.ayaka.mechanics:frostflake_damages',
    },
    {
        'id': 'character:kamisatoayaka.c6',
        'name': C6_NAME,
        'phase': 'buffs / after_hit',
        'condition': '六命，持有薄冰舞踏时重击',
        'effect': '重击伤害提高百分之二百九十八；重击命中零点五秒后清除，十秒后再次获得',
        'implementation': 'gi_simulator.skills.ayaka.mechanics:apply_c6',
    },
    {
        'id': 'character:kamisatoayaka.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.ayaka.definition:talent_level',
    },
)

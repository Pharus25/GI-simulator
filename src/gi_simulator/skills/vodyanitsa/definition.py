"""角色身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import VODYANITSA

CHARACTER_ID = VODYANITSA.character_id

LINKED_TALENT_IDS = ('N11400001', 'N11400002')

# 机制数值；业务代码只引用这些名称。
# 领唱/重唱：基于超过 40000 的生命值上限，
# 65000 时达到上限 3500（水冰伤害）/ 6500（星扩散）。
LEAD_CHARGES = 25
CHORUS_CHARGES = 10
CHARGE_DURATION = 30
HP_THRESHOLD = 40_000
HP_CAP = 65_000
ELEMENTAL_PER_HP = 0.14
STELLAR_PER_HP = 0.26
ANEMO_SHRED = 35  # 突破一：流荡风旋降低风元素抗性（百分点）
ANEMO_SHRED_DURATION = 6
RADIANCE_EXTENSION = 4  # 突破一：辉映·星扩散延长秒数
VORTEX_AFTERGLOW_DURATION = 5  # 二命：流荡风旋引爆后仍按星扩散分支判定的秒数
C1_ATTACK_PER_HP = 0.008
C1_DURATION = 5
C2_DURATION = 5
C2_CRIT_DAMAGE = 50
C2_STELLAR_CRIT_DAMAGE = 60
C2_SONG_EXTENSION = 9
C4_HEALTH_THRESHOLD = 0.4
C4_HEALING_BONUS = 50
C4_HP_PERCENT = 20
C4_DURATION = 6
C4_MAX_LAYERS = 3
C6_ELEVATION = 25
C6_DAMAGE_BONUS = 60

# 日志、治疗与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '宣叙·晨声纷流'  # combat2
BURST_NAME = '终奏·伴尔沉沦'  # combat3
VORTEX_PASSIVE_NAME = '最后的塑诗者'  # passive1
CHARGE_PASSIVE_NAME = '十二弦的泪歌'  # passive2
C1_NAME = '聚光灯下的水华'
C2_NAME = '穿彻风雪的余响'
C4_NAME = '柔波摇漾的低诉'
C6_NAME = '永不落幕的盛歌'
SONG_NAME = '遥久之歌'
HORN_NAME = '唤春角笛'
VORTEX_NAME = '流荡风旋'
LEAD_NAME = '领唱'
CHORUS_NAME = '重唱'
DUET_NAME = '黑与白的双音'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME,
                'passive1': VORTEX_PASSIVE_NAME, 'passive2': CHARGE_PASSIVE_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
TERMS = {SONG_NAME: ('talents', 'combat2'), HORN_NAME: ('talents', 'combat2'),
         VORTEX_NAME: ('talents', 'passive1'), '辉映': ('talents', 'passive1'),
         LEAD_NAME: ('talents', 'passive2'), CHORUS_NAME: ('talents', 'passive2'),
         DUET_NAME: ('constellations', 'c2')}

DEFINITION = CharacterDefinition.for_character(VODYANITSA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'hydro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'hydro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'hydro', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'hydro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param5', 'hydro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param7', 'hydro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'hydro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'hydro', 'attack', 'plunge'),
    'skill_initial': DamageComponent('combat2', 'param1', 'hydro', 'hp', 'skill'),
    # 唤春角笛的附着量与 ICD 未查到（gcsim 未实现该角色），使用默认值：1U、标准 ICD（2.5 秒/3 次）、独立计数。
    'horn_tick': DamageComponent('combat2', 'param4', 'hydro', 'hp', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'hydro', 'hp', 'burst'),
}, extra_parameters={
    'heal_flat': ('combat2', 'param5'),
    'heal_percent': ('combat2', 'param6'),
})

talent_level = DEFINITION.talent_level

# 业务代码只引用语义名，上游 param 位置集中维护。
PARAMETERS = {
    'song_duration': ('combat2', 'param2'),
    'horn_interval': ('combat2', 'param3'),
    'healing_interval': ('combat2', 'param7'),
    'water_ice_shred': ('combat2', 'param8'),
    'water_ice_shred_duration': ('combat2', 'param9'),
    'song_burst_bonus': ('combat3', 'param2')
}

def parameter(name: str, level: int) -> float:
    combat, upstream_name = PARAMETERS[name]
    return DEFINITION.parameter(combat, upstream_name, level)


# 角色机制目录：条件、效果与对应业务实现。


MECHANISMS = (
    {
        'id': 'character:vodyanitsa.song_burst',
        'name': '遥久之歌爆发强化',
        'phase': 'before_hit',
        'condition': '遥久之歌生效期间自身元素爆发命中',
        'effect': '添加元素爆发伤害加成',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:apply_song_burst_bonus',
    },
    {
        'id': 'character:vodyanitsa.song_charge',
        'name': '领唱与重唱',
        'phase': 'before_hit',
        'condition': '突破四，有次数且伤害类型、前后台位置与风旋形态适用',
        'effect': '消耗一次，按超出生命值阈值的部分追加基础伤害',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:consume',
    },
    {
        'id': 'character:vodyanitsa.c1_spotlight',
        'name': '聚光灯下的水华',
        'phase': 'after_healing',
        'condition': '一命，遥久之歌治疗完成治疗',
        'effect': '赋予全队基于施放者生命上限的攻击力加成',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:grant_spotlight_attack',
    },
    {
        'id': 'character:vodyanitsa.c4_hp_layer',
        'name': '四命生命上限层数',
        'phase': 'after_healing',
        'condition': '四命，治疗前目标生命值比例不低于四成',
        'effect': '新增一层生命上限加成，满三层时替换最早一层',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:grant_healing_hp_layer',
    },
    {
        'id': 'character:vodyanitsa.vortex_create',
        'name': '流荡风旋生成',
        'phase': 'on_event',
        'condition': '遥久之歌与突破一生效，收到符合条件的星辉风旋或星扩散事件',
        'effect': '生成风旋并施加风元素抗性降低',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:create_vortex',
    },
    {
        'id': 'character:vodyanitsa.c4_low_health_heal',
        'name': '四命低血量治疗',
        'phase': 'healing',
        'condition': '治疗前目标生命值低于四成',
        'effect': '本次治疗量提高百分之五十',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:apply_low_health_healing',
    },
    {
        'id': 'character:vodyanitsa.c2_duet',
        'name': '黑与白的双音',
        'phase': 'after_hit',
        'condition': '二命唤春角笛命中',
        'effect': '刷新五秒双音增益',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:resolve_hit_triggers',
    },
    {
        'id': 'character:vodyanitsa.c6_song',
        'name': '永不落幕的盛歌',
        'phase': 'buffs',
        'condition': '六命且遥久之歌生效',
        'effect': '提供水冰元素伤害加成',
        'implementation': 'gi_simulator.skills.vodyanitsa.buffs:eternal_song_bonus',
    },
    {
        'id': 'character:vodyanitsa.resistance_shred',
        'name': '唤春角笛与风旋减抗',
        'phase': 'buffs',
        'condition': '唤春角笛命中或流荡风旋生成或引爆',
        'effect': '施加对应水冰或风元素抗性降低',
        'implementation': 'gi_simulator.skills.vodyanitsa.buffs:elemental_shred',
    },
    {
        'id': 'character:vodyanitsa.song_start',
        'name': '遥久之歌开启',
        'phase': 'action',
        'condition': '施放元素战技',
        'effect': '安排唤春角笛与遥久之歌治疗，二命延长九秒',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:start_eternal_song',
    },
    {
        'id': 'character:vodyanitsa.song_charge_grant',
        'name': '领唱重唱备歌',
        'phase': 'action',
        'condition': '突破四施放元素战技',
        'effect': '获得前台领唱与后台重唱次数，各自独立消耗',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:start_eternal_song',
    },
    {
        'id': 'character:vodyanitsa.vortex_detonate',
        'name': '流荡风旋引爆',
        'phase': 'on_event',
        'condition': '存在流荡风旋且调用方确认引爆',
        'effect': '风旋进入余辉并刷新风元素抗性降低',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:detonate_vortex',
    },
    {
        'id': 'character:vodyanitsa.radiance_extension',
        'name': '辉映延长',
        'phase': 'on_event',
        'condition': '突破一且遥久之歌生效，收到进入辉映事件',
        'effect': '延长事件来源角色的辉映四秒',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:extend_radiance',
    },
    {
        'id': 'character:vodyanitsa.stellar_modifier',
        'name': '星扩散强化',
        'phase': 'prepare_reaction_damage / on_event',
        'condition': '自动星扩散伤害或旧外部报告，按前后台、风旋与命座状态判断',
        'effect': '领唱重唱附加基础伤害，二命增加暴伤，六命增加擢升',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:stellar_modifier',
    },
    {
        'id': 'character:vodyanitsa.window_expire',
        'name': '沃雅妮莎效果到期',
        'phase': 'expiry',
        'condition': '调用方确认指定窗口或独立生命层数到期',
        'effect': '清除对应状态或减抗，领唱重唱按独立期限保留',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:expire_vodyanitsa',
    },
    {
        'id': 'character:vodyanitsa.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.vodyanitsa.definition:talent_level',
    },
)

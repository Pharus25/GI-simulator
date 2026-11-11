"""角色身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import VODYANITSA

CHARACTER_ID = VODYANITSA.character_id

LINKED_TALENT_IDS = ('N11400001', 'N11400002')

DESCRIPTION_HASHES = {
    'talents': '06d7d57ac68dc5c8a5e96cb0fb77a9c52ce0cf73ed2ab062a7f4d1971fd142ff',
    'constellations': '1d3044a6cd3aeefe158a7b86da2d4d852490f77f4569d18eaa5fa1993f0384f1',
}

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
        'name': '领唱与合唱',
        'phase': 'before_hit',
        'condition': '突破四，有次数且伤害类型、前后台位置与漩涡形态适用',
        'effect': '消耗一次，按超出生命值阈值的部分追加基础伤害',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:consume',
    },
    {
        'id': 'character:vodyanitsa.c1_spotlight',
        'name': '聚光灯下的水华',
        'phase': 'after_healing',
        'condition': '一命，疗愈之水完成治疗',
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
        'name': '流转漩涡生成',
        'phase': 'on_event',
        'condition': '遥久之歌与突破一生效，收到符合条件的星芒或星扩散事件',
        'effect': '生成漩涡并施加风元素抗性降低',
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
        'condition': '二命谐律号角命中',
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
        'name': '谐律与漩涡减抗',
        'phase': 'buffs',
        'condition': '号角命中或流转漩涡生成或引爆',
        'effect': '施加对应水冰或风元素抗性降低',
        'implementation': 'gi_simulator.skills.vodyanitsa.buffs:elemental_shred',
    },
    {
        'id': 'character:vodyanitsa.song_start',
        'name': '遥久之歌开启',
        'phase': 'action',
        'condition': '施放元素战技',
        'effect': '安排谐律号角与疗愈之水，二命延长九秒',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:start_eternal_song',
    },
    {
        'id': 'character:vodyanitsa.song_charge_grant',
        'name': '领唱合唱备歌',
        'phase': 'action',
        'condition': '突破四施放元素战技',
        'effect': '获得前台领唱与后台合唱次数，各自独立消耗',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:start_eternal_song',
    },
    {
        'id': 'character:vodyanitsa.vortex_detonate',
        'name': '流转漩涡引爆',
        'phase': 'on_event',
        'condition': '存在流转漩涡且调用方确认引爆',
        'effect': '漩涡进入余辉并刷新风元素抗性降低',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:detonate_vortex',
    },
    {
        'id': 'character:vodyanitsa.radiance_extension',
        'name': '辉耀延长',
        'phase': 'on_event',
        'condition': '突破一且遥久之歌生效，收到进入辉耀事件',
        'effect': '延长事件来源角色的辉耀四秒',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:extend_radiance',
    },
    {
        'id': 'character:vodyanitsa.stellar_modifier',
        'name': '星扩散强化',
        'phase': 'on_event',
        'condition': '星扩散伤害事件，按前后台、漩涡与命座状态判断',
        'effect': '领唱合唱附加基础伤害，二命增加暴伤，六命增加擢升',
        'implementation': 'gi_simulator.skills.vodyanitsa.mechanics:describe_stellar_damage',
    },
    {
        'id': 'character:vodyanitsa.window_expire',
        'name': '沃雅妮莎效果到期',
        'phase': 'expiry',
        'condition': '调用方确认指定窗口或独立生命层数到期',
        'effect': '清除对应状态或减抗，领唱合唱按独立期限保留',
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

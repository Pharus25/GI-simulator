"""珊瑚宫心海：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import SANGONOMIYAKOKOMI

CHARACTER_ID = SANGONOMIYAKOKOMI.character_id
CONSTELLATION_RECORD_ID = 5401
ENERGY_MAX = 70

DEFINITION = CharacterDefinition.for_character(SANGONOMIYAKOKOMI, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'hydro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'hydro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'hydro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param4', 'hydro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param6', 'hydro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'hydro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'hydro', 'attack', 'plunge'),
    'jellyfish': DamageComponent('combat2', 'param3', 'hydro', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'hydro', 'hp', 'burst'),
    # 一命：普攻最后一击额外的游鱼，生命值上限 30%，不视为普通攻击伤害。
    'c1_fish': DamageComponent(None, None, 'hydro', 'hp', None, fixed_multiplier=30, name='决水于溪'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'jellyfish_heal_percent': ('combat2', 'param1'),
    'jellyfish_heal_flat': ('combat2', 'param2'),
    'jellyfish_duration': ('combat2', 'param4'),
    'skill_cooldown': ('combat2', 'param5'),
    'burst_heal_percent': ('combat3', 'param2'),
    'burst_heal_flat': ('combat3', 'param3'),
    'burst_normal_bonus': ('combat3', 'param4'),
    'burst_charged_bonus': ('combat3', 'param5'),
    'burst_duration': ('combat3', 'param6'),
    'burst_cooldown': ('combat3', 'param7'),
    'burst_energy': ('combat3', 'param8'),
    'burst_jellyfish_bonus': ('combat3', 'param9'),
})

talent_level = DEFINITION.talent_level

# 日志与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '海月之誓'  # combat2
BURST_NAME = '海人化羽'  # combat3
A1_NAME = '匣中玉栉'  # passive1
A4_NAME = '真珠御呗'  # passive2
PASSIVE_NAME = '庙算无遗'  # passive4
C1_NAME = '决水于溪'
C2_NAME = '波起云海'
C4_NAME = '月摄千川'
C6_NAME = '珊瑚一心'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME, 'passive2': A4_NAME,
                'passive4': PASSIVE_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
JELLYFISH_NAME = '化海月'
GARMENT_NAME = '仪来羽衣'
TERMS = {JELLYFISH_NAME: ('talents', 'combat2'), GARMENT_NAME: ('talents', 'combat3')}

# 天赋与命座描述中的数值（百分点或秒）；业务代码只引用这些名称。
PASSIVE_HEALING_BONUS = 25
PASSIVE_CRIT_RATE = -100
A4_HEALING_BONUS_RATIO = 15
C1_RATIO = 30
C2_THRESHOLD = 50
C2_JELLYFISH_BONUS = 4.5
C2_GARMENT_BONUS = 0.6
C4_ENERGY = 0.8
C4_ICD = 0.2
C6_THRESHOLD = 80
C6_HYDRO_BONUS = 40
C6_DURATION = 4

# 按帧战斗（gcsim）：化海月首跳在战技第 24 帧，第二跳再过 126 帧、之后每 120 帧，
# 存在 12 秒后再多 31 帧（共 7 跳）；突破一在爆发第 46 帧把剩余时间重置为 12 秒（多 1 帧）。
JELLYFISH_EXTRA_FRAMES = 31
A1_REFRESH_DELAY = 46
A1_EXTRA_FRAMES = 1

MECHANISMS = (
    {
        'id': 'character:sangonomiyakokomi.passive',
        'name': PASSIVE_NAME,
        'phase': 'buffs',
        'condition': '常驻',
        'effect': '治疗加成提高百分之二十五，暴击率降低百分之一百',
        'implementation': 'gi_simulator.skills.kokomi.mechanics:collect_buffs',
    },
    {
        'id': 'character:sangonomiyakokomi.jellyfish',
        'name': JELLYFISH_NAME,
        'phase': 'action',
        'condition': '施放海月之誓',
        'effect': '召唤化海月：立即并周期性地造成水元素伤害、治疗当前场上角色（持续效果锁定召唤时的面板）；重新施放替换旧的化海月',
        'implementation': 'gi_simulator.skills.kokomi.mechanics:summon_jellyfish',
    },
    {
        'id': 'character:sangonomiyakokomi.garment',
        'name': GARMENT_NAME,
        'phase': 'action',
        'condition': '施放海人化羽',
        'effect': '造成基于生命值上限的水元素伤害，并进入十秒仪来羽衣；退场时解除',
        'implementation': 'gi_simulator.skills.kokomi.mechanics:start_garment',
    },
    {
        'id': 'character:sangonomiyakokomi.garment_damage',
        'name': f'{GARMENT_NAME}·伤害提升',
        'phase': 'before_hit',
        'condition': '仪来羽衣期间，珊瑚宫心海的普通攻击、重击或化海月伤害',
        'effect': '按爆发等级追加生命值上限比例的基础伤害',
        'implementation': 'gi_simulator.skills.kokomi.mechanics:apply_garment_damage',
    },
    {
        'id': 'character:sangonomiyakokomi.garment_heal',
        'name': f'{GARMENT_NAME}·命中治疗',
        'phase': 'after_hit',
        'condition': '仪来羽衣期间，普通攻击或重击命中敌人（每次动作一次）',
        'effect': '治疗全队，回复量基于珊瑚宫心海的生命值上限',
        'implementation': 'gi_simulator.skills.kokomi.mechanics:garment_heal',
    },
    {
        'id': 'character:sangonomiyakokomi.a1',
        'name': A1_NAME,
        'phase': 'action',
        'condition': '突破一，施放海人化羽时自己的化海月仍在场',
        'effect': '重置化海月的存在时间',
        'implementation': 'gi_simulator.skills.kokomi.mechanics:refresh_jellyfish',
    },
    {
        'id': 'character:sangonomiyakokomi.a4',
        'name': A4_NAME,
        'phase': 'before_hit',
        'condition': '突破四，仪来羽衣期间的普通攻击与重击',
        'effect': '追加相当于治疗加成百分之十五的生命值上限比例基础伤害',
        'implementation': 'gi_simulator.skills.kokomi.mechanics:apply_garment_damage',
    },
    {
        'id': 'character:sangonomiyakokomi.c1',
        'name': C1_NAME,
        'phase': 'action',
        'condition': '一命，仪来羽衣期间的普通攻击第三段',
        'effect': '额外一只游鱼造成生命值上限百分之三十的水元素伤害（不视为普通攻击）',
        'implementation': 'gi_simulator.skills.kokomi.mechanics:build_effects',
    },
    {
        'id': 'character:sangonomiyakokomi.c2',
        'name': C2_NAME,
        'phase': 'modify_healing',
        'condition': '二命，化海月或仪来羽衣治疗生命值不高于百分之五十的角色',
        'effect': '回复量追加生命值上限的百分之四点五（化海月）或百分之零点六（仪来羽衣）',
        'implementation': 'gi_simulator.skills.kokomi.mechanics:apply_c2',
    },
    {
        'id': 'character:sangonomiyakokomi.c4',
        'name': C4_NAME,
        'phase': 'battle',
        'condition': '四命，按帧战斗中仪来羽衣期间普通攻击命中',
        'effect': '恢复零点八点元素能量，每零点二秒至多一次（不模拟攻击速度提升）',
        'implementation': 'gi_simulator.skills.kokomi.battle:resolved',
    },
    {
        'id': 'character:sangonomiyakokomi.c6',
        'name': C6_NAME,
        'phase': 'after_healing',
        'condition': '六命，仪来羽衣的命中治疗后有生命值不低于百分之八十的角色',
        'effect': '珊瑚宫心海获得百分之四十水元素伤害加成，持续四秒',
        'implementation': 'gi_simulator.skills.kokomi.mechanics:apply_c6',
    },
    {
        'id': 'character:sangonomiyakokomi.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.kokomi.definition:talent_level',
    },
)

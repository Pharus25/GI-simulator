"""托马：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import THOMA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = THOMA.character_id

DEFINITION = CharacterDefinition.for_character(
    THOMA,
    {
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'charged_attack': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'skill_damage': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill'),
        'burst_damage': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
        'fiery_collapse': DamageComponent('combat3', 'param2', 'pyro', 'attack', 'burst'),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        'skill_shield_hp': ('combat2', 'param2'),
        'skill_shield_flat': ('combat2', 'param3'),
        'skill_shield_duration': ('combat2', 'param4'),
        'shield_cap_hp': ('combat2', 'param5'),
        'shield_cap_flat': ('combat2', 'param6'),
        'skill_cooldown': ('combat2', 'param7'),
        'burst_shield_hp': ('combat3', 'param3'),
        'burst_shield_flat': ('combat3', 'param4'),
        'burst_shield_duration': ('combat3', 'param5'),
        'collapse_interval': ('combat3', 'param6'),
        'burst_duration': ('combat3', 'param7'),
        'burst_cooldown': ('combat3', 'param8'),
        'burst_energy': ('combat3', 'param9'),
    },
)

TALENT_NAMES = {'combat1': '迅破枪势', 'combat2': '烈烧佑命之侍护', 'combat3': '真红炽火之大铠'}
CONSTELLATION_NAMES = {
    'c1': '同袍的义理',
    'c2': '僚佐的才巧',
    'c3': '御敌的执定',
    'c4': '用臣的久计',
    'c5': '野火的豪烈',
    'c6': '炽烧的至心',
}
TERMS = {
    '烈烧佑命护盾': ('talents', 'combat2'),
    '炽火大铠': ('talents', 'combat3'),
    '炽火崩破': ('talents', 'combat3'),
}

SHIELD_NAME = '烈烧佑命护盾'
BURST_STATE_NAME = '炽火大铠'
COLLAPSE_NAME = '炽火崩破'
A1_NAME = '甲衣交叠'
A4_NAME = '烈火攻燔'
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

A1_SHIELD_STRENGTH_PER_STACK = 5.0
A1_MAX_STACKS = 5
A1_DURATION_SECONDS = 6.0
A1_DURATION_FRAMES = 360
A1_ICD_FRAMES = 18  # 0.3s * 60
A4_HP_BONUS = 0.022
C1_CD_REDUCTION_SECONDS = 3.0
C1_COOLDOWN_FRAMES = 1200  # 20s * 60
C2_EXTRA_DURATION_SECONDS = 3.0
C4_ENERGY_RESTORE = 15.0
C6_DAMAGE_BONUS = 15.0
C6_DURATION_SECONDS = 6.0

COLLAPSE_GATE_FRAMES = 60
SKILL_SELF_AURA_FRAMES = 30
PARTICLE_ICD_FRAMES = 18
PARTICLE_CHANCE_4 = 0.5  # gcsim: 50% 3 微粒 / 50% 4 微粒

MECHANISMS = (
    {
        'id': 'character:thoma.skill_shield',
        'name': SHIELD_NAME,
        'phase': 'action / battle',
        'condition': '施放元素战技「烈烧佑命之侍护」或触发「炽火崩破」时',
        'effect': '按托马生命值上限唤出火元素护盾（对火伤 250% 吸收），剩余吸收量叠加并刷新 8 秒持续时间，不超过上限',
        'implementation': 'gi_simulator.skills.thoma.mechanics:grant_shield',
    },
    {
        'id': 'character:thoma.burst',
        'name': BURST_STATE_NAME,
        'phase': 'action / battle',
        'condition': '施放元素爆发「真红炽火之大铠」后处于炽火大铠期间（15 秒，二命 18 秒）',
        'effect': '当前场上角色普通攻击命中/起手时每 1 秒至多触发一次「炽火崩破」火元素范围伤害并唤出护盾',
        'implementation': 'gi_simulator.skills.thoma.battle:prepare_inputs',
    },
    {
        'id': 'character:thoma.a1',
        'name': A1_NAME,
        'phase': 'buffs / battle',
        'condition': '突破一：当前场上自己的角色获取或刷新烈烧佑命护盾（0.3 秒冷却，切人重置）',
        'effect': '护盾强效提升 5%，持续 6 秒，至多叠加 5 层（25%）',
        'implementation': 'gi_simulator.skills.thoma.mechanics:collect_buffs',
    },
    {
        'id': 'character:thoma.a4',
        'name': A4_NAME,
        'phase': 'before_hit',
        'condition': '突破四：炽火崩破造成伤害时',
        'effect': '炽火崩破伤害提高，提高值相当于托马生命值上限的 2.2%',
        'implementation': 'gi_simulator.skills.thoma.mechanics:apply_hit_modifiers',
    },
    {
        'id': 'character:thoma.c1',
        'name': C1_NAME,
        'phase': 'shield_damaged',
        'condition': '一命：处于托马烈烧佑命护盾庇护下的其他角色受到攻击时（20 秒冷却）',
        'effect': '烈烧佑命之侍护与真红炽火之大铠冷却时间各减少 3 秒',
        'implementation': 'gi_simulator.skills.thoma.battle:shield_damaged',
    },
    {
        'id': 'character:thoma.c2',
        'name': C2_NAME,
        'phase': 'action',
        'condition': '二命：施放真红炽火之大铠时',
        'effect': '炽火大铠持续时间延长 3 秒',
        'implementation': 'gi_simulator.skills.thoma.mechanics:burst_duration',
    },
    {
        'id': 'character:thoma.c4',
        'name': C4_NAME,
        'phase': 'action',
        'condition': '四命：施放真红炽火之大铠后',
        'effect': '为托马恢复 15 点元素能量',
        'implementation': 'gi_simulator.skills.thoma.mechanics:build_effects',
    },
    {
        'id': 'character:thoma.c6',
        'name': C6_NAME,
        'phase': 'action / battle',
        'snapshot': 'live',
        'condition': '六命：获取或刷新烈烧佑命护盾时',
        'effect': '队伍中所有角色的普通攻击、重击与下落攻击伤害提升 15%，持续 6 秒',
        'implementation': 'gi_simulator.skills.thoma.mechanics:grant_shield',
    },
)

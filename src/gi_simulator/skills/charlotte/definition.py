"""夏洛蒂：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import CHARLOTTE
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = CHARLOTTE.character_id

TALENT_NAMES = {
    'combat1': '冷色摄影律',
    'combat2': '取景·冰点构图法',
    'combat3': '定格·全方位确证',
    'passive1': '冲击力瞬间',
    'passive2': '多样性调查',
}
CONSTELLATION_NAMES = {
    'c1': '以核实为约束',
    'c2': '以求真为职守',
    'c3': '以独立为先决',
    'c4': '以督促为责任',
    'c5': '以良知为原则',
    'c6': '以有趣相关为要义',
}
TERMS = {
    '灵息之刺': ('talents', 'combat1'),
    '瞬时剪影': ('talents', 'combat2'),
    '聚焦印象': ('talents', 'combat2'),
    '临事场域': ('talents', 'combat3'),
    '核实': ('constellations', 'c1'),
}

A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

FONTAINE_ASSOC = 'ASSOC_FONTAINE'

SKILL_MAX_HOLD_FRAMES = 809
SKILL_PRESS_HITMARK = 31
SKILL_HOLD_BASE_HITMARK = 111
SKILL_PRESS_PARTICLES = 3
SKILL_HOLD_PARTICLES = 5
SKILL_PARAMS = frozenset(('hold', 'targets'))

CHARGE_WINDUP = {'normal': 14, 'skill': 8, 'burst': 3}
ARKHE_DELAY_FRAMES = 30
BURST_TICK_FRAMES = (95, 119, 143, 166, 179, 203, 226, 249)

A4_BONUS_PER_MEMBER = 5.0
A4_MAX_MEMBERS = 3

C1_HEAL_PERCENT = 80.0
C1_DURATION = 6.0
C1_INTERVAL = 2.0

C2_ATK_PERCENT = 10.0
C2_MAX_STACKS = 3
C2_DURATION = 12.0

C4_DAMAGE_BONUS = 10.0
C4_ENERGY = 2.0
C4_MAX_ENERGY_TRIGGERS = 5
C4_WINDOW_SECONDS = 20.0

C6_DAMAGE_MULTIPLIER = 180.0
C6_HEAL_PERCENT = 42.0
C6_COOLDOWN_SECONDS = 6.0
C6_DELAY_FRAMES = 14

DEFINITION = CharacterDefinition.for_character(
    CHARLOTTE,
    {
        'normal_attack_1': DamageComponent('combat1', 'param1', 'cryo', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'cryo', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'cryo', 'attack', 'normal'),
        'charged_attack': DamageComponent('combat1', 'param4', 'cryo', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param6', 'cryo', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param7', 'cryo', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param8', 'cryo', 'attack', 'plunge'),
        'spiritbreath_thorn': DamageComponent('combat1', 'param9', 'cryo', 'attack', 'charged'),
        'skill_press': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill'),
        'skill_hold': DamageComponent('combat2', 'param2', 'cryo', 'attack', 'skill'),
        'snappy_silhouette': DamageComponent('combat2', 'param3', 'cryo', 'attack', 'skill'),
        'focused_impression': DamageComponent('combat2', 'param6', 'cryo', 'attack', 'skill'),
        'burst': DamageComponent('combat3', 'param3', 'cryo', 'attack', 'burst'),
        'kamera_damage': DamageComponent('combat3', 'param6', 'cryo', 'attack', 'burst'),
        'c6_coordinated': DamageComponent(
            None,
            None,
            'cryo',
            'attack',
            'burst',
            fixed_multiplier=C6_DAMAGE_MULTIPLIER,
            name=f'{C6_NAME} · 协同攻击',
        ),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        'charged_stamina': ('combat1', 'param5'),
        'spiritbreath_interval': ('combat1', 'param10'),
        'snappy_interval': ('combat2', 'param4'),
        'snappy_duration': ('combat2', 'param5'),
        'focused_interval': ('combat2', 'param7'),
        'focused_duration': ('combat2', 'param8'),
        'skill_press_cooldown': ('combat2', 'param9'),
        'skill_hold_cooldown': ('combat2', 'param10'),
        'burst_heal_percent': ('combat3', 'param1'),
        'burst_heal_flat': ('combat3', 'param2'),
        'kamera_heal_percent': ('combat3', 'param4'),
        'kamera_heal_flat': ('combat3', 'param5'),
        'burst_duration': ('combat3', 'param7'),
        'burst_cooldown': ('combat3', 'param8'),
        'burst_energy': ('combat3', 'param9'),
    },
)

MECHANISMS = (
    {
        'id': 'character:charlotte.spiritbreath_thorn',
        'name': '始基力：芒性 · 灵息之刺',
        'phase': 'battle',
        'condition': '重击命中后 30 帧，且距上次灵息之刺不少于 6 秒',
        'effect': '降下灵息之刺造成具有芒性的冰元素范围伤害（视为重击伤害，0 元素量）',
        'implementation': 'gi_simulator.skills.charlotte.battle:battle_adapter',
    },
    {
        'id': 'character:charlotte.skill_mark',
        'name': '取景·冰点构图法',
        'phase': 'action / battle',
        'condition': '点按（瞬时剪影，6 秒，4 次）或最大画幅长按（聚焦印象，12 秒，8 次）命中敌人',
        'effect': '施加互斥印记并每 1.5 秒造成冰元素战技伤害（每次跳伤时读取面板）；重新施加替换旧印记并重置计时',
        'implementation': 'gi_simulator.skills.charlotte.mechanics:apply_mark_after_hit',
    },
    {
        'id': 'character:charlotte.burst_kamera',
        'name': '定格·全方位确证',
        'phase': 'action / battle',
        'condition': '施放元素爆发，第 0 帧锁定面板',
        'effect': '第 53 帧造成 2U 冰元素伤害并治疗全队，之后 8 次（95～249 帧）造成冰元素伤害并治疗场上角色；伤害与治疗均使用施放时面板',
        'implementation': 'gi_simulator.skills.charlotte.mechanics:build_effects',
    },
    {
        'id': 'character:charlotte.a1',
        'name': TALENT_NAMES['passive1'],
        'phase': 'not_simulated',
        'condition': '突破等级 >= 1，带有「聚焦印象」的敌人被击败时',
        'effect': '减少战技冷却 2 秒（每 12 秒至多 4 次）；单目标模型不模拟敌人被击败',
        'implementation': 'gi_simulator.skills.charlotte.mechanics:build_effects',
    },
    {
        'id': 'character:charlotte.a4',
        'name': TALENT_NAMES['passive2'],
        'phase': 'buffs',
        'condition': '突破等级 >= 4，按队伍中除夏洛蒂外的枫丹与非枫丹角色数分别计算',
        'effect': '每位其他枫丹角色提供 5% 治疗加成，每位非枫丹角色提供 5% 冰元素伤害加成（各自至多 15%）',
        'implementation': 'gi_simulator.skills.charlotte.hooks:collect_buffs',
    },
    {
        'id': 'character:charlotte.c1',
        'name': C1_NAME,
        'phase': 'battle / after_healing',
        'condition': '1 命，定格·全方位确证（含 6 命协同治疗）对角色进行治疗，且目标当前没有「核实」印记',
        'effect': '施加 6 秒「核实」印记，立即并在第 2/4/6 秒为目标恢复夏洛蒂当前攻击力 80% 的生命值',
        'implementation': 'gi_simulator.skills.charlotte.battle:battle_adapter',
    },
    {
        'id': 'character:charlotte.c2',
        'name': C2_NAME,
        'phase': 'after_hit',
        'condition': '2 命，取景·冰点构图法（点按或长按）命中 1/2/3+ 名敌人',
        'effect': '夏洛蒂攻击力提升 10%/20%/30%，持续 12 秒',
        'implementation': 'gi_simulator.skills.charlotte.hooks:after_hit',
    },
    {
        'id': 'character:charlotte.c4',
        'name': C4_NAME,
        'phase': 'before_hit / after_hit',
        'condition': '4 命，定格·全方位确证命中附有「瞬时剪影」或「聚焦印象」的敌人',
        'effect': '该次伤害提升 10%（按本地描述不受 5 次限制），并为夏洛蒂恢复 2 点能量（20 秒内至多 5 次）',
        'implementation': 'gi_simulator.skills.charlotte.hooks:before_hit',
    },
    {
        'id': 'character:charlotte.c6',
        'name': C6_NAME,
        'phase': 'battle',
        'condition': '6 命，当前场上角色的普攻/重击命中附有「聚焦印象」的敌人，6 秒至多一次',
        'effect': '14 帧后协同造成 180% 攻击力冰元素伤害并治疗场上角色 42% 攻击力（视为元素爆发伤害与治疗，可触发 1 命）',
        'implementation': 'gi_simulator.skills.charlotte.battle:battle_adapter',
    },
)

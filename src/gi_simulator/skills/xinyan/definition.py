"""辛焱：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import XINYAN
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = XINYAN.character_id

DEFINITION = CharacterDefinition.for_character(
    XINYAN,
    {
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'charged_attack': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
        'charged_attack_final': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
        'skill_swing': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill'),
        'skill_dot': DamageComponent('combat2', 'param8', 'pyro', 'attack', 'skill'),
        'burst_initial': DamageComponent('combat3', 'param1', 'none', 'attack', 'burst'),
        'burst_dot': DamageComponent('combat3', 'param2', 'pyro', 'attack', 'burst'),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        'shield_1_def_ratio': ('combat2', 'param2'),
        'shield_1_flat': ('combat2', 'param3'),
        'shield_2_def_ratio': ('combat2', 'param4'),
        'shield_2_flat': ('combat2', 'param5'),
        'shield_3_def_ratio': ('combat2', 'param6'),
        'shield_3_flat': ('combat2', 'param7'),
        'shield_duration': ('combat2', 'param9'),
        'skill_cooldown': ('combat2', 'param10'),
        'burst_cooldown': ('combat3', 'param3'),
        'burst_energy': ('combat3', 'param4'),
        'burst_duration': ('combat3', 'param5'),
    },
)

TALENT_NAMES = {
    'combat1': '炎舞',
    'combat2': '热情拂扫',
    'combat3': '叛逆刮弦',
    'passive1': '「没听众也要演奏…」',
    'passive2': '「…这才是摇滚！」',
}
CONSTELLATION_NAMES = {
    'c1': '绝命的加速',
    'c2': '开场即兴段',
    'c4': '节奏的传染',
    'c6': '地狱里摇摆',
}
TERMS = {}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

SHIELD_KEY = 'xinyan.skill'
SKILL_PARAMS = frozenset({'hits'})

# 帧数、产球与附着参数（参考 gcsim internal/characters/xinyan/）
SKILL_HITMARK = 15
SKILL_SHIELD_START_FRAME = 28
SKILL_PARTICLES = 4
SKILL_PARTICLE_ICD_FRAMES = 12
SKILL_DOT_FIRST_FRAME = 120
SKILL_DOT_INTERVAL_FRAMES = 120
SKILL_DOT_COUNT = 5
SKILL_SELF_AURA_FRAMES = 18  # 本地描述施放瞬间施加火附着，按短时附着 0.3s

BURST_INITIAL_HITMARK = 22
BURST_SHIELD_START_FRAME = 43
BURST_DOT_FIRST_FRAME = 57
BURST_DOT_INTERVAL_FRAMES = 17
BURST_DOT_COUNT = 7
C2_PULSE_HITMARKS = (65, 83)

A4_PHYSICAL_DMG_BONUS = 15.0
C1_ATK_SPD_BONUS = 0.12
C1_DURATION_SECONDS = 5.0
C2_CRIT_RATE_BONUS = 100.0
C4_PHYSICAL_SHRED = 15.0
C4_DURATION_SECONDS = 12.0
C6_DEF_TO_ATK_RATIO = 0.5

MECHANISMS = (
    {
        'id': 'character:xinyan.skill_shield',
        'name': SKILL_NAME,
        'phase': 'action / battle adapter',
        'condition': '施放热情拂扫，按命中敌人数决定护盾等级（默认单目标 hits=1；1破前 0/1/2/3+ 名对应 1/1/2/3 级）',
        'effect': '第 28 帧形成持续 12 秒的火元素护盾（对火元素伤害有 250% 吸收效果）；挥舞命中产 4 颗火元素微粒（0.2 秒 ICD）',
        'implementation': 'gi_simulator.skills.xinyan.mechanics:build_effects',
    },
    {
        'id': 'character:xinyan.skill_dot',
        'name': f'{SKILL_NAME} · 三级护盾持续伤害',
        'phase': 'periodic / battle adapter',
        'condition': '热情拂扫形成三级护盾·舞遍节拍且护盾仍存在',
        'effect': '每 2 秒对周围敌人造成一次无 ICD 的弱火元素战技伤害',
        'implementation': 'gi_simulator.skills.xinyan.mechanics:build_effects',
    },
    {
        'id': 'character:xinyan.burst_dot',
        'name': f'{BURST_NAME} · 火元素持续伤害',
        'phase': 'periodic / battle adapter',
        'condition': '施放叛逆刮弦后',
        'effect': '第 57 帧起每 17 帧造成一次火元素爆发伤害，共 7 次（共用默认 2.5s/3hit 附着冷却）',
        'implementation': 'gi_simulator.skills.xinyan.mechanics:build_effects',
    },
    {
        'id': 'character:xinyan.a1',
        'name': A1_NAME,
        'phase': 'action / battle adapter',
        'condition': '突破等级 >= 1',
        'effect': '热情拂扫二级护盾所需命中敌人数降为 1 名、三级护盾降为 2 名（单目标默认 hits=1 时形成二级护盾）',
        'implementation': 'gi_simulator.skills.xinyan.mechanics:resolve_shield_level',
    },
    {
        'id': 'character:xinyan.a4',
        'name': A4_NAME,
        'phase': 'buffs',
        'snapshot': 'live',
        'condition': '突破等级 >= 4 且当前场上角色处于热情拂扫护盾保护下',
        'effect': '造成的物理伤害提高 15%（按命中时实时读取）',
        'implementation': 'gi_simulator.skills.xinyan.mechanics:collect_buffs',
    },
    {
        'id': 'character:xinyan.a_passive',
        'name': '摇滚的食谱',
        'phase': 'none',
        'condition': '未模拟',
        'effect': '完美烹饪防御类食物的 2 倍产出概率属于生活天赋，不参与战斗模拟',
        'implementation': 'gi_simulator.skills.xinyan.mechanics:build_effects',
    },
    {
        'id': 'character:xinyan.c1',
        'name': C1_NAME,
        'phase': 'after_hit / battle adapter',
        'condition': '命座 >= 1，辛焱在前台造成暴击（每 5 秒至多触发一次）',
        'effect': '5 秒内普通攻击与重击的攻击速度提升 12%（引擎攻速仅缩放普通攻击状态内的后续普攻，重击暂不缩放）',
        'implementation': 'gi_simulator.skills.xinyan.mechanics:after_hit',
    },
    {
        'id': 'character:xinyan.c2',
        'name': C2_NAME,
        'phase': 'before_hit / battle adapter',
        'condition': '命座 >= 2，施放叛逆刮弦时',
        'effect': '叛逆刮弦物理伤害暴击率提升 100%，第 43 帧形成三级护盾并在第 65、83 帧额外触发 2 次三级护盾火伤脉冲',
        'implementation': 'gi_simulator.skills.xinyan.mechanics:before_hit',
    },
    {
        'id': 'character:xinyan.c3',
        'name': '摭分的指法',
        'phase': 'definition',
        'condition': '命座 >= 3',
        'effect': '热情拂扫技能等级提高 3 级',
        'implementation': 'gi_simulator.skills.xinyan.mechanics:build_effects',
    },
    {
        'id': 'character:xinyan.c4',
        'name': C4_NAME,
        'phase': 'after_hit',
        'condition': '命座 >= 4，热情拂扫挥舞伤害命中敌人',
        'effect': '敌人物理抗性降低 15%，持续 12 秒',
        'implementation': 'gi_simulator.skills.xinyan.mechanics:after_hit',
    },
    {
        'id': 'character:xinyan.c5',
        'name': '返场的高呼',
        'phase': 'definition',
        'condition': '命座 >= 5',
        'effect': '叛逆刮弦技能等级提高 3 级',
        'implementation': 'gi_simulator.skills.xinyan.mechanics:build_effects',
    },
    {
        'id': 'character:xinyan.c6',
        'name': C6_NAME,
        'phase': 'before_hit',
        'condition': '命座 >= 6，辛焱进行重击时',
        'effect': '基于当前防御力的 50% 获得固定攻击力加成（重击体力消耗降低 30% 不模拟）',
        'implementation': 'gi_simulator.skills.xinyan.mechanics:before_hit',
    },
)

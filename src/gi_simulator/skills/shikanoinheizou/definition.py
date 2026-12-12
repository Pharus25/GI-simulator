"""鹿野院平藏：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import SHIKANOINHEIZOU
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = SHIKANOINHEIZOU.character_id

DEFINITION = CharacterDefinition.for_character(
    SHIKANOINHEIZOU,
    {
        'normal_attack_1': DamageComponent('combat1', 'param1', 'anemo', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'anemo', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'anemo', 'attack', 'normal'),
        'normal_attack_4_hit_1': DamageComponent('combat1', 'param4', 'anemo', 'attack', 'normal'),
        'normal_attack_4_hit_2': DamageComponent('combat1', 'param5', 'anemo', 'attack', 'normal'),
        'normal_attack_4_hit_3': DamageComponent('combat1', 'param6', 'anemo', 'attack', 'normal'),
        'normal_attack_5': DamageComponent('combat1', 'param7', 'anemo', 'attack', 'normal'),
        'charged_attack': DamageComponent('combat1', 'param8', 'anemo', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param10', 'anemo', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param11', 'anemo', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param12', 'anemo', 'attack', 'plunge'),
        'skill': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
        'burst': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
        'windmuster_iris': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst'),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        'declension_bonus': ('combat2', 'param2'),
        'conviction_bonus': ('combat2', 'param3'),
        'skill_cooldown': ('combat2', 'param4'),
        'declension_duration': ('combat2', 'param5'),
        'burst_cooldown': ('combat3', 'param3'),
        'burst_energy': ('combat3', 'param4'),
    },
)

TALENT_NAMES = {'combat1': '不动流格斗术', 'combat2': '勠心拳', 'combat3': '聚风蹴'}
CONSTELLATION_NAMES = {
    'c1': '称名少年事件簿',
    'c2': '殊解诸因探案集',
    'c3': '暗文隐语谜题册',
    'c4': '虚言假说百物语',
    'c5': '禁室密所大图鉴',
    'c6': '奇想天开捕物帐',
}
TERMS = {
    '变格': ('talents', 'combat2'),
    '正论': ('talents', 'combat2'),
    '不动流·真空弹': ('talents', 'combat3'),
    '聚风真眼': ('talents', 'combat3'),
}

MAX_DECLENSION = 4
HOLD_STACK_INTERVAL_FRAMES = 45  # 长按蓄力每 0.75 秒（45 帧）获得 1 层变格（gcsim）
HOLD_FULL_PENALTY_FRAMES = 17  # 已满 4 层时再长按仍需额外 17 帧才挥出（gcsim）
SKILL_CD_START_FRAMES = 18
SKILL_HITMARK_FRAMES = 20
SKILL_END_FRAMES = {
    'normal': 19,
    'charged': 19,
    'skill': 19,
    'burst': 19,
    'dash': 10,
    'jump': 10,
    'swap': 10,
    'walk': 19,
}
SKILL_DURATION_OFFSET = 19
SKILL_PARTICLE_GATE_FRAMES = 12  # 0.2s（gcsim）

A1_ICD_FRAMES = 6  # 0.1s（本地描述）
A4_EM_BONUS = 80.0
A4_DURATION = 10.0

C1_ATK_SPD = 15.0
C1_DURATION = 5.0
C1_ICD = 10.0

C4_FIRST_ENERGY = 9.0
C4_EXTRA_ENERGY = 1.5
C4_MAX_ENERGY = 13.5

C6_CRIT_RATE_PER_STACK = 4.0
C6_CONVICTION_CRIT_DAMAGE = 32.0

IRIS_ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo')
IRIS_DELAY_FRAMES = 40  # gcsim QueueAttack(..., 0, 40)

SKILL_PARAMS = frozenset({'hold'})
SWIRL_REACTIONS = ('swirl', 'stellar_swirl')

MECHANISMS = (
    {
        'id': 'character:shikanoinheizou.normal_attacks',
        'name': '不动流格斗术',
        'phase': 'action',
        'condition': '施放普通攻击、重击或下落攻击',
        'effect': '造成五段七击风元素普攻、风元素重击或下落伤害；普攻共用标准附着冷却，重击与坠地冲击独立附着',
        'implementation': 'gi_simulator.skills.shikanoinheizou.mechanics:build_effects',
    },
    {
        'id': 'character:shikanoinheizou.skill_declension',
        'name': '勠心拳 · 变格与正论',
        'phase': 'before_hit',
        'condition': '施放点按或长按战技，消耗当前变格层数（至多 4 层）',
        'effect': '长按蓄力每 45 帧叠加 1 层变格；每层提升勠心拳倍率，4 层正论额外大幅提升倍率，命中后清零',
        'implementation': 'gi_simulator.skills.shikanoinheizou.mechanics:apply_skill_declension',
    },
    {
        'id': 'character:shikanoinheizou.skill_particles',
        'name': '勠心拳产球',
        'phase': 'after_hit',
        'condition': '勠心拳命中敌人（0.2 秒冷却）',
        'effect': '0/1 层产 2 个、2/3 层 50% 几率产 2 或 3 个、4 层产 3 个风元素微粒',
        'implementation': 'gi_simulator.skills.shikanoinheizou.battle:battle_adapter',
    },
    {
        'id': 'character:shikanoinheizou.burst_iris',
        'name': '聚风蹴 · 聚风真眼',
        'phase': 'after_hit',
        'condition': '不动流·真空弹命中后（扩散消耗之后，gcsim 同）敌人仍处于火、水、雷或冰元素附着',
        'effect': '施加对应元素的聚风真眼，40 帧后爆发造成对应元素范围伤害（单目标至多 1 次）',
        'implementation': 'gi_simulator.skills.shikanoinheizou.mechanics:resolve_hit_triggers',
    },
    {
        'id': 'character:shikanoinheizou.a1',
        'name': '反论稽古',
        'phase': 'on_event',
        'condition': '突破 1 以上，鹿野院平藏在场上触发扩散或星扩散反应（0.1 秒冷却）',
        'effect': '获得 1 层勠心拳的「变格」效果',
        'implementation': 'gi_simulator.skills.shikanoinheizou.mechanics:apply_swirl_a1',
    },
    {
        'id': 'character:shikanoinheizou.a4',
        'name': '因由勘破',
        'phase': 'after_hit',
        'condition': '突破 4 以上，勠心拳命中敌人',
        'effect': '队伍中除鹿野院平藏外所有角色元素精通提升 80 点，持续 10 秒',
        'implementation': 'gi_simulator.skills.shikanoinheizou.mechanics:resolve_hit_triggers',
    },
    {
        'id': 'character:shikanoinheizou.c1',
        'name': '称名少年事件簿',
        'phase': 'on_switch',
        'condition': '1 命以上，鹿野院平藏登场（10 秒冷却）',
        'effect': '5 秒内普通攻击速度提升 15%，并获得 1 层「变格」效果',
        'implementation': 'gi_simulator.skills.shikanoinheizou.battle:battle_adapter',
    },
    {
        'id': 'character:shikanoinheizou.c2',
        'name': '殊解诸因探案集',
        'phase': 'action',
        'condition': '2 命以上施放聚风蹴',
        'effect': '提升缉拿风穴牵引效果并延长至 1 秒（单目标下不模拟牵引与范围）',
        'implementation': 'gi_simulator.skills.shikanoinheizou.mechanics:build_effects',
    },
    {
        'id': 'character:shikanoinheizou.c3',
        'name': '暗文隐语谜题册',
        'phase': 'talent_level',
        'condition': '3 命以上',
        'effect': '勠心拳技能等级提高 3 级',
        'implementation': 'gi_simulator.skills.shikanoinheizou.mechanics:build_effects',
    },
    {
        'id': 'character:shikanoinheizou.c4',
        'name': '虚言假说百物语',
        'phase': 'after_hit',
        'condition': '4 命以上，聚风真眼爆发命中',
        'effect': '首次爆发恢复 9 点元素能量，后续每次额外恢复 1.5 点，单次爆发至多恢复 13.5 点',
        'implementation': 'gi_simulator.skills.shikanoinheizou.mechanics:resolve_hit_triggers',
    },
    {
        'id': 'character:shikanoinheizou.c5',
        'name': '禁室密所大图鉴',
        'phase': 'talent_level',
        'condition': '5 命以上',
        'effect': '聚风蹴技能等级提高 3 级',
        'implementation': 'gi_simulator.skills.shikanoinheizou.mechanics:build_effects',
    },
    {
        'id': 'character:shikanoinheizou.c6',
        'name': '奇想天开捕物帐',
        'phase': 'before_hit',
        'condition': '6 命以上施放勠心拳',
        'effect': '每层「变格」使本次勠心拳暴击率提升 4%；拥有「正论」时暴击伤害提升 32%',
        'implementation': 'gi_simulator.skills.shikanoinheizou.mechanics:apply_skill_declension',
    },
)

"""玛薇卡：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import MAVUIKA

CHARACTER_ID = MAVUIKA.character_id

DEFINITION = CharacterDefinition.for_character(MAVUIKA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill', nightsoul=True),
    'ring': DamageComponent('combat2', 'param2', 'pyro', 'attack', 'skill', nightsoul=True),
    # 驰轮车普通攻击属于元素战技描述，按战技等级取倍率（gcsim 按普通攻击等级取值，天赋同级时一致）。
    'bike_attack_1': DamageComponent('combat2', 'param4', 'pyro', 'attack', 'normal', nightsoul=True),
    'bike_attack_2': DamageComponent('combat2', 'param5', 'pyro', 'attack', 'normal', nightsoul=True),
    'bike_attack_3': DamageComponent('combat2', 'param6', 'pyro', 'attack', 'normal', nightsoul=True),
    'bike_attack_4': DamageComponent('combat2', 'param7', 'pyro', 'attack', 'normal', nightsoul=True),
    'bike_attack_5': DamageComponent('combat2', 'param8', 'pyro', 'attack', 'normal', nightsoul=True),
    # 驰轮车冲刺：无攻击类型（gcsim AttackTagNone），与驰轮车普攻、重击共用附着冷却。
    'bike_dash': DamageComponent('combat2', 'param9', 'pyro', 'attack', None, nightsoul=True),
    'bike_charged': DamageComponent('combat2', 'param10', 'pyro', 'attack', 'charged', nightsoul=True),
    'bike_charged_final': DamageComponent('combat2', 'param11', 'pyro', 'attack', 'charged', nightsoul=True),
    # 驰轮车坠地冲击：夜魂加持中的下落攻击（gcsim bikePlungeAttack，与驰轮车普攻共用附着冷却）。
    'bike_plunge': DamageComponent('combat2', 'param12', 'pyro', 'attack', 'plunge', nightsoul=True),
    'sunfell': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst', nightsoul=True),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'ring_interval': ('combat2', 'param3'),
    'nightsoul_max': ('combat2', 'param13'),
    'skill_cooldown': ('combat2', 'param14'),
    'crucible_duration': ('combat3', 'param2'),
    'sunfell_per_spirit': ('combat3', 'param3'),
    'bike_attack_per_spirit': ('combat3', 'param4'),
    'bike_charged_per_spirit': ('combat3', 'param5'),
    'burst_cooldown': ('combat3', 'param8'),
    'spirit_max': ('combat3', 'param9'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '称名之刻'
BURST_NAME = '燔天之时'
A1_NAME = '炎花献礼'
A4_NAME = '「基扬戈兹」'
TALENT_NAMES = {'combat1': '以火织命', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
CONSTELLATION_NAMES = {}
RING_NAME = '焚曜之环'
BIKE_NAME = '驰轮车'
CRUCIBLE_NAME = '死生之炉'
SPIRIT_NAME = '战意'
TERMS = {RING_NAME: ('talents', 'combat2'), BIKE_NAME: ('talents', 'combat2'), CRUCIBLE_NAME: ('talents', 'combat3'),
         SPIRIT_NAME: ('talents', 'combat3')}

SPIRIT_MAX = 200
BURST_THRESHOLD = 100  # 至少 50% 战意
SPIRIT_PER_NORMAL = 1.5
SPIRIT_INTERVAL = .1
BURST_NIGHTSOUL = 10
A1_ATTACK = 30
A1_DURATION = 10
A4_PER_SPIRIT = .2
A4_CAP = 40
A4_DURATION = 20
A4_STEPS = 20

# 按帧战斗（gcsim）：夜魂加持期间每 6 帧消耗 0.5 点夜魂值（驰轮车 0.9），驰轮车普攻每次命中再消耗 1 点，
# 焚曜之环每 120 帧攻击一次并消耗 3 点；死生之炉期间不消耗。耗尽时加持结束。战技第 16 帧命中（5 个微粒）。
# 元素爆发第 87 帧获得 10 点夜魂值，第 105 帧进入死生之炉（7 秒，退场结束），第 106 帧坠日斩命中；
# 「基扬戈兹」持续 20 秒，每秒降低 1/20。开场战意默认为上限 200（gcsim）。
DRAIN_INTERVAL = 6
RING_DRAIN, BIKE_DRAIN = .5, .9
BIKE_CHARGE_DRAIN = .2       # 驰轮车重击（含终结）期间每 6 帧额外消耗（gcsim）
BIKE_HIT_COST = 1
BIKE_DASH_COST = 10          # 驰轮车冲刺开始时消耗（gcsim）
RING_COST = 3
RING_INTERVAL_FRAMES = 120
BURST_NIGHTSOUL_FRAME = 87
CRUCIBLE_FRAME = 105
SUNFELL_FRAME = 106
PARTICLE_GATE_FRAMES = 30
PARTICLES = 5


MECHANISMS = (
    {'id': 'character:mavuika.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '点按（焚曜之环）或长按（驰轮车）', 'effect': '火元素伤害，夜魂值恢复至上限并进入夜魂加持',
     'implementation': 'gi_simulator.skills.mavuika.mechanics:build_effects'},
    {'id': 'character:mavuika.skill_recast', 'name': f'{SKILL_NAME}·再次施放', 'phase': 'action / battle',
     'condition': '夜魂加持中且战技处于冷却（skill_recast）；再次施放冷却 60 帧，长按战技第 24 帧、驰轮车中点按时也开始计算',
     'effect': '焚曜之环与驰轮车互相切换，不造成伤害、不恢复夜魂值；切回焚曜之环时重新计时',
     'implementation': 'gi_simulator.skills.mavuika.mechanics:build_effects'},
    {'id': 'character:mavuika.ring', 'name': RING_NAME, 'phase': 'battle',
     'condition': '焚曜之环形态的夜魂加持', 'effect': '每 2 秒造成一次火元素伤害并消耗 3 点夜魂值',
     'implementation': 'gi_simulator.skills.mavuika.mechanics:build_effects'},
    {'id': 'character:mavuika.bike', 'name': BIKE_NAME, 'phase': 'action',
     'condition': '驰轮车形态的夜魂加持', 'effect': '普通攻击转为驰轮车普攻（五段火元素伤害，每段消耗 1 点夜魂值）；退场时切回焚曜之环',
     'implementation': 'gi_simulator.skills.mavuika.mechanics:build_effects'},
    {'id': 'character:mavuika.bike_dash', 'name': f'{BIKE_NAME}冲刺', 'phase': 'action / battle',
     'condition': '驰轮车形态的夜魂加持中冲刺',
     'effect': '消耗 10 点夜魂值，冲刺路径上造成火元素伤害（默认第 6 帧命中）。可用 travel / collision / charge_cancel 参数',
     'implementation': 'gi_simulator.skills.mavuika.mechanics:build_effects'},
    {'id': 'character:mavuika.bike_charged', 'name': f'{BIKE_NAME}重击', 'phase': 'action / battle',
     'condition': '驰轮车形态的夜魂加持中重击',
     'effect': '转圈造成重击循环伤害（同一敌人至少间隔 42 帧），松开时终结；期间夜魂值消耗加快。可用 hold / final 参数续转或终结',
     'implementation': 'gi_simulator.skills.mavuika.flamestrider:segment'},
    {'id': 'character:mavuika.spirit', 'name': SPIRIT_NAME, 'phase': 'on_event / after_hit',
     'condition': '队伍消耗夜魂值；队伍普通攻击命中（0.1 秒一次）', 'effect': '消耗量转为战意；每次获得 1.5 点战意（上限 200）',
     'implementation': 'gi_simulator.skills.mavuika.mechanics:on_event'},
    {'id': 'character:mavuika.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '战意至少 100，消耗全部战意', 'effect': '坠日斩与死生之炉：按战意提高坠日斩与驰轮车普攻、重击伤害，期间不消耗夜魂值',
     'implementation': 'gi_simulator.skills.mavuika.mechanics:apply_hit_modifiers'},
    {'id': 'character:mavuika.a1', 'name': A1_NAME, 'phase': 'on_event',
     'condition': '突破一，队伍触发夜魂迸发', 'effect': '攻击力提升 30%，持续 10 秒',
     'implementation': 'gi_simulator.skills.mavuika.mechanics:on_event'},
    {'id': 'character:mavuika.a4', 'name': A4_NAME, 'phase': 'buffs',
     'condition': '突破四，施放燔天之时后 20 秒', 'effect': '当前场上角色伤害提升（每点战意 0.2%，至多 40%，逐秒降低）',
     'implementation': 'gi_simulator.skills.mavuika.mechanics:collect_buffs'},
    {'id': 'character:mavuika.expire', 'name': '玛薇卡状态到期', 'phase': 'expiry',
     'condition': '死生之炉、突破一、普攻战意限频结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.mavuika.mechanics:expire_mavuika'},
    {'id': 'character:mavuika.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.mavuika.definition:talent_level'},
)

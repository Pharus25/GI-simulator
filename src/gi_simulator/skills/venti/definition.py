"""温迪：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import VENTI

CHARACTER_ID = VENTI.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(VENTI, {
    'normal_attack_1_hit_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_1_hit_2': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_1': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_6': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'aimed_shot': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'aimed_shot_c1': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged', ratio=.33, name='瞄准射击·弦发的苍风'),
    'charged_attack': DamageComponent('combat1', 'param8', 'anemo', 'attack', 'charged'),
    'charged_attack_c1': DamageComponent('combat1', 'param8', 'anemo', 'attack', 'charged', ratio=.33, name='满蓄力瞄准射击·弦发的苍风'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
    'skill_hold': DamageComponent('combat2', 'param3', 'anemo', 'attack', 'skill'),
    'burst_dot': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
    'burst_absorb': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'skill_tap_cooldown': ('combat2', 'param2'),
    'skill_hold_cooldown': ('combat2', 'param4'),
    'burst_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '高天之歌'
BURST_NAME = '风神之诗'
A1_NAME = '绪风之拥'
A4_NAME = '暴风之眼'
TALENT_NAMES = {'combat1': '神代射术', 'combat2': SKILL_NAME, 'combat3': BURST_NAME,
                'passive1': A1_NAME, 'passive2': A4_NAME}
C1_NAME = '弦发的苍风'
C2_NAME = '眷恋的泠风'
C4_NAME = '自由的凛风'
C6_NAME = '抗争的暴风'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
ABSORB_TERM = '元素转化'
TERMS = {ABSORB_TERM: ('talents', 'combat3')}

ABSORB_ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo')

# 描述中的数值；validation.py 核对描述。
SKILL_TAP_COOLDOWN = 6
SKILL_HOLD_COOLDOWN = 15
BURST_DURATION = 8
BURST_COOLDOWN = 15
A4_ENERGY = 15
C1_RATIO = .33
C1_EXTRA_ARROWS = 2
C2_SHRED = 12
C2_DURATION = 10
C4_ANEMO_BONUS = 25
C4_DURATION = 10
C6_SHRED = 20
C6_DURATION = 10

# 按帧战斗（gcsim）：
# 普攻与瞄准箭默认弹道飞行 10 帧（支持 travel 参数）；点按战技第 0 帧锁面板、第 21 帧进 6 秒冷却、第 51 帧命中产 3 球；
# 长按战技第 0 帧锁面板、第 34 帧进 15 秒冷却、第 74 帧命中产 4 球；
# 爆发第 81 帧进 15 秒冷却、第 84 帧扣 60 能量、第 104 帧同时锁定风伤与转化附加伤害面板；
# 风元素持续伤害第 106 帧起每 24 帧一次共 20 跳（ICDGroupVenti：60 帧 / 3 击）；
# 元素转化从第 178 帧（106 + 24*3）起每 18 帧检查一次（至多 21 次），按火>水>雷>冰优先级吸收并当帧起每 24 帧造成 15 次转化附加伤害；
# 突破四在第 574 帧（480 + 94）为温迪与对应元素队友各恢复 15 点能量。
DEFAULT_TRAVEL = 10
SKILL_TAP_PARTICLES = 3
SKILL_HOLD_PARTICLES = 4
SKILL_HOLD_HITMARK = 74
SKILL_HOLD_DURATION = 289
SKILL_HOLD_COOLDOWN_FRAMES = 900
SKILL_HOLD_COOLDOWN_START = 34
SKILL_HOLD_PLUNGE_CANCEL = 116
AIM_PHYS_HITMARK = 15
AIM_PHYS_DURATION = 23
BURST_SNAPSHOT_FRAME = 104
BURST_FIRST_TICK = 106
BURST_TICK_INTERVAL = 24
BURST_ANEMO_TICKS = 20
BURST_ABSORB_TICKS = 15
BURST_ABSORB_START = 178
BURST_ABSORB_INTERVAL = 18
BURST_ABSORB_MAX_CHECKS = (480 - 24 * 4) // 18  # 21
BURST_A4_FRAME = 480 + 94  # 574

NORMAL_PARAMS = frozenset(('travel',))
AIM_PARAMS = frozenset(('hold', 'travel'))
SKILL_PARAMS = frozenset(('hold',))

MECHANISMS = (
    {'id': 'character:venti.skill', 'name': SKILL_NAME, 'phase': 'action / battle adapter',
     'condition': '点按（skill）或长按（skill_hold / skill[hold=1]）施放元素战技',
     'effect': '第 0 帧锁面板造成 2U 风元素伤害（无附着冷却）；点按冷却 6 秒产 3 球，长按冷却 15 秒产 4 球',
     'implementation': 'gi_simulator.skills.venti.mechanics:build_effects'},
    {'id': 'character:venti.burst', 'name': BURST_NAME, 'phase': 'action / battle adapter',
     'condition': '施放元素爆发',
     'effect': '第 104 帧锁面板，第 106 帧起每 24 帧造成 20 次 1U 风元素持续伤害（1 秒/3 击附着冷却）；'
               '第 178 帧起每 18 帧检查火>水>雷>冰元素转化（至多一次），转化后每 24 帧额外造成 15 次 1U 对应元素附加伤害',
     'implementation': 'gi_simulator.skills.venti.mechanics:build_effects'},
    {'id': 'character:venti.a4', 'name': A4_NAME, 'phase': 'battle adapter / explicit',
     'condition': '突破四，风神之诗效果结束（第 574 帧）',
     'effect': '为温迪恢复 15 点元素能量；若发生了元素转化，同时为队伍中对应元素的角色各恢复 15 点元素能量',
     'implementation': 'gi_simulator.skills.venti.mechanics:a4_energy_events'},
    {'id': 'character:venti.c1', 'name': C1_NAME, 'phase': 'action',
     'condition': '一命，施放瞄准射击或满蓄力瞄准射击',
     'effect': '额外发射两枚分裂箭，各造成原本 33% 的伤害（共用瞄准附着冷却）',
     'implementation': 'gi_simulator.skills.venti.mechanics:build_effects'},
    {'id': 'character:venti.c2', 'name': C2_NAME, 'phase': 'after_hit',
     'condition': '二命，高天之歌命中敌人',
     'effect': '敌人风元素抗性与物理抗性降低 12%，持续 10 秒（击飞滞空额外降抗不模拟，同 gcsim）',
     'implementation': 'gi_simulator.skills.venti.mechanics:after_hit'},
    {'id': 'character:venti.c4', 'name': C4_NAME, 'phase': 'buffs / battle adapter',
     'condition': '四命，温迪在场上获取元素晶球或元素微粒',
     'effect': '温迪获得 25% 风元素伤害加成，持续 10 秒',
     'implementation': 'gi_simulator.skills.venti.mechanics:collect_buffs'},
    {'id': 'character:venti.c6', 'name': C6_NAME, 'phase': 'after_hit',
     'condition': '六命，风神之诗持续伤害或元素转化附加伤害命中敌人',
     'effect': '敌人风元素抗性降低 20%，持续 10 秒；命中转化附加伤害时对应元素抗性同样降低 20%，持续 10 秒',
     'implementation': 'gi_simulator.skills.venti.mechanics:after_hit'},
)

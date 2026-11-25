"""娜维娅：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import NAVIA

CHARACTER_ID = NAVIA.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(NAVIA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),  # 三段 ×3
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    # 玫瑰晶弹：单目标全部命中，5/7/9/11 枚分别为基础伤害的 120%/140%/166.6%/200%（gcsim skillMultiplier）。
    **{f'shot_{n}': DamageComponent('combat2', 'param1', 'geo', 'attack', 'skill', ratio=ratio,
                                    name=f'典仪式晶火 · 玫瑰晶弹（{n}枚）')
       for n, ratio in ((5, 1.2), (7, 1.4), (9, 1.666), (11, 2.0))},
    # 流涌之刃（始基力：荒性）视为元素战技伤害（gcsim AttackTagElementalArt）。
    'arkhe': DamageComponent('combat2', 'param5', 'geo', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'geo', 'attack', 'burst'),
    'cannon': DamageComponent('combat3', 'param2', 'geo', 'attack', 'burst'),
    # 二命：典仪式晶火命中时降下的支援炮击，视为元素爆发伤害。
    'c2_cannon': DamageComponent('combat3', 'param2', 'geo', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'excess_bonus': ('combat2', 'param2'),
    'shrapnel_duration': ('combat2', 'param3'),
    'skill_cooldown': ('combat2', 'param4'),
    'arkhe_interval': ('combat2', 'param6'),
    'fire_support_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
    'burst_gain_interval': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '典仪式晶火'
BURST_NAME = '如霰澄天的鸣礼'
A1_NAME = '不明流通渠道'
A4_NAME = '互助关系网'
TALENT_NAMES = {'combat1': '直率的辞绝', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '淑女的距离感守则'
C2_NAME = '总指挥的乘胜追击'
C4_NAME = '铭誓者的绝不姑息'
C6_NAME = '刺玫会长的灵活手腕'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
SHRAPNEL_NAME = '裂晶弹片'
SHOT_NAME = '玫瑰晶弹'
ARKHE_NAME = '流涌之刃'
CANNON_NAME = '支援炮击'
TERMS = {SHRAPNEL_NAME: ('talents', 'combat2'), SHOT_NAME: ('talents', 'combat2'), ARKHE_NAME: ('talents', 'combat2'),
         CANNON_NAME: ('talents', 'combat3')}

SHRAPNEL_MAX = 6
SHRAPNEL_COUNTED = 3              # 至多 3 枚决定弹数；超出的每枚提高伤害
LUNAR_GAIN_INTERVAL = 1           # 月结晶方式每 1 秒至多积攒 1 枚
SHOT_COUNTS = (5, 7, 9, 11)       # 消耗 0/1/2/3 枚及以上时打出的晶弹数
# 单目标模型：敌人位于正前方，全部晶弹命中；命中枚数对应的伤害倍数（gcsim skillMultiplier），见分量 shot_<n>。
SHOT_SCALING = {5: 1.2, 7: 1.4, 9: 1.666, 11: 2.0}
A1_DURATION = 4
A1_BONUS = 40
A4_ATTACK = 20
A4_MAX_STACKS = 2
A4_ELEMENTS = ('pyro', 'electro', 'cryo', 'hydro')
C1_ENERGY = 3
C1_BURST_CDR = 1
C2_CRIT_RATE = 12
C4_SHRED = 20
C4_DURATION = 8
C6_CRIT_DAMAGE = 45

# 按帧战斗（gcsim）：点按第 11 帧、长按（最短）第 41 帧射击，晶弹飞行 9 帧后命中；射击时冷却开始。
# 长按自第 12 帧起每 30 帧吸取一次 12 米内的晶片（单目标：全部在范围内），晶片按 0.4 米/帧飞来，射击前到达的才会
# 计入；晶片与角色的距离未建模，按敌人前方 2.4 米、晶片生成在敌人周围 2.5 米处的平均距离约 3.2 米取 8 帧（估计值）。
# 流涌之刃：射击时冷却就绪才触发，28 帧后进入 7 秒冷却，再过 36 帧命中。
# 支援炮击：施放后 154 帧开始，按 42/48/42 帧循环共 17 次，每次 9 帧后命中；二命炮击 30 帧后命中（gcsim 估计 28~31）。
SHOT_FIRE_FRAMES = {'skill': 11, 'skill_hold': 41}
PULL_FIRST_FRAME = 12
PULL_INTERVAL = 30
PULL_TRAVEL_FRAMES = 8
ARKHE_GATE_DELAY = 28
ARKHE_HIT_DELAY = 36
CANNON_START = 154
CANNON_DURATION = 720
CANNON_INTERVALS = (42, 48, 42)
C2_CANNON_GATE = 15
PARTICLE_COUNTS = (3, 4)
PARTICLE_GATE_FRAMES = 12


def cannon_offsets():
    """支援炮击相对开始时刻的偏移（帧）：首发 0，之后按 42/48/42 循环，不超过持续时间（gcsim）。"""
    offsets, frame, tick = [], 0, 0
    while frame <= CANNON_DURATION:
        offsets.append(frame)
        frame += CANNON_INTERVALS[tick % 3]
        tick += 1
    return offsets


MECHANISMS = (
    {'id': 'character:navia.shrapnel', 'name': SHRAPNEL_NAME, 'phase': 'on_event / after_hit',
     'condition': '队伍角色拾取结晶晶片（结晶护盾事件）；队伍触发月结晶（每 1 秒至多一次）；如霰澄天的鸣礼的炮击命中（每 2.4 秒至多一次）',
     'effect': '积攒 1 枚裂晶弹片（至多 6 枚；300 秒持续时间不模拟）',
     'implementation': 'gi_simulator.skills.navia.mechanics:gain_shrapnel'},
    {'id': 'character:navia.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '施放元素战技（点按第 11 帧 / 长按第 41 帧射击，2 次可用次数）',
     'effect': '消耗全部裂晶弹片打出 5/7/9/11 枚玫瑰晶弹（单目标全部命中，伤害为基础的 120%/140%/166.6%/200%），'
               '超过 3 枚的每枚使本次射击伤害提升 15%；按帧战斗在射击时锁定面板（gcsim）；射击命中产生 3 或 4 个岩元素微粒（各 50%，0.2 秒一次）',
     'implementation': 'gi_simulator.skills.navia.mechanics:build_effects'},
    {'id': 'character:navia.pull', 'name': '长按吸取晶片', 'phase': 'battle',
     'condition': '长按元素战技', 'effect': '第 12 帧起每 30 帧吸取晶片，在射击前到达的由娜维娅拾取（获得护盾并积攒裂晶弹片）',
     'implementation': 'gi_simulator.skills.navia.battle:pull_shards'},
    {'id': 'character:navia.arkhe', 'name': ARKHE_NAME, 'phase': 'battle / before_hit',
     'condition': '射击时流涌之刃冷却就绪', 'effect': '唤出流涌之刃造成荒性岩元素伤害（视为元素战技伤害，不附着元素），'
     '沿用本次射击消耗的裂晶弹片增伤；7 秒冷却',
     'implementation': 'gi_simulator.skills.navia.mechanics:apply_hit_modifiers'},
    {'id': 'character:navia.burst', 'name': BURST_NAME, 'phase': 'action / battle',
     'condition': '施放元素爆发', 'effect': '金花礼炮的岩元素范围伤害；施放后 154 帧起 12 秒内支援炮击 17 次（发射时锁定面板，9 帧后命中）',
     'implementation': 'gi_simulator.skills.navia.mechanics:build_effects'},
    {'id': 'character:navia.a1', 'name': A1_NAME, 'phase': 'action / before_hit',
     'condition': '突破一；元素战技射击后 4 秒内', 'effect': '娜维娅的普攻、重击、下落攻击转为无法被覆盖的岩元素伤害，伤害提升 40%',
     'implementation': 'gi_simulator.skills.navia.mechanics:apply_hit_modifiers'},
    {'id': 'character:navia.a4', 'name': A4_NAME, 'phase': 'buffs',
     'condition': '突破四；队伍中的火 / 雷 / 冰 / 水元素角色', 'effect': '每名使娜维娅攻击力提升 20%，至多 2 层',
     'implementation': 'gi_simulator.skills.navia.mechanics:collect_buffs'},
    {'id': 'character:navia.c1', 'name': C1_NAME, 'phase': 'action / battle',
     'condition': '一命，元素战技射击', 'effect': '每消耗 1 枚裂晶弹片恢复 3 点元素能量、元素爆发冷却缩短 1 秒（至多 3 枚）',
     'implementation': 'gi_simulator.skills.navia.mechanics:build_effects'},
    {'id': 'character:navia.c2', 'name': C2_NAME, 'phase': 'before_hit / battle',
     'condition': '二命', 'effect': '每消耗 1 枚裂晶弹片使本次射击（及其流涌之刃，gcsim 同）暴击率提升 12%（至多 36%）；'
     '射击命中时降下一次支援炮击（每次射击至多一次，视为元素爆发伤害）',
     'implementation': 'gi_simulator.skills.navia.mechanics:apply_hit_modifiers'},
    {'id': 'character:navia.c4', 'name': C4_NAME, 'phase': 'after_hit',
     'condition': '四命，如霰澄天的鸣礼（含支援炮击）命中', 'effect': '敌人岩元素抗性降低 20%，持续 8 秒',
     'implementation': 'gi_simulator.skills.navia.mechanics:after_hit'},
    {'id': 'character:navia.c6', 'name': C6_NAME, 'phase': 'action / before_hit',
     'condition': '六命，射击消耗的裂晶弹片超过 3 枚', 'effect': '超过的每枚使本次射击暴击伤害提升 45%，超过的部分在射击后返还',
     'implementation': 'gi_simulator.skills.navia.mechanics:apply_hit_modifiers'},
    {'id': 'character:navia.expire', 'name': '娜维娅状态到期', 'phase': 'expiry',
     'condition': '各窗口与限频到期', 'effect': '结束突破一窗口，恢复炮击与月结晶积攒的限频',
     'implementation': 'gi_simulator.skills.navia.mechanics:expire_navia'},
    {'id': 'character:navia.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.navia.definition:talent_level'},
)

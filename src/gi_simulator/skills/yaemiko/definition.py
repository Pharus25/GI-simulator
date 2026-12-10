"""八重神子：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import YAEMIKO

CHARACTER_ID = YAEMIKO.character_id
ENERGY_MAX = 90

DEFINITION = CharacterDefinition.for_character(YAEMIKO, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'electro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'electro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'electro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param4', 'electro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param6', 'electro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'electro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'electro', 'attack', 'plunge'),
    # 杀生樱落雷：按落雷时的位阶取倍率。
    'sakura_1': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
    'sakura_2': DamageComponent('combat2', 'param2', 'electro', 'attack', 'skill'),
    'sakura_3': DamageComponent('combat2', 'param3', 'electro', 'attack', 'skill'),
    'sakura_4': DamageComponent('combat2', 'param4', 'electro', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
    'thunderbolt': DamageComponent('combat3', 'param2', 'electro', 'attack', 'burst'),
    # 启示版（gcsim revelation=1，本地数据未收录）：强化落雷的星超导伤害与突破一的额外落雷（不属于任何天赋类型）。
    'revelation_stellar': DamageComponent(None, None, 'electro', 'attack', None, fixed_multiplier=200,
                                          name='杀生樱·星超导落雷'),
    'a1_strike': DamageComponent(None, None, 'electro', 'attack', None, fixed_multiplier=40, name='神篱之御荫·落雷'),
    'a1_stellar': DamageComponent(None, None, 'electro', 'attack', None, fixed_multiplier=50,
                                  name='神篱之御荫·星超导落雷'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param5'),
    'sakura_duration': ('combat2', 'param5'),
    'skill_cooldown': ('combat2', 'param6'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '野干役咒·杀生樱'
BURST_NAME = '大密法·天狐显真'
A1_NAME = '神篱之御荫'
A4_NAME = '启蜇之祝词'
TALENT_NAMES = {'combat1': '狐灵食罪式', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '野狐供真篇'
C2_NAME = '望月吼哕声'
C4_NAME = '绯樱引雷章'
C6_NAME = '大杀生咒禁'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
SAKURA_NAME = '杀生樱'
THUNDERBOLT_NAME = '天狐霆雷'
TERMS = {SAKURA_NAME: ('talents', 'combat2'), THUNDERBOLT_NAME: ('talents', 'combat3')}

SKILL_CHARGES = 3
MAX_SAKURA = 3
A4_BONUS_PER_EM = .15
C1_ENERGY = 8
C4_ELECTRO = 20
C4_DURATION = 5
C6_DEFENSE_IGNORE = 60

# 按帧战斗（gcsim）：杀生樱在战技第 34 帧出现（动作生效帧），出现后 86 帧首次落雷、之后每 176 帧一次，落雷 1 帧后命中；
# 存在时间按本地数据 14 秒（gcsim 为施放起 900 帧，两者落雷次数相同）。落雷每次命中产 1 个雷元素微粒（2.5 秒一次）。
# 天狐显真第 100 帧命中，每株被摧毁的杀生樱依次在第 154、178、202 帧降下天狐霆雷。
SPAWN_FRAME = 34
FIRST_TICK = 86
TICK_INTERVAL = 176
TICK_DELAY = 1
PARTICLE_GATE_FRAMES = 150
THUNDERBOLT_FIRST = 154
THUNDERBOLT_INTERVAL = 24

# 「启示」版（gcsim ``revelation=1``；本地 genshin-db 只有原版技能，以下数值与时序均取自 gcsim）。成员以
# ``PartyMember.revelation`` 开启：
# - 杀生樱存在时间延长 10 秒；队伍中的角色触发超导或星超导后 8 秒内，下一道落雷强化（2.5 秒一次）：伤害提高八重神子
#   攻击力的 80%；处于辉映·星超导时，强化落雷命中 12 帧后再造成攻击力 200% 的星超导伤害。
# - 天狐显真不再摧毁杀生樱（仍按杀生樱数量降下天狐霆雷并重置战技冷却）。
# - 突破一：已有 3 株杀生樱时施放战技，杀生樱出现 64 帧后额外落雷，造成攻击力 40% 的雷元素伤害（辉映·星超导时改为
#   50% 的星超导伤害）。
# - 一命：八重神子触发超导、星超导或造成星超导伤害后，全队雷元素伤害加成 +50%、星超导伤害（直接）+50%，10 秒。
# - 二命：存在杀生樱时，八重神子与当前场上角色的元素精通按落雷位阶提高 60 / 90 / 120 / 200。
# - 四命：元素爆发伤害 +100%；落雷命中另恢复 8 点元素能量（5 秒一次）。
# - 六命：八重神子的星超导伤害（直接）暴击伤害 +200%。
REVELATION_SAKURA_EXTENSION = 10
REVELATION_CHARGE_DURATION = 8
REVELATION_INTERVAL = 2.5
REVELATION_FLAT_ATTACK = 80
REVELATION_STRIKE_DELAY = 12
A1_STRIKE_DELAY = 64
C1_REV_ELECTRO = 50
C1_REV_STELLAR = 50
C1_REV_DURATION = 10
C2_REV_MASTERY = {1: 60, 2: 90, 3: 120, 4: 200}
C4_REV_BURST = 100
C4_REV_ENERGY = 8
C4_REV_INTERVAL = 5
C6_REV_CRIT_DAMAGE = 200
REVELATION_NAME = '启示'


MECHANISMS = (
    {'id': 'character:yaemiko.sakura', 'name': SAKURA_NAME, 'phase': 'action / periodic',
     'condition': '施放元素战技（3 次可使用次数）', 'effect': '留下一株杀生樱（至多 3 株，多出时摧毁最早的一株），存在 14 秒，'
     '间歇降下落雷；落雷位阶等于当时存在的杀生樱数量',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:sakura_tick'},
    {'id': 'character:yaemiko.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '造成雷元素伤害，并摧毁所有杀生樱，每株降下一道天狐霆雷',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:build_effects'},
    {'id': 'character:yaemiko.a1', 'name': A1_NAME, 'phase': 'battle',
     'condition': '突破一，施放天狐显真时每摧毁一株杀生樱', 'effect': '重置一次杀生樱的冷却',
     'implementation': 'gi_simulator.skills.yaemiko.battle:sample_cast'},
    {'id': 'character:yaemiko.a4', 'name': A4_NAME, 'phase': 'buffs',
     'condition': '突破四', 'effect': '每点元素精通使杀生樱伤害提升 0.15%',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:collect_buffs'},
    {'id': 'character:yaemiko.c1', 'name': C1_NAME, 'phase': 'after_hit',
     'condition': '一命，天狐霆雷命中', 'effect': '为八重神子恢复 8 点元素能量',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:after_hit'},
    {'id': 'character:yaemiko.c2', 'name': C2_NAME, 'phase': 'periodic',
     'condition': '二命', 'effect': '杀生樱初始位阶为贰阶，上限肆阶（攻击范围不模拟）',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:sakura_level'},
    {'id': 'character:yaemiko.c4', 'name': C4_NAME, 'phase': 'after_hit',
     'condition': '四命，杀生樱落雷命中', 'effect': '队伍中所有角色雷元素伤害加成 +20%，持续 5 秒',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:after_hit'},
    {'id': 'character:yaemiko.c6', 'name': C6_NAME, 'phase': 'before_hit',
     'condition': '六命，杀生樱落雷', 'effect': '无视敌人 60% 的防御力',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:apply_hit_modifiers'},
    {'id': 'character:yaemiko.revelation', 'name': f'{REVELATION_NAME}·杀生樱强化', 'phase': 'on_event / before_hit',
     'condition': '启示版（revelation）：队伍中的角色对敌人触发超导或星超导后 8 秒内的下一道落雷，2.5 秒一次',
     'effect': '杀生樱存在时间延长 10 秒；强化落雷伤害提高八重神子攻击力的 80%（附加基础伤害）',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:sakura_tick'},
    {'id': 'character:yaemiko.revelation_stellar', 'name': f'{REVELATION_NAME}·星超导落雷', 'phase': 'after_hit',
     'condition': '启示版，强化落雷命中时八重神子处于辉映·星超导',
     'effect': '12 帧后造成八重神子攻击力 200% 的雷元素星超导伤害（直接）',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:after_hit'},
    {'id': 'character:yaemiko.revelation_burst', 'name': f'{REVELATION_NAME}·天狐显真', 'phase': 'action',
     'condition': '启示版，施放元素爆发', 'effect': '按杀生樱数量降下天狐霆雷，但不摧毁杀生樱（突破一仍重置冷却）',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:build_effects'},
    {'id': 'character:yaemiko.a1_strike', 'name': f'{A1_NAME}·落雷', 'phase': 'battle',
     'condition': '启示版、突破一，已有 3 株杀生樱时施放战技', 'effect': '杀生樱出现 64 帧后额外落雷：攻击力 40% 的雷元素伤害；'
     '辉映·星超导时改为攻击力 50% 的星超导伤害（直接）',
     'implementation': 'gi_simulator.skills.yaemiko.battle:sample_cast'},
    {'id': 'character:yaemiko.c1_revelation', 'name': f'{C1_NAME}·{REVELATION_NAME}', 'phase': 'on_event / on_reaction_damage',
     'condition': '启示版、一命，八重神子触发超导或星超导，或造成星超导伤害',
     'effect': '全队雷元素伤害加成 +50%、星超导伤害（直接）+50%，持续 10 秒，可刷新',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:grant_c1'},
    {'id': 'character:yaemiko.c2_revelation', 'name': f'{C2_NAME}·{REVELATION_NAME}', 'phase': 'buffs',
     'condition': '启示版、二命，存在杀生樱', 'effect': '八重神子与当前场上角色元素精通按落雷位阶 +60 / 90 / 120 / 200',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:collect_buffs'},
    {'id': 'character:yaemiko.c4_revelation', 'name': f'{C4_NAME}·{REVELATION_NAME}', 'phase': 'buffs / after_hit',
     'condition': '启示版、四命', 'effect': '元素爆发伤害 +100%；落雷命中恢复 8 点元素能量（5 秒一次）',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:after_hit'},
    {'id': 'character:yaemiko.c6_revelation', 'name': f'{C6_NAME}·{REVELATION_NAME}', 'phase': 'buffs',
     'condition': '启示版、六命', 'effect': '八重神子的星超导伤害（直接）暴击伤害 +200%',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:collect_buffs'},
    {'id': 'character:yaemiko.expire', 'name': '杀生樱消失', 'phase': 'expiry',
     'condition': '杀生樱存在时间结束；启示的强化资格、限频与四命回能限频结束', 'effect': '移除该株杀生樱或结束对应状态',
     'implementation': 'gi_simulator.skills.yaemiko.mechanics:expire_yaemiko'},
    {'id': 'character:yaemiko.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.yaemiko.definition:talent_level'},
)

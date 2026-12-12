"""柯莱：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import COLLEI
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = COLLEI.character_id
ENERGY_MAX = 60

TALENT_NAMES = {
    'combat1': '祈颂射艺',
    'combat2': '拂花偈叶',
    'combat3': '猫猫秘宝',
    'passive1': '飞叶迴斜',
    'passive2': '徐如旷林',
}
CONSTELLATION_NAMES = {
    'c1': '巡护深林',
    'c2': '漫行山薮',
    'c3': '夏堇芳菲',
    'c4': '骞林馈遗',
    'c5': '俱象残火',
    'c6': '坠镞为林',
}
TERMS = {
    '飞叶轮': ('talents', 'combat2'),
    '新叶': ('talents', 'passive1'),
    '柯里安巴领域': ('talents', 'passive2'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 机制数值常量（本地天赋/命座描述与 gcsim）
SPROUT_ATK_RATIO = 40.0       # 突破一「新叶」：40% 攻击力草元素伤害（视为元素战技伤害）
SPROUT_DURATION = 3.0         # 新叶基础持续时间（秒）
C2_SPROUT_EXTEND = 3.0        # 二命延长新叶持续时间（秒）
A4_EXTEND_SECONDS = 1.0       # 突破四每次延长领域持续时间（秒）
A4_MAX_EXTENSIONS = 3         # 突破四单次猫猫秘宝至多延长 3 次

C1_ENERGY_RECHARGE = 20.0     # 一命：后台元素充能效率提升 20%
C4_EM_BONUS = 60.0            # 四命：施放爆发时其他队友元素精通 +60
C4_DURATION = 12.0            # 四命持续时间（秒）
C6_ATK_RATIO = 200.0          # 六命「迷你柯里安巴」：200% 攻击力草元素伤害（gcsim AttackTagNone）

# 帧数据、附着与动作参数（gcsim internal/characters/collei/）
DEFAULT_TRAVEL = 10
AIMED_HITMARKS = {0: 15, 1: 86}
AIMED_DURATIONS = {0: 26, 1: 96}

SKILL_RELEASE_FRAME = 20      # 飞叶轮出手/快照/冷却起算/反应窗口起点（gcsim）
SKILL_HITMARKS = (34, 138)    # 飞叶轮两段命中帧
SKILL_RETURN_FRAME = 157      # 飞叶轮返回帧（赋予新叶）
SKILL_PARTICLE_COUNT = 3

SPROUT_FIRST_DELAY = 86       # 新叶赋予后第 86 帧首跳
SPROUT_TICK_INTERVAL = 89     # 新叶每跳间隔 89 帧
SPROUT_DURATION_FRAMES = 180  # 新叶基础持续 180 帧（3 秒）
C2_SPROUT_EXTEND_FRAMES = 180 # 二命延长 180 帧（3 秒）
SPROUT_ICD_GROUP = 'collei.sprout'

BURST_EXPLOSION_FRAME = 25    # 爆发伤害命中与领域展开/跃动快照帧
BURST_LEAP_FIRST_FRAME = 68   # 跃动首跳帧（相对爆发施放）
BURST_LEAP_INTERVAL = 30      # 跃动每 30 帧一跳
# 本地持续时间为 6 秒（360 帧），跃动 12 跳；gcsim 领域状态持续 378 帧，
# 多出的 18 帧是起跳动画缓冲，沿用 378 帧使无延长时正好 12 跳（不要改成 360 帧，否则少一跳）。
BURST_ZONE_DURATION_FRAMES = 378
A4_MARK_INTERVAL = 30         # 突破四每 30 帧给场上角色刷新一次标记
A4_MARK_DURATION_FRAMES = 60  # 标记持续 60 帧（允许刚切下场 60 帧内触发反应延长）
A4_EXTEND_FRAMES = 60         # 每次延长 1 秒（60 帧）
BURST_ICD_GROUP = 'collei.burst'
BURST_ICD_FRAMES = 180.0      # gcsim ICDGroupColleiBurst: 180 帧内只有第一次命中附着

C6_DELAY_FRAMES = 22          # 飞叶轮首次命中后 22 帧造成六命伤害

NORMAL_PARAMS = frozenset(('travel',))
AIM_PARAMS = frozenset(('hold', 'travel', 'weakspot'))

DEFINITION = CharacterDefinition.for_character(
    COLLEI,
    components={
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'aimed_shot': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
        'charged_attack': DamageComponent('combat1', 'param6', 'dendro', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'skill_hit': DamageComponent('combat2', 'param1', 'dendro', 'attack', 'skill'),
        'burst_explosion': DamageComponent('combat3', 'param1', 'dendro', 'attack', 'burst'),
        'burst_leap': DamageComponent('combat3', 'param2', 'dendro', 'attack', 'burst'),
        'sprout': DamageComponent(
            None, None, 'dendro', 'attack', 'skill',
            fixed_multiplier=SPROUT_ATK_RATIO, name='新叶',
        ),
        # gcsim AttackTagNone：不属于任何天赋伤害类型
        'c6_mini_cuilein': DamageComponent(
            None, None, 'dendro', 'attack', None,
            fixed_multiplier=C6_ATK_RATIO, name='迷你柯里安巴',
        ),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        'skill_cooldown': ('combat2', 'param2'),
        'burst_duration': ('combat3', 'param3'),
        'burst_cooldown': ('combat3', 'param4'),
        'burst_energy': ('combat3', 'param5'),
    },
)

MECHANISMS = (
    {
        'id': 'character:collei.aimed_shot',
        'name': '瞄准射击',
        'phase': 'build_effects / battle_adapter',
        'condition': '进行未蓄力（hold=0）或满蓄力（hold=1）瞄准射击',
        'effect': '未蓄力造成物理重击伤害；满蓄力造成 1U 草元素无 ICD 重击伤害，出手帧锁面板',
        'implementation': 'gi_simulator.skills.collei.mechanics:build_effects',
    },
    {
        'id': 'character:collei.skill',
        'name': '拂花偈叶',
        'phase': 'build_effects / battle_adapter',
        'condition': '施放元素战技投掷飞叶轮',
        'effect': '第 34、138 帧两段 1U 草元素无 ICD 战技伤害（均在第 20 帧锁面板），切人或取消后仍命中；首次命中产生 3 个草微粒',
        'implementation': 'gi_simulator.skills.collei.mechanics:build_effects',
    },
    {
        'id': 'character:collei.a1',
        'name': '飞叶迴斜（突破一）',
        'phase': 'battle_adapter / on_event',
        'condition': '解锁突破一，飞叶轮掷出至返回前（第 20～157 帧）队伍触发燃烧/原激化/超激化/蔓激化/绽放/超绽放/烈绽放/月绽放',
        'effect': '第 157 帧返回时快照并赋予「新叶」状态 3 秒，第 86、175 帧造成 40% 攻击力草元素战技伤害（独立标准 ICD）；再次产生时旧效果失效（单目标模型默认在身边可命中）',
        'implementation': 'gi_simulator.skills.collei.battle:battle_adapter',
    },
    {
        'id': 'character:collei.burst',
        'name': '猫猫秘宝',
        'phase': 'build_effects / battle_adapter',
        'condition': '施放元素爆发，第 7 帧消耗 60 能量',
        'effect': '第 25 帧造成爆发伤害并展开柯里安巴领域（沿用 gcsim 378 帧使无延长时 12 跳），第 68 帧起每 30 帧造成跃动伤害（第 25 帧锁面板），爆发与跃动共用 3 秒仅首击附着组',
        'implementation': 'gi_simulator.skills.collei.battle:battle_adapter',
    },
    {
        'id': 'character:collei.a4',
        'name': '徐如旷林（突破四）',
        'phase': 'battle_adapter / on_event',
        'condition': '解锁突破四，领域每 30 帧给场上角色施加 60 帧标记；持有标记的角色触发上述指定反应',
        'effect': '领域持续时间延长 1 秒，每次猫猫秘宝至多延长 3 次（本地描述每次爆发独立计数；gcsim 未清零）',
        'implementation': 'gi_simulator.skills.collei.battle:battle_adapter',
    },
    {
        'id': 'character:collei.c1',
        'name': '巡护深林（一命）',
        'phase': 'buffs',
        'condition': '解锁一命且柯莱处于队伍后台',
        'effect': '元素充能效率提升 20%，切上场时立即失去',
        'implementation': 'gi_simulator.skills.collei.hooks:collect_buffs',
    },
    {
        'id': 'character:collei.c2',
        'name': '漫行山薮（二命）',
        'phase': 'battle_adapter / on_event',
        'condition': '解锁二命与突破一，飞叶轮返回时必定赋予新叶；从施放战技（第 0 帧）至新叶结束前队伍触发指定反应',
        'effect': '使本次新叶持续时间延长 3 秒（至多一次；返回前已触发则赋予时直接持续 6 秒）',
        'implementation': 'gi_simulator.skills.collei.battle:battle_adapter',
    },
    {
        'id': 'character:collei.c4',
        'name': '骞林馈遗（四命）',
        'phase': 'build_effects',
        'condition': '解锁四命并施放元素爆发',
        'effect': '除柯莱外全队角色元素精通提升 60 点，持续 12 秒',
        'implementation': 'gi_simulator.skills.collei.mechanics:build_effects',
    },
    {
        'id': 'character:collei.c6',
        'name': '坠镞为林（六命）',
        'phase': 'battle_adapter / resolved',
        'condition': '解锁六命且飞叶轮首次命中敌人',
        'effect': '命中时快照，22 帧后造成 200% 攻击力草元素伤害（无 ICD，不属于任何天赋伤害类型），每次战技至多一次',
        'implementation': 'gi_simulator.skills.collei.battle:battle_adapter',
    },
)

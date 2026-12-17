"""伊安珊：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import IANSAN
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = IANSAN.character_id

DEFINITION = CharacterDefinition.for_character(
    IANSAN,
    {
        "normal_attack_1": DamageComponent("combat1", "param1", "none", "attack", "normal"),
        "normal_attack_2": DamageComponent("combat1", "param2", "none", "attack", "normal"),
        "normal_attack_3": DamageComponent("combat1", "param3", "none", "attack", "normal"),
        "charged_attack": DamageComponent("combat1", "param4", "none", "attack", "charged"),
        # 夜魂状态·雷霆飞缒：属于 combat1（普通攻击天赋）param5；gcsim charge.go 误用了 TalentLvlSkill()，此处以本地数据为准。
        "swift_stormflight": DamageComponent("combat1", "param5", "electro", "attack", "charged", nightsoul=True),
        "plunge_collision": DamageComponent("combat1", "param7", "none", "attack", "plunge"),
        "low_plunge": DamageComponent("combat1", "param8", "none", "attack", "plunge"),
        "high_plunge": DamageComponent("combat1", "param9", "none", "attack", "plunge"),
        "skill_rush": DamageComponent("combat2", "param1", "electro", "attack", "skill", nightsoul=True),
        "burst_principles": DamageComponent("combat3", "param1", "electro", "attack", "burst", nightsoul=True),
    },
    talent_upgrades={"combat2": 3, "combat3": 5},
    extra_parameters={
        "charged_stamina": ("combat1", "param6"),
        "nightsoul_max": ("combat2", "param2"),
        "skill_cooldown": ("combat2", "param3"),
        "burst_high_atk_ratio": ("combat3", "param2"),
        "burst_low_atk_ratio": ("combat3", "param3"),
        "burst_max_atk": ("combat3", "param4"),
        "burst_out_of_combat_duration": ("combat3", "param5"),
        "burst_duration": ("combat3", "param6"),
        "burst_cooldown": ("combat3", "param7"),
        "burst_energy": ("combat3", "param8"),
    },
)

TALENT_NAMES = {
    "combat1": "负重锥击",
    "combat2": "电掣雷驰",
    "combat3": "力的三原理",
    "passive1": "强化抗阻练习",
    "passive2": "动能梯度测验",
}
CONSTELLATION_NAMES = {
    "c1": "万事从来开头难",
    "c2": "偷懒是健身大忌!",
    "c3": "科学的饮食规划",
    "c4": "循序渐进是关键",
    "c5": "还没有到极限呢！",
    "c6": "「沃陆之邦」的训教",
}
TERMS = {
    "雷霆飞缒": ("talents", "combat1"),
    "夜魂加持·伊安珊": ("talents", "combat2"),
    "动能标示": ("talents", "combat3"),
    "炽烈声援！": ("talents", "combat3"),
    "标准动作": ("talents", "passive1"),
    "热身效应": ("talents", "passive2"),
    "原力激扬": ("constellations", "c4"),
    "极限发力": ("constellations", "c6"),
}

NIGHTSOUL_MAX = 54.0
BLESSING_DURATION = 16.0
BLESSING_FRAMES = 16 * 60
NIGHTSOUL_DRAIN_INTERVAL_FRAMES = 6  # 0.1s，gcsim QueueCharTask
NIGHTSOUL_DRAIN_PER_TICK = 0.6
NIGHTSOUL_EXIT_THRESHOLD = 0.2
DASH_NIGHTSOUL_COST = 10.0
JUMP_AFTER_DASH_NIGHTSOUL_COST = 6.0

FAST_SKILL_DURATION = 5.0
SKILL_NIGHTSOUL_DELAY = 3
SKILL_PARTICLES = 4

BURST_NIGHTSOUL = 15.0
BURST_NIGHTSOUL_DELAY = 40
BURST_THRESHOLD_NIGHTSOUL = 42.0
BURST_REFRESH_INTERVAL_FRAMES = 18  # 0.3s，gcsim QueueCharTask
BURST_RESTORE_INTERVAL_FRAMES = 60  # 1.0s，gcsim Tasks.Add

A1_NAME = TALENT_NAMES["passive1"]
A1_STATUS_NAME = "标准动作"
A1_DURATION = 15.0
A1_ATK_PERCENT = 20.0
A1_BASE_RESTORE = 1.0
A1_ENHANCED_RESTORE = 4.0
# gcsim internal/characters/iansan/asc.go:36,40（AddStatus 2.8 秒，StatusIsActive 判断）
A1_ICD_FRAMES = 168

A4_NAME = TALENT_NAMES["passive2"]
A4_STATUS_NAME = "热身效应"
A4_DURATION = 10.0
A4_HEAL_ATK_PERCENT = 60.0
# gcsim internal/characters/iansan/asc.go:103,115（AddStatus 2.8 秒，StatusIsActive 判断）
A4_ICD_FRAMES = 168

C1_NAME = CONSTELLATION_NAMES["c1"]
C1_THRESHOLD = 6.0
C1_ENERGY = 15.0
# gcsim internal/characters/iansan/cons.go:21,30（AddStatus 18 秒，StatusIsActive 判断）
C1_ICD_FRAMES = 18 * 60

C2_NAME = CONSTELLATION_NAMES["c2"]
C2_ATK_PERCENT = 30.0

C4_NAME = CONSTELLATION_NAMES["c4"]
C4_STACKS = 2
C4_RESTORE_PER_STACK = 4.0
C4_OVERFLOW_RATIO = 0.5

C6_NAME = CONSTELLATION_NAMES["c6"]
C6_BURST_BONUS_DURATION = 3.0
C6_DAMAGE_BONUS = 25.0
C6_DURATION_FRAMES = 3 * 60 + 1

MECHANISMS = (
    {
        "id": "character:iansan.skill",
        "name": "电掣雷驰与疾速雷霆飞缒",
        "phase": "action",
        "condition": "施放元素战技电掣雷驰",
        "effect": "造成具有夜魂性质的雷元素伤害，获得54点夜魂值并进入16秒夜魂加持（每秒消耗6点，降到0.2以下退出）；5秒内点按普攻或在夜魂加持期间重击转为不耗体力的「雷霆飞缒」。",
        "implementation": "gi_simulator.skills.iansan.mechanics:build_effects",
    },
    {
        "id": "character:iansan.burst",
        "name": "力的三原理（动能标示）",
        "phase": "action / buffs",
        "condition": "施放元素爆发力的三原理且动能标示存在（12秒，6命延长3秒）",
        "effect": "造成具有夜魂性质的雷元素范围伤害并获得15点夜魂值；每0.3秒按伊安珊非额外攻击力与夜魂值刷新增益，使当前场上角色获得至多上限的攻击力提升（extra=True）；每秒为伊安珊恢复夜魂值。",
        "implementation": "gi_simulator.skills.iansan.mechanics:collect_buffs",
    },
    {
        "id": "character:iansan.a1",
        "name": "突破一：强化抗阻练习",
        "phase": "after_hit / on_event / buffs",
        "condition": "解锁突破一且「雷霆飞缒」命中敌人（或2命施放元素爆发）",
        "effect": "获得15秒「标准动作」（夜魂加持结束时消失）：伊安珊攻击力提升20%，每秒动能标示额外恢复1点夜魂值；当前场上角色产生或消耗夜魂值时，下一次恢复提升至4点（2.8秒一次）。",
        "implementation": "gi_simulator.skills.iansan.mechanics:on_event",
    },
    {
        "id": "character:iansan.a4",
        "name": "突破二：动能梯度测验",
        "phase": "on_event / periodic",
        "condition": "解锁突破四且队伍触发夜魂迸发后10秒内，伊安珊恢复至少1点夜魂值",
        "effect": "为当前场上角色恢复相当于伊安珊攻击力60%的生命值（2.8秒一次）。",
        "implementation": "gi_simulator.skills.iansan.mechanics:a4_heal_effects",
    },
    {
        "id": "character:iansan.c1",
        "name": "一命：万事从来开头难",
        "phase": "nightsoul_consume",
        "condition": "解锁一命且处于夜魂加持状态，累计消耗6点夜魂值",
        "effect": "为伊安珊恢复15点元素能量，每18秒至多触发一次。",
        "implementation": "gi_simulator.skills.iansan.mechanics:consume_nightsoul",
    },
    {
        "id": "character:iansan.c2",
        "name": "二命：偷懒是健身大忌!",
        "phase": "action / buffs",
        "condition": "解锁二命且解锁突破一，「标准动作」持续期间且伊安珊处于后台",
        "effect": "施放元素爆发时立即获得「标准动作」；伊安珊处于后台时，使队伍中当前场上角色攻击力提升30%。",
        "implementation": "gi_simulator.skills.iansan.mechanics:collect_buffs",
    },
    {
        "id": "character:iansan.c3",
        "name": "三命：科学的饮食规划",
        "phase": "talent_upgrade",
        "condition": "解锁三命",
        "effect": "元素战技「电掣雷驰」的技能等级提高3级。",
        "implementation": "gi_simulator.skills.iansan.actions:cast_skill",
    },
    {
        "id": "character:iansan.c4",
        "name": "四命：循序渐进是关键",
        "phase": "prepare_action / periodic",
        "condition": "解锁四命且动能标示存在期间，其他当前场上角色施放元素爆发",
        "effect": "获得2层「原力激扬」（每次动能标示至多触发一次），恢复夜魂值时消耗1层额外恢复4点；恢复溢出时，下一次恢复额外获得本次溢出量50%的夜魂值。",
        "implementation": "gi_simulator.skills.iansan.mechanics:prepare_action",
    },
    {
        "id": "character:iansan.c5",
        "name": "五命：还没有到极限呢！",
        "phase": "talent_upgrade",
        "condition": "解锁五命",
        "effect": "元素爆发「力的三原理」的技能等级提高3级。",
        "implementation": "gi_simulator.skills.iansan.actions:cast_burst",
    },
    {
        "id": "character:iansan.c6",
        "name": "六命：「沃陆之邦」的训教",
        "phase": "buffs",
        "condition": "解锁六命且夜魂值恢复量溢出",
        "effect": "动能标示持续时间延长3秒；夜魂值恢复溢出时获得3秒「极限发力」，使当前场上角色造成的伤害提升25%。",
        "snapshot": "live",
        "implementation": "gi_simulator.skills.iansan.mechanics:collect_buffs",
    },
)

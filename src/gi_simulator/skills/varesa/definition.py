"""瓦雷莎：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import VARESA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = VARESA.character_id

DEFINITION = CharacterDefinition.for_character(
    VARESA,
    {
        "normal_attack_1": DamageComponent("combat1", "param1", "electro", "attack", "normal"),
        "normal_attack_2": DamageComponent("combat1", "param2", "electro", "attack", "normal"),
        "normal_attack_3": DamageComponent("combat1", "param3", "electro", "attack", "normal"),
        "charged_attack": DamageComponent("combat1", "param4", "electro", "attack", "charged", nightsoul=True),
        "plunge_collision": DamageComponent("combat1", "param6", "electro", "attack", "plunge"),
        "low_plunge": DamageComponent("combat1", "param7", "electro", "attack", "plunge", nightsoul=True),
        "high_plunge": DamageComponent("combat1", "param8", "electro", "attack", "plunge", nightsoul=True),
        "fiery_normal_attack_1": DamageComponent("combat1", "param9", "electro", "attack", "normal"),
        "fiery_normal_attack_2": DamageComponent("combat1", "param10", "electro", "attack", "normal"),
        "fiery_normal_attack_3": DamageComponent("combat1", "param11", "electro", "attack", "normal"),
        "fiery_charged_attack": DamageComponent("combat1", "param12", "electro", "attack", "charged", nightsoul=True),
        "fiery_plunge_collision": DamageComponent("combat1", "param14", "electro", "attack", "plunge"),
        "fiery_low_plunge": DamageComponent("combat1", "param15", "electro", "attack", "plunge", nightsoul=True),
        "fiery_high_plunge": DamageComponent("combat1", "param16", "electro", "attack", "plunge", nightsoul=True),
        "skill_rush": DamageComponent("combat2", "param1", "electro", "attack", "skill", nightsoul=True),
        "fiery_skill_rush": DamageComponent("combat2", "param2", "electro", "attack", "skill", nightsoul=True),
        "burst_kick": DamageComponent("combat3", "param1", "electro", "attack", "burst", nightsoul=True),
        "fiery_burst_kick": DamageComponent("combat3", "param2", "electro", "attack", "burst", nightsoul=True),
        # 大火山崩落按元素爆发天赋倍率结算，伤害类型视为下落攻击。
        "burst_kablam": DamageComponent("combat3", "param5", "electro", "attack", "plunge", nightsoul=True),
    },
    talent_upgrades={"combat3": 3, "combat1": 5},
    extra_parameters={
        "follow_up_duration": ("combat2", "param3"),
        "nightsoul_max": ("combat2", "param4"),
        "skill_cooldown": ("combat2", "param5"),
        "burst_cooldown": ("combat3", "param3"),
        "burst_energy": ("combat3", "param4"),
        "kablam_energy": ("combat3", "param6"),
    },
)

TALENT_NAMES = {
    "combat1": "角力搏摔",
    "combat2": "夜虹逐跃",
    "combat3": "闪烈降临！",
    "passive1": "连势，三重腾跃！",
    "passive2": "英雄，二度归来！",
}
CONSTELLATION_NAMES = {
    "c1": "终始不熄的热诚",
    "c2": "逾越天光的极限",
    "c3": "百折不摧的决意",
    "c4": "直面前路的勇气",
    "c5": "暖风浮漾的心念",
    "c6": "正义英雄的凯旋",
}
TERMS = {
    "炽热激情": ("talents", "combat1"),
    "逐击": ("talents", "combat2"),
    "极限驱动": ("talents", "combat3"),
    "大火山崩落": ("talents", "combat3"),
    "虹色坠击": ("talents", "passive1"),
    "精进勇猛": ("constellations", "c4"),
}

NIGHTSOUL_MAX = 40.0
BLESSING_DURATION = 15.0
BLESSING_FRAMES = 15 * 60
FOLLOW_UP_DURATION = 5.0
APEX_DRIVE_FRAMES = 140
APEX_DRIVE_DURATION = APEX_DRIVE_FRAMES / 60

SKILL_CHARGES = 2
SKILL_NIGHTSOUL = 20.0
SKILL_NIGHTSOUL_DELAY = 5
SKILL_PARTICLE_COUNTS = (2, 3)

PLUNGE_NIGHTSOUL = 25.0
PLUNGE_CONSUME_DELAY = 2
PLUNGE_COLLISION_FRAME = 31
PLUNGE_PARAMS = frozenset({"collision"})

BURST_NIGHTSOUL_DELAY = 3
KABLAM_HITMARK = 42
KABLAM_ENERGY_COST = 30.0

FAST_CHARGE_HITMARK = 11.0
FAST_CHARGE_PLUNGE_SKIP = 57.0
FAST_FIERY_CHARGE_PLUNGE_SKIP = 58.0

# 闲云仙力助推下的下落攻击帧数据（源自 gcsim plunge.go）。
XIANYUN_PLUNGE_TIMINGS = {
    # (action_key): (duration_frames, transitions, hit_frame)
    "low_plunge": (75.0, {"normal": 40.0, "charged": 39.0, "skill": 39.0, "burst": 39.0, "dash": 37.0, "jump": 50.0, "swap": 38.0, "walk": 72.0}, 37.0),
    "high_plunge": (77.0, {"normal": 39.0, "charged": 40.0, "skill": 39.0, "burst": 39.0, "dash": 38.0, "jump": 49.0, "swap": 39.0, "walk": 72.0}, 38.0),
    "fiery_low_plunge": (91.0, {"normal": 46.0, "charged": 45.0, "skill": 45.0, "burst": 46.0, "dash": 40.0, "jump": 76.0, "swap": 46.0, "walk": 91.0}, 40.0),
    "fiery_high_plunge": (91.0, {"normal": 47.0, "charged": 47.0, "skill": 47.0, "burst": 47.0, "dash": 40.0, "jump": 77.0, "swap": 46.0, "walk": 91.0}, 40.0),
}

A1_NAME = TALENT_NAMES["passive1"]
A1_STATUS_NAME = "虹色坠击"
A1_DURATION = 5.0
A1_BASE_MULT = 0.50
A1_BLESSING_MULT = 1.80

A4_NAME = TALENT_NAMES["passive2"]
A4_ATK_BONUS = 35.0
A4_DURATION = 12.0
A4_DURATION_FRAMES = 12 * 60
A4_MAX_STACKS = 2

C1_NAME = CONSTELLATION_NAMES["c1"]
C2_NAME = CONSTELLATION_NAMES["c2"]
C2_ENERGY = 11.5
C4_NAME = CONSTELLATION_NAMES["c4"]
C4_STATUS_NAME = "精进勇猛"
C4_DURATION = 15.0
C4_FLAT_MULT = 5.0
C4_FLAT_CAP = 20000.0
C4_BURST_BONUS = 100.0
C6_NAME = CONSTELLATION_NAMES["c6"]
C6_ENERGY = 30.0
C6_CRIT_RATE = 10.0
C6_CRIT_DAMAGE = 100.0

MECHANISMS = (
    {
        "id": "character:varesa.skill",
        "name": "夜虹逐跃与逐击",
        "phase": "action",
        "condition": "施放元素战技",
        "effect": "突进造成具有夜魂性质的雷伤，获得 20 点夜魂值与 5 秒「逐击」（普攻转为无体力消耗的快速重击，可迅速衔接高空下落攻击）；拥有 2 次充能，长按突驰烈进未实现",
        "implementation": "gi_simulator.skills.varesa.mechanics:build_effects",
    },
    {
        "id": "character:varesa.fiery_passion",
        "name": "炽热激情与夜魂加持",
        "phase": "action",
        "condition": "下落攻击获得 25 点夜魂值达到上限 40 点，或施放元素爆发「闪烈降临！」",
        "effect": "进入 15 秒炽热激情（夜魂加持）并获得 1 次不产球的免费短按战技，强化普攻、重击、下落、战技与爆发；炽热激情下落攻击消耗全部夜魂值，并在动作结束后（若未接元素爆发）退出炽热激情",
        "implementation": "gi_simulator.skills.varesa.mechanics:build_effects",
    },
    {
        "id": "character:varesa.apex_drive",
        "name": "极限驱动与大火山崩落",
        "phase": "action",
        "condition": "炽热激情状态下进行下落攻击（或解锁 2 命时任意下落攻击）",
        "effect": "进入持续 140 帧的极限驱动状态，可无视冷却并仅消耗 30 点能量施放「闪烈降临·大火山崩落」（伤害视为下落攻击）；施放战技或大火山崩落命中时结束",
        "implementation": "gi_simulator.skills.varesa.mechanics:build_effects",
    },
    {
        "id": "character:varesa.a1",
        "name": TALENT_NAMES["passive1"],
        "phase": "before_hit",
        "condition": "解锁突破一，施放战技（1 命含大火山崩落）获得 5 秒「虹色坠击」",
        "effect": "下落攻击坠地冲击额外造成 50% 攻击力伤害，炽热激情状态下改为 180% 攻击力伤害，命中敌人后解除",
        "implementation": "gi_simulator.skills.varesa.mechanics:before_hit",
    },
    {
        "id": "character:varesa.a4",
        "name": TALENT_NAMES["passive2"],
        "phase": "on_event",
        "condition": "解锁突破四，队伍触发夜魂迸发",
        "effect": "攻击力提升 35%，持续 12 秒，至多叠加 2 层且独立计时",
        "implementation": "gi_simulator.skills.varesa.mechanics:on_event",
    },
    {
        "id": "character:varesa.c1",
        "name": CONSTELLATION_NAMES["c1"],
        "phase": "before_hit",
        "condition": "解锁 1 命且突破一已解锁",
        "effect": "施放大火山崩落也获得「虹色坠击」，且虹色坠击始终按 180% 攻击力加成（突驰烈进消耗降低未实现）",
        "implementation": "gi_simulator.skills.varesa.mechanics:before_hit",
    },
    {
        "id": "character:varesa.c2",
        "name": CONSTELLATION_NAMES["c2"],
        "phase": "after_hit",
        "condition": "解锁 2 命",
        "effect": "任意下落攻击后进入极限驱动状态；坠地冲击命中敌人时恢复 11.5 点元素能量",
        "implementation": "gi_simulator.skills.varesa.mechanics:after_hit",
    },
    {
        "id": "character:varesa.c4",
        "name": CONSTELLATION_NAMES["c4"],
        "phase": "before_hit",
        "condition": "解锁 4 命，施放元素爆发时按是否处于炽热激情或极限驱动分支",
        "effect": "不处于时获得 15 秒「精进勇猛」，使下次坠地冲击提高 500% 攻击力（上限 20000）的伤害；处于时本次元素爆发（含大火山崩落）伤害提升 100%",
        "implementation": "gi_simulator.skills.varesa.mechanics:before_hit",
    },
    {
        "id": "character:varesa.c6",
        "name": CONSTELLATION_NAMES["c6"],
        "phase": "before_hit",
        "condition": "解锁 6 命",
        "effect": "进入极限驱动状态恢复 30 点元素能量；下落攻击坠地冲击与元素爆发暴击率 +10%、暴击伤害 +100%（长按/突驰烈进回满夜魂未实现）",
        "implementation": "gi_simulator.skills.varesa.mechanics:before_hit",
    },
)

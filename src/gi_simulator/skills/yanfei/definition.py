"""烟绯：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import YANFEI
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = YANFEI.character_id
ENERGY_MAX = 80

NORMAL_NAME = "火漆制印"
SKILL_NAME = "丹书立约"
BURST_NAME = "凭此结契"
A1_NAME = "关联条款"
A4_NAME = "法兽灼眼"
A3_NAME = "博闻强记"
C1_NAME = "占理不饶人"
C2_NAME = "最终解释权"
C3_NAME = "真火炼宝印"
C4_NAME = "丹书金铁券"
C5_NAME = "遵法切结书"
C6_NAME = "是额外条款"
SEAL_NAME = "丹火印"
SCARLET_BRILLIANCE_NAME = "灼灼"

DEFINITION = CharacterDefinition.for_character(
    YANFEI,
    {
        "normal_attack_1": DamageComponent("combat1", "param1", "pyro", "attack", "normal"),
        "normal_attack_2": DamageComponent("combat1", "param2", "pyro", "attack", "normal"),
        "normal_attack_3": DamageComponent("combat1", "param3", "pyro", "attack", "normal"),
        "charged_attack_0": DamageComponent("combat1", "param4", "pyro", "attack", "charged", name=f"{NORMAL_NAME} · 重击伤害（0 枚{SEAL_NAME}）"),
        "charged_attack_1": DamageComponent("combat1", "param5", "pyro", "attack", "charged", name=f"{NORMAL_NAME} · 重击伤害（1 枚{SEAL_NAME}）"),
        "charged_attack_2": DamageComponent("combat1", "param6", "pyro", "attack", "charged", name=f"{NORMAL_NAME} · 重击伤害（2 枚{SEAL_NAME}）"),
        "charged_attack_3": DamageComponent("combat1", "param7", "pyro", "attack", "charged", name=f"{NORMAL_NAME} · 重击伤害（3 枚{SEAL_NAME}）"),
        "charged_attack_4": DamageComponent("combat1", "param8", "pyro", "attack", "charged", name=f"{NORMAL_NAME} · 重击伤害（4 枚{SEAL_NAME}）"),
        "plunge_collision": DamageComponent("combat1", "param16", "pyro", "attack", "plunge"),
        "low_plunge": DamageComponent("combat1", "param17", "pyro", "attack", "plunge"),
        "high_plunge": DamageComponent("combat1", "param18", "pyro", "attack", "plunge"),
        "skill": DamageComponent("combat2", "param1", "pyro", "attack", "skill"),
        "burst": DamageComponent("combat3", "param1", "pyro", "attack", "burst"),
        "a4_blazing_eye": DamageComponent(
            None,
            None,
            "pyro",
            "attack",
            "charged",
            fixed_multiplier=80,
            name=A4_NAME,
        ),
    },
    talent_upgrades={"combat2": 3, "combat3": 5},
    extra_parameters={
        "seal_stam_reduction": ("combat1", "param15"),
        "seal_duration": ("combat1", "param19"),
        "skill_cooldown": ("combat2", "param2"),
        "burst_charged_bonus": ("combat3", "param2"),
        "burst_duration": ("combat3", "param3"),
        "burst_seal_interval": ("combat3", "param4"),
        "burst_cooldown": ("combat3", "param5"),
        "burst_energy": ("combat3", "param6"),
    },
)

TALENT_NAMES = {
    "combat1": NORMAL_NAME,
    "combat2": SKILL_NAME,
    "combat3": BURST_NAME,
    "passive1": A1_NAME,
    "passive2": A4_NAME,
    "passive3": A3_NAME,
}
CONSTELLATION_NAMES = {
    "c1": C1_NAME,
    "c2": C2_NAME,
    "c3": C3_NAME,
    "c4": C4_NAME,
    "c5": C5_NAME,
    "c6": C6_NAME,
}
TERMS = {
    SEAL_NAME: ("talents", "combat1"),
    SCARLET_BRILLIANCE_NAME: ("talents", "combat3"),
}

# 机制与命座常量（帧数、ICD 与产球参考 gcsim internal/characters/yanfei/）
BASE_MAX_SEALS = 3
C6_EXTRA_SEALS = 1
SEAL_DURATION = 10.0
SEAL_DURATION_FRAMES = 600

NORMAL_TRAVEL_DEFAULT = 10
NORMAL_HITMARKS = {
    "normal_attack_1": 12,
    "normal_attack_2": 16,
    "normal_attack_3": 37,
}

CHARGE_HITMARK = 63
CHARGE_WINDUP_FRAMES = 16  # 紧接其他动作时缩短 16 帧前摇（待机或切人首动不缩短）

SKILL_HITMARK = 32
SKILL_PARTICLES = 3
SKILL_PARTICLE_ICD_FRAMES = 12  # gcsim 0.2 秒内置冷却

BURST_HITMARK = 24
BURST_DURATION = 15.0
BURST_DURATION_FRAMES = 900
BURST_SEAL_INTERVAL_FRAMES = 60
BURST_SEAL_LAST_FRAME = 900

A1_PYRO_BONUS_PER_SEAL = 5.0
A1_DURATION = 6.0

A4_MULTIPLIER = 80.0
A4_DELAY_FRAMES = 10

C2_CRIT_RATE_BONUS = 20.0

C4_SHIELD_HP_PERCENT = 0.45
C4_SHIELD_DURATION = 15.0
C4_SHIELD_KEY = "yanfei.c4_shield"

TRAVEL_PARAMS = frozenset(("travel",))

MECHANISMS = (
    {
        "id": "character:yanfei.normal_attack",
        "name": f"{NORMAL_NAME}·普通攻击与丹火印",
        "phase": "action / after_hit",
        "condition": "烟绯在前台时普通攻击命中敌人",
        "effect": "赋予 1 枚丹火印（上限 3 枚，6 命 4 枚），刷新持续时间 10 秒；退场时清除。",
        "implementation": "gi_simulator.skills.yanfei.mechanics:after_hit",
    },
    {
        "id": "character:yanfei.charged_attack",
        "name": f"{NORMAL_NAME}·重击",
        "phase": "action",
        "condition": "施放重击",
        "effect": "消耗全部丹火印，按层数（0~4）选用对应倍率造成火元素范围伤害；连续动作衔接时缩短 16 帧前摇。体力消耗降低不模拟。",
        "implementation": "gi_simulator.skills.yanfei.mechanics:cast_charged_attack",
    },
    {
        "id": "character:yanfei.skill",
        "name": SKILL_NAME,
        "phase": "action / after_hit",
        "condition": "施放元素战技并命中敌人",
        "effect": "第 0 帧锁面板、第 32 帧造成火元素范围伤害，命中后赋予最大数量丹火印并产出 3 颗火元素微粒。",
        "implementation": "gi_simulator.skills.yanfei.mechanics:cast_skill",
    },
    {
        "id": "character:yanfei.burst",
        "name": BURST_NAME,
        "phase": "action / buffs / periodic",
        "condition": "施放元素爆发",
        "effect": "第 0 帧锁面板、第 24 帧造成火元素范围伤害并赋予最大数量丹火印；开启持续 15 秒的「灼灼」状态，提高重击伤害并每 1 秒赋予 1 枚丹火印；退场时移除。",
        "implementation": "gi_simulator.skills.yanfei.mechanics:cast_burst",
    },
    {
        "id": "character:yanfei.a1",
        "name": A1_NAME,
        "phase": "action / buffs",
        "condition": "解锁突破一，重击消耗丹火印",
        "effect": "每消耗 1 枚丹火印提高 5% 火元素伤害加成，持续 6 秒；再次施放重击时移除原有效果并重新计算。",
        "implementation": "gi_simulator.skills.yanfei.mechanics:collect_buffs",
    },
    {
        "id": "character:yanfei.a4",
        "name": A4_NAME,
        "phase": "after_hit",
        "condition": "解锁突破四，烟绯前台重击造成暴击",
        "effect": "10 帧后额外造成一次 80% 攻击力的火元素范围伤害（视为重击伤害，独立附着）。",
        "implementation": "gi_simulator.skills.yanfei.mechanics:after_hit",
    },
    {
        "id": "character:yanfei.a3",
        "name": A3_NAME,
        "phase": "not_modeled",
        "condition": "解锁探索天赋",
        "effect": "在小地图上显示璃月区域特产位置，战斗模拟不涉及。",
        "implementation": "gi_simulator.skills.yanfei.mechanics:build_effects",
    },
    {
        "id": "character:yanfei.c1",
        "name": C1_NAME,
        "phase": "not_modeled",
        "condition": "解锁 1 命",
        "effect": "咏唱抗打断与额外降低 10% 重击体力消耗；体力和抗打断在战斗模拟中不建模。",
        "implementation": "gi_simulator.skills.yanfei.mechanics:build_effects",
    },
    {
        "id": "character:yanfei.c2",
        "name": C2_NAME,
        "phase": "buffs",
        "condition": "解锁 2 命且敌人生命值低于 50%（显式输入 enemy_below_half_hp）",
        "effect": "重击暴击率提高 20%。按帧战斗无敌人血量变化，默认不触发。",
        "implementation": "gi_simulator.skills.yanfei.mechanics:collect_buffs",
    },
    {
        "id": "character:yanfei.c3",
        "name": C3_NAME,
        "phase": "talent_upgrade",
        "condition": "解锁 3 命",
        "effect": f"{SKILL_NAME}技能等级提高 3 级。",
        "implementation": "gi_simulator.skills.yanfei.mechanics:cast_skill",
    },
    {
        "id": "character:yanfei.c4",
        "name": C4_NAME,
        "phase": "action",
        "condition": "解锁 4 命并施放元素爆发",
        "effect": "生成吸收量等于生命值上限 45% 的火元素护盾，持续 15 秒（对火元素伤害 250% 吸收）。",
        "implementation": "gi_simulator.skills.yanfei.mechanics:cast_burst",
    },
    {
        "id": "character:yanfei.c5",
        "name": C5_NAME,
        "phase": "talent_upgrade",
        "condition": "解锁 5 命",
        "effect": f"{BURST_NAME}技能等级提高 3 级。",
        "implementation": "gi_simulator.skills.yanfei.mechanics:cast_burst",
    },
    {
        "id": "character:yanfei.c6",
        "name": C6_NAME,
        "phase": "state",
        "condition": "解锁 6 命",
        "effect": "丹火印上限增加 1 枚（至 4 枚）。",
        "implementation": "gi_simulator.skills.yanfei.mechanics:max_seals",
    },
)

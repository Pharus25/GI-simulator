"""多莉：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import DORI
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = DORI.character_id

DEFINITION = CharacterDefinition.for_character(
    DORI,
    {
        "normal_attack_1": DamageComponent("combat1", "param1", "none", "attack", "normal"),
        "normal_attack_2_hit_1": DamageComponent("combat1", "param2", "none", "attack", "normal"),
        "normal_attack_2_hit_2": DamageComponent("combat1", "param3", "none", "attack", "normal"),
        "normal_attack_3": DamageComponent("combat1", "param4", "none", "attack", "normal"),
        "charged_attack": DamageComponent("combat1", "param5", "none", "attack", "charged"),
        "charged_attack_final": DamageComponent("combat1", "param6", "none", "attack", "charged"),
        "plunge_collision": DamageComponent("combat1", "param9", "none", "attack", "plunge"),
        "low_plunge": DamageComponent("combat1", "param10", "none", "attack", "plunge"),
        "high_plunge": DamageComponent("combat1", "param11", "none", "attack", "plunge"),
        "skill_shot": DamageComponent("combat2", "param1", "electro", "attack", "skill"),
        "skill_after_sales": DamageComponent("combat2", "param2", "electro", "attack", "skill"),
        "burst_connector": DamageComponent("combat3", "param1", "electro", "attack", "burst"),
        "c2_jinni_toop": DamageComponent(
            None,
            None,
            "electro",
            "attack",
            None,
            fixed_multiplier=50.0,
            name="特许经营 · 镇灵炮",
        ),
    },
    talent_upgrades={"combat3": 3, "combat2": 5},
    extra_parameters={
        "skill_cooldown": ("combat2", "param3"),
        "burst_heal_percent": ("combat3", "param2"),
        "burst_heal_flat": ("combat3", "param3"),
        "burst_energy_regen": ("combat3", "param4"),
        "burst_duration": ("combat3", "param5"),
        "burst_cooldown": ("combat3", "param6"),
        "burst_energy": ("combat3", "param7"),
    },
)

TALENT_NAMES = {
    "combat1": "妙显剑舞·改",
    "combat2": "镇灵之灯·烦恼解决炮",
    "combat3": "卡萨扎莱宫的无微不至",
    "passive1": "披沙沥金",
    "passive2": "利上加利",
}
CONSTELLATION_NAMES = {
    "c1": "追加投资",
    "c2": "特许经营",
    "c3": "百巧千奇",
    "c4": "酌盈剂虚",
    "c5": "物超所值",
    "c6": "漫掷万镒",
}
TERMS = {
    "灯中幽精": ("talents", "combat3"),
    "断除烦恼炮": ("talents", "combat2"),
    "售后服务弹": ("talents", "combat2"),
}

SKILL_NAME = TALENT_NAMES["combat2"]
BURST_NAME = TALENT_NAMES["combat3"]
A1_NAME = TALENT_NAMES["passive1"]
A4_NAME = TALENT_NAMES["passive2"]
C1_NAME = CONSTELLATION_NAMES["c1"]
C2_NAME = CONSTELLATION_NAMES["c2"]
C4_NAME = CONSTELLATION_NAMES["c4"]
C6_NAME = CONSTELLATION_NAMES["c6"]

# 战技常量
SKILL_AFTER_SALES_COUNT = 2
C1_EXTRA_ROUNDS = 1
SKILL_RELEASE_FRAME = 16
SKILL_DEFAULT_TRAVEL_FRAMES = 10
SKILL_AFTER_SALES_DELAYS = (46, 59, 59)
SKILL_PARTICLES = 2
SKILL_PARTICLE_GATE_FRAMES = 90  # gcsim AddStatus 1.5 秒，StatusIsActive 判断

# 突破一：披沙沥金
A1_COOLDOWN_REDUCTION_FRAMES = 60  # 1 秒
A1_ICD_FRAMES = 180  # gcsim AddStatus 3 秒，StatusIsActive 判断

# 突破四：利上加利
A4_ENERGY_PER_100_ER = 5.0
A4_ENERGY_CAP = 15.0

# 爆发：卡萨扎莱宫的无微不至
BURST_ENERGY_CONSUME_FRAME = 4
BURST_JINNI_START_FRAME = 11
BURST_DURATION_FRAMES = 720  # 本地持续时间 12 秒
BURST_CONNECTOR_FIRST_FRAME = 28
BURST_CONNECTOR_INTERVAL_FRAMES = 24
# 本地持续时间 12 秒；gcsim 的 32 跳连接伤害来自实测，保留 32 次。
BURST_CONNECTOR_TICKS = 32
BURST_HEAL_FIRST_FRAME = 11
BURST_HEAL_INTERVAL_FRAMES = 120
BURST_HEAL_TICKS = 6
BURST_SELF_AURA_ICD_FRAMES = 180  # gcsim: F > last + 180
BURST_SELF_AURA_DURATION_FRAMES = 570  # gcsim 9.5 秒
BURST_SELF_AURA_NEW_UNITS = 0.8  # gcsim 无自身附着时 20/25
BURST_SELF_AURA_REFRESH_UNITS = 1.0  # gcsim 已有自身附着时 25/25

# 命座常量
C2_DEFAULT_TRAVEL_FRAMES = 10
C4_DURATION_SECONDS = 48 / 60
C4_HEAL_BONUS_THRESHOLD = 0.5
C4_INCOMING_HEAL_BONUS = 50.0
C4_ENERGY_THRESHOLD = 0.5
C4_ER_BONUS = 30.0
C6_INFUSION_DURATION_SECONDS = 3.0  # 按本地描述 3 秒（180 帧）；gcsim 写 228 帧
C6_INFUSION_FRAMES = 180
C6_HEAL_HP_PERCENT = 4.0
C6_HEAL_ICD_FRAMES = 6  # gcsim AddStatus 0.1 秒，StatusIsActive 判断

MECHANISMS = (
    {
        "id": "character:dori.skill_after_sales",
        "name": f"{SKILL_NAME} · 售后服务弹",
        "phase": "action",
        "condition": "断除烦恼炮命中敌人后（1 命额外增加 1 枚）",
        "effect": "于命中后第 46、59 帧（1 命再加第 59 帧）命中售后服务弹，命中当帧快照，与断除烦恼炮共用战技附着冷却",
        "implementation": "gi_simulator.skills.dori.battle:battle_adapter",
    },
    {
        "id": "character:dori.burst_jinni",
        "name": f"{BURST_NAME} · 灯中幽精",
        "phase": "periodic",
        "condition": "施放元素爆发，第 11 帧召唤灯中幽精（场上同时至多存在一个）",
        "effect": "第 11 帧起每 2 秒共 6 次为当前场上角色恢复生命值（实时生命上限、施放时快照治疗加成）与固定元素能量（不受充能影响）；第 28 帧起每 24 帧共 32 次造成连接雷伤（施放时快照，180 帧独立附着冷却）并使场上角色每角色 180 帧限频附着雷元素",
        "implementation": "gi_simulator.skills.dori.battle:battle_adapter",
    },
    {
        "id": "character:dori.a1",
        "name": A1_NAME,
        "phase": "on_event",
        "condition": "突破等级 ≥ 1，灯中幽精存在期间，当前场上角色触发感电、月感电、超导、星超导、超载、原激化、超激化、超绽放、雷扩散或雷结晶",
        "effect": "战技冷却时间缩短 1 秒，每 3 秒至多触发一次",
        "implementation": "gi_simulator.skills.dori.battle:battle_adapter",
    },
    {
        "id": "character:dori.a4",
        "name": A4_NAME,
        "phase": "after_hit",
        "condition": "突破等级 ≥ 4，每次施放战技的断除烦恼炮或售后服务弹首次命中敌人",
        "effect": "按该攻击快照的元素充能效率每 100% 恢复 5 点元素能量，至多 15 点",
        "implementation": "gi_simulator.skills.dori.battle:battle_adapter",
    },
    {
        "id": "character:dori.c1",
        "name": C1_NAME,
        "phase": "action",
        "condition": "命之座 ≥ 1 命",
        "effect": "断除烦恼炮命中后产生的售后服务弹增加 1 枚（共 3 枚）",
        "implementation": "gi_simulator.skills.dori.mechanics:build_effects",
    },
    {
        "id": "character:dori.c2",
        "name": C2_NAME,
        "phase": "periodic",
        "condition": "命之座 ≥ 2 命，灯中幽精治疗相连角色时",
        "effect": "从该角色处发射镇灵炮，造成 50% 攻击力雷元素伤害（出手时快照，10 帧后命中，独立附着冷却，无天赋伤害类型）",
        "implementation": "gi_simulator.skills.dori.battle:battle_adapter",
    },
    {
        "id": "character:dori.c4",
        "name": C4_NAME,
        "phase": "periodic",
        "condition": "命之座 ≥ 4 命，每次连接伤害判定时检查当前场上角色",
        "effect": "生命值低于 50% 时受治疗加成 +50%，能量低于 50% 时元素充能效率 +30%，持续 48 帧并在每跳刷新",
        "implementation": "gi_simulator.skills.dori.battle:battle_adapter",
    },
    {
        "id": "character:dori.c6",
        "name": C6_NAME,
        "phase": "action",
        "condition": "命之座 ≥ 6 命，施放战技后 3 秒内",
        "effect": "获得雷元素附魔；普攻开始与命中时附魔均有效且多莉在场时，命中为全队恢复多莉生命值上限 4% 的生命值，每 0.1 秒至多一次",
        "implementation": "gi_simulator.skills.dori.hooks:combat_hooks",
    },
)

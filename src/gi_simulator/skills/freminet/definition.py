"""菲米尼：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import FREMINET
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = FREMINET.character_id
ENERGY_MAX = 60

NORMAL_NAME = "洑流剑"
SKILL_NAME = "浮冰增压"
BURST_NAME = "猎影潜袭"
A1_NAME = "饱和深潜"
A4_NAME = "并流式冷凝机关"
A3_NAME = "深水引航"
C1_NAME = "深水与泡沫之梦"
C2_NAME = "企鹅与丰渥之国"
C3_NAME = "洑流与白砂之歌"
C4_NAME = "雪月与芦笛之舞"
C5_NAME = "炉火与欢笑之夜"
C6_NAME = "梦晓与决意之刻"

PERS_TIME_TERM = "佩伊刻计"
STALKING_TERM = "潜猎模式"
PRESSURE_TERM = "高压粉碎"
FROST_TERM = "霜寒"
SPIRITBREATH_TERM = "灵息之刺"

DEFINITION = CharacterDefinition.for_character(
    FREMINET,
    {
        "normal_attack_1": DamageComponent("combat1", "param1", "none", "attack", "normal"),
        "normal_attack_2": DamageComponent("combat1", "param2", "none", "attack", "normal"),
        "normal_attack_3": DamageComponent("combat1", "param3", "none", "attack", "normal"),
        "normal_attack_4": DamageComponent("combat1", "param4", "none", "attack", "normal"),
        "charged_attack": DamageComponent("combat1", "param5", "none", "attack", "charged"),
        "charged_attack_final": DamageComponent("combat1", "param6", "none", "attack", "charged"),
        "plunge_collision": DamageComponent("combat1", "param9", "none", "attack", "plunge"),
        "low_plunge": DamageComponent("combat1", "param10", "none", "attack", "plunge"),
        "high_plunge": DamageComponent("combat1", "param11", "none", "attack", "plunge"),
        "skill_upward_thrust": DamageComponent(
            "combat2", "param1", "cryo", "attack", "skill", name=f"{SKILL_NAME}·上挑攻击"
        ),
        "skill_spiritbreath_thorn": DamageComponent(
            "combat2", "param2", "cryo", "attack", "skill", name=f"{SKILL_NAME}·{SPIRITBREATH_TERM}"
        ),
        "skill_frost": DamageComponent(
            "combat2", "param3", "cryo", "attack", "skill", name=f"{SKILL_NAME}·{FROST_TERM}"
        ),
        "skill_pressure_lv0_cryo": DamageComponent(
            "combat2", "param4", "cryo", "attack", "skill", name=f"{SKILL_NAME}·零阶{PRESSURE_TERM}"
        ),
        "skill_pressure_lv1_cryo": DamageComponent(
            "combat2", "param5", "cryo", "attack", "skill", name=f"{SKILL_NAME}·一阶{PRESSURE_TERM}（冰）"
        ),
        "skill_pressure_lv1_phys": DamageComponent(
            "combat2", "param6", "none", "attack", "skill", name=f"{SKILL_NAME}·一阶{PRESSURE_TERM}（物理）"
        ),
        "skill_pressure_lv2_cryo": DamageComponent(
            "combat2", "param7", "cryo", "attack", "skill", name=f"{SKILL_NAME}·二阶{PRESSURE_TERM}（冰）"
        ),
        "skill_pressure_lv2_phys": DamageComponent(
            "combat2", "param8", "none", "attack", "skill", name=f"{SKILL_NAME}·二阶{PRESSURE_TERM}（物理）"
        ),
        "skill_pressure_lv3_cryo": DamageComponent(
            "combat2", "param9", "cryo", "attack", "skill", name=f"{SKILL_NAME}·三阶{PRESSURE_TERM}（冰）"
        ),
        "skill_pressure_lv3_phys": DamageComponent(
            "combat2", "param10", "none", "attack", "skill", name=f"{SKILL_NAME}·三阶{PRESSURE_TERM}（物理）"
        ),
        "skill_pressure_lv4_phys": DamageComponent(
            "combat2", "param11", "none", "attack", "skill", name=f"{SKILL_NAME}·四阶{PRESSURE_TERM}"
        ),
        "burst": DamageComponent("combat3", "param1", "cryo", "attack", "burst"),
    },
    talent_upgrades={"combat1": 3, "combat2": 5},
    extra_parameters={
        "skill_cooldown": ("combat2", "param12"),
        "spiritbreath_interval": ("combat2", "param13"),
        "burst_duration": ("combat3", "param2"),
        "burst_cooldown": ("combat3", "param3"),
        "burst_energy": ("combat3", "param4"),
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
    PERS_TIME_TERM: ("talents", "combat2"),
    STALKING_TERM: ("talents", "combat3"),
    PRESSURE_TERM: ("talents", "combat2"),
    FROST_TERM: ("talents", "combat2"),
    SPIRITBREATH_TERM: ("talents", "combat2"),
}

# 机制与命座常量（帧数、快照与产球参考 gcsim internal/characters/freminet/）
PERS_TIME_DURATION = 10.0  # 600 帧（游戏内佩伊刻计持续时间）
STALKING_DURATION = 10.0  # 600 帧（combat3 param2）
STALKING_SKILL_CD_REDUCTION = 0.70  # 潜猎模式下战技冷却缩短 70%
STALKING_FROST_MULTIPLIER = 2.0  # 潜猎模式下霜寒伤害为原本的 200%

MAX_SKILL_STACKS = 4
NORMAL_HITMARKS = {
    "normal_attack_1": 26,
    "normal_attack_2": 23,
    "normal_attack_3": 31,
    "normal_attack_4": 42,
}
FROST_DELAY_FRAMES = {
    "normal_attack_1": 10,
    "normal_attack_2": 9,
    "normal_attack_3": 10,
    "normal_attack_4": 10,
}

SPIRITBREATH_DELAY_FRAMES = 62
SPIRITBREATH_GATE_FRAMES = 540  # gcsim AddStatus 9 秒，StatusIsActive 判断

SKILL_PARTICLES = 2.0
SKILL_PARTICLES_BURST = 1.0
SKILL_PARTICLE_GATE_FRAMES = 18  # gcsim AddStatus 0.3 秒，StatusIsActive 判断

A1_COOLDOWN_REDUCTION_FRAMES = 60  # 1 秒
A4_PRESSURE_DMG_BONUS = 40.0
A4_DURATION = 5.0

C1_PRESSURE_CRIT_RATE = 15.0
C2_ENERGY_BASE = 2.0
C2_ENERGY_LV4 = 3.0
C4_ATK_PER_STACK = 9.0
C4_MAX_STACKS = 2
C6_CD_PER_STACK = 12.0
C6_MAX_STACKS = 3
C4_C6_DURATION = 6.0
C4_C6_ICD_FRAMES = 18  # gcsim internal/characters/freminet/cons.go:73,77（AddStatus 18 帧，StatusIsActive 判断）

PRESSURE_KEYS = frozenset((
    "skill_pressure_lv0_cryo",
    "skill_pressure_lv1_cryo",
    "skill_pressure_lv1_phys",
    "skill_pressure_lv2_cryo",
    "skill_pressure_lv2_phys",
    "skill_pressure_lv3_cryo",
    "skill_pressure_lv3_phys",
    "skill_pressure_lv4_phys",
))

MECHANISMS = (
    {
        "id": "character:freminet.skill.pers_time",
        "name": f"{SKILL_NAME} · {PERS_TIME_TERM}",
        "phase": "action",
        "condition": "未处于佩伊刻计状态时施放元素战技",
        "effect": "造成冰元素上挑攻击伤害，进入持续 10 秒的佩伊刻计状态（0 阶压力）；4 阶时普攻替换为高压粉碎并重置普攻段数；到期时清零压力阶级",
        "implementation": "gi_simulator.skills.freminet.mechanics:build_effects",
    },
    {
        "id": "character:freminet.skill.frost",
        "name": f"{SKILL_NAME} · {FROST_TERM}",
        "phase": "action",
        "condition": "处于佩伊刻计状态时进行普通攻击（0～3 阶）",
        "effect": "立即提升 1 阶压力阶级（潜猎模式下额外提升 1 阶），并在普攻命中后释放视为元素战技伤害的冰元素霜寒（与战技共用附着冷却）",
        "implementation": "gi_simulator.skills.freminet.mechanics:build_effects",
    },
    {
        "id": "character:freminet.skill.shattering_pressure",
        "name": f"{SKILL_NAME} · {PRESSURE_TERM}",
        "phase": "action",
        "condition": "处于佩伊刻计状态时再次施放元素战技，或 4 阶时进行普通攻击",
        "effect": "依 0～4 阶压力阶级造成冰元素及/或物理战技伤害，并移除佩伊刻计状态",
        "implementation": "gi_simulator.skills.freminet.mechanics:build_effects",
    },
    {
        "id": "character:freminet.skill.spiritbreath_thorn",
        "name": f"{SKILL_NAME} · {SPIRITBREATH_TERM}",
        "phase": "action",
        "condition": "上挑攻击后，距上次灵息之刺已达 9 秒间隔",
        "effect": "第 62 帧快照并命中，造成 0 元素量的芒性冰元素战技伤害",
        "implementation": "gi_simulator.skills.freminet.battle:battle_adapter",
    },
    {
        "id": "character:freminet.skill.particles",
        "name": f"{SKILL_NAME} · 元素微粒",
        "phase": "battle",
        "condition": "上挑攻击命中或四阶高压粉碎命中，各自有 0.3 秒限频",
        "effect": "各自产生 2 个冰元素微粒；潜猎模式中改为各产生 1 个",
        "implementation": "gi_simulator.skills.freminet.battle:battle_adapter",
    },
    {
        "id": "character:freminet.burst.stalking",
        "name": f"{BURST_NAME} · {STALKING_TERM}",
        "phase": "action",
        "condition": "施放元素爆发",
        "effect": "重置元素战技冷却，进入持续 10 秒的潜猎模式（退场即解除）：战技冷却缩短 70%，普攻额外提升 1 阶，霜寒伤害为原本的 200%",
        "implementation": "gi_simulator.skills.freminet.mechanics:build_effects",
    },
    {
        "id": "character:freminet.a1.cooldown_reduction",
        "name": A1_NAME,
        "phase": "action",
        "condition": "突破等级 ≥ 1 且施放不足四阶的高压粉碎",
        "effect": "浮冰增压的冷却时间缩短 1 秒",
        "implementation": "gi_simulator.skills.freminet.battle:battle_adapter",
    },
    {
        "id": "character:freminet.a4.shatter_bonus",
        "name": A4_NAME,
        "phase": "before_hit",
        "snapshot": "live",
        "condition": "突破等级 ≥ 4 且菲米尼触发碎冰反应后的 5 秒内",
        "effect": "高压粉碎（冰元素与物理段）造成的伤害提高 40%",
        "implementation": "gi_simulator.skills.freminet.mechanics:before_hit",
    },
    {
        "id": "character:freminet.c1.pressure_crit_rate",
        "name": C1_NAME,
        "phase": "before_hit",
        "snapshot": "live",
        "condition": "命之座 ≥ 1 层",
        "effect": "高压粉碎的暴击率提高 15%",
        "implementation": "gi_simulator.skills.freminet.mechanics:before_hit",
    },
    {
        "id": "character:freminet.c2.energy",
        "name": C2_NAME,
        "phase": "action",
        "condition": "命之座 ≥ 2 层且施放高压粉碎",
        "effect": "恢复 2 点元素能量；四阶高压粉碎改为恢复 3 点",
        "implementation": "gi_simulator.skills.freminet.mechanics:build_effects",
    },
    {
        "id": "character:freminet.c4.reaction_atk",
        "name": C4_NAME,
        "phase": "buffs",
        "condition": "命之座 ≥ 4 层，菲米尼触发冰冻、碎冰、超导或星超导反应后 6 秒内（与六命共用 0.3 秒限频）",
        "effect": "攻击力提升 9%，至多叠加 2 层",
        "implementation": "gi_simulator.skills.freminet.mechanics:collect_buffs",
    },
    {
        "id": "character:freminet.c6.reaction_crit_damage",
        "name": C6_NAME,
        "phase": "buffs",
        "condition": "命之座 ≥ 6 层，菲米尼触发冰冻、碎冰、超导或星超导反应后 6 秒内（与四命共用 0.3 秒限频）",
        "effect": "暴击伤害提升 12%，至多叠加 3 层",
        "implementation": "gi_simulator.skills.freminet.mechanics:collect_buffs",
    },
    {
        "id": "character:freminet.a3.aquatic_stamina",
        "name": A3_NAME,
        "phase": "static",
        "condition": "水中探索",
        "effect": "水中耐力消耗降低 35%（非战斗探索效果，不模拟）",
        "implementation": "gi_simulator.skills.freminet.mechanics:build_effects",
    },
)

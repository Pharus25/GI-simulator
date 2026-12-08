"""重云：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import CHONGYUN
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = CHONGYUN.character_id
ENERGY_MAX = 40

NORMAL_NAME = "灭邪四式"
SKILL_NAME = "灵刃·重华叠霜"
BURST_NAME = "灵刃·云开星落"
A1_NAME = "吐纳真定"
A4_NAME = "追冰剑诀"
A3_NAME = "云游山海"
C1_NAME = "释凌咏冰"
C2_NAME = "周天运转"
C3_NAME = "云尽光生"
C4_NAME = "浮云霜天"
C5_NAME = "真道正理"
C6_NAME = "四灵捧圣"

DEFINITION = CharacterDefinition.for_character(
    CHONGYUN,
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
        "skill": DamageComponent("combat2", "param1", "cryo", "attack", "skill"),
        "a4_blade": DamageComponent(
            "combat2",
            "param1",
            "cryo",
            "attack",
            "skill",
            name=f"{A4_NAME}·灵刃",
        ),
        "burst_blade": DamageComponent("combat3", "param1", "cryo", "attack", "burst"),
        "c1_blade": DamageComponent(
            None,
            None,
            "cryo",
            "attack",
            None,
            fixed_multiplier=50,
            name=f"{C1_NAME}·冰之刃",
        ),
    },
    talent_upgrades={"combat3": 3, "combat2": 5},
    extra_parameters={
        "infusion_duration": ("combat2", "param2"),
        "skill_cooldown": ("combat2", "param3"),
        "field_duration": ("combat2", "param4"),
        "burst_cooldown": ("combat3", "param2"),
        "burst_energy": ("combat3", "param3"),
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
    "重华叠霜领域": ("talents", "combat2"),
}

# 机制与命座常量（帧数、快照与产球参考 gcsim internal/characters/chongyun/）
MELEE_WEAPONS = frozenset(("WEAPON_SWORD_ONE_HAND", "WEAPON_CLAYMORE", "WEAPON_POLE"))
CRYO_AURAS = frozenset(("cryo", "frozen"))

SKILL_HITMARK = 36
SKILL_COOLDOWN_FRAMES = 900  # 15 秒，自第 34 帧起算
FIELD_DURATION = 10.0
FIELD_DURATION_FRAMES = 600
FIELD_TICK_INTERVAL_FRAMES = 60  # 第 36 帧起每 60 帧刷新至第 636 帧（共 11 次），切人亦立即刷新
SKILL_PARTICLES = 4
SKILL_PARTICLE_ICD_FRAMES = 12  # 0.2 秒

# 突破一「吐纳真定」：领域内近战角色普通攻击攻速 +8%（gcsim 为常驻 StatMod，首段普攻即加速）。
A1_ATTACK_SPEED = 0.08

# 突破四「追冰剑诀」：自然到期 655 帧落地；重放战技替换旧领域时于 skillHitmark + 45 = 81 帧以旧快照落地。
A4_EXPIRY_DELAY_FRAMES = 655
A4_REPLACE_DELAY_FRAMES = SKILL_HITMARK + 45
A4_CRYO_SHRED = 10.0
A4_SHRED_DURATION = 8.0

BURST_COOLDOWN_FRAMES = 720  # 12 秒
BURST_BLADES = 3
BURST_BLADES_C6 = 4
BURST_HITMARKS = (50, 59, 67)
BURST_HITMARK_C6 = 77

# 一命「释凌咏冰」：普攻第 4 段释放 3 道冰之刃（50% 攻击力，无伤害类型，1U 无 ICD 非钝击）。
C1_BLADES = 3
C1_FIRST_HITMARK = 53
C1_BLADE_INTERVAL_FRAMES = 5

# 二命「周天运转」：领域内（不限武器类型）施放战技与爆发冷却时间减少 15%。
C2_COOLDOWN_REDUCTION = 0.15

# 四命「浮云霜天」：前台攻击命中受冰元素影响的敌人回复 1 点能量（2 秒冷却）。
# 注：本地命座描述与 gcsim 注释均为 1 点能量，但 gcsim 代码写为 2 点；本项目按本地描述取 1 点。
C4_ENERGY = 1.0
C4_ICD = 2.0
C4_ICD_FRAMES = 120

# 六命「四灵捧圣」：爆发对生命值百分比低于重云的敌人伤害 +15%，并额外召唤 1 柄灵刃。
C6_BURST_DMG_BONUS = 15.0

MECHANISMS = (
    {
        "id": "character:chongyun.skill",
        "name": f"{SKILL_NAME} · 重华叠霜领域",
        "phase": "action",
        "condition": "施放元素战技「灵刃·重华叠霜」",
        "effect": "造成 2U 冰元素战技伤害（第 0 帧锁面板，第 36 帧命中并产 4 颗冰微粒），并在第 36 帧展开持续 10 秒的重华叠霜领域。",
        "implementation": "gi_simulator.skills.chongyun.mechanics:cast_skill",
    },
    {
        "id": "character:chongyun.infusion",
        "name": f"{SKILL_NAME} · 冰元素附魔",
        "phase": "before_hit",
        "condition": "单手剑、双手剑或长柄武器角色处于重华叠霜领域及残留时间内，进行物理普通攻击、重击或下落攻击",
        "effect": "将物理伤害转化为冰元素伤害（优先级低于不可覆盖自身附魔与班尼特六命火附魔，高于刻晴雷附魔）。",
        "implementation": "gi_simulator.skills.chongyun.mechanics:before_hit",
    },
    {
        "id": "character:chongyun.a1",
        "name": f"突破一 · {A1_NAME}",
        "phase": "battle",
        "condition": "突破等级至少为 1，单手剑、双手剑或长柄武器角色处于重华叠霜领域及残留时间内",
        "effect": "普通攻击的攻击速度提升 8%（常驻效果，首段普攻即生效）。",
        "implementation": "gi_simulator.skills.chongyun.battle:battle_adapter",
    },
    {
        "id": "character:chongyun.a4",
        "name": f"突破四 · {A4_NAME}",
        "phase": "after_hit",
        "condition": "突破等级至少为 4，重华叠霜领域自然消失或因重放战技提前替换",
        "effect": "唤出灵刃造成 100% 战技倍率的 1U 冰元素战技伤害（锁定战技第 0 帧面板），命中使敌人冰元素抗性降低 10%，持续 8 秒。",
        "implementation": "gi_simulator.skills.chongyun.mechanics:after_hit",
    },
    {
        "id": "character:chongyun.burst",
        "name": f"{BURST_NAME} · 灵刃降落",
        "phase": "action",
        "condition": "施放元素爆发「灵刃·云开星落」",
        "effect": "依次召唤 3 柄（六命 4 柄）巨大灵刃，每柄造成独立附着的 1U 冰元素爆发伤害（实时读取面板）。",
        "implementation": "gi_simulator.skills.chongyun.mechanics:cast_burst",
    },
    {
        "id": "character:chongyun.c1",
        "name": f"一命 · {C1_NAME}",
        "phase": "action",
        "condition": "命之座至少为 1，施放普通攻击第四段",
        "effect": "向前方释放 3 道冰之刃（53 / 58 / 63 帧），每道造成 50% 攻击力的 1U 无附着冷却冰元素伤害（无伤害类型、非钝击）。",
        "implementation": "gi_simulator.skills.chongyun.mechanics:build_effects",
    },
    {
        "id": "character:chongyun.c2",
        "name": f"二命 · {C2_NAME}",
        "phase": "battle",
        "condition": "命之座至少为 2，处于重华叠霜领域及残留时间内的任意角色施放元素战技或元素爆发",
        "effect": "对应元素战技与元素爆发的冷却时间减少 15%（不限武器类型，与双风共鸣加算叠加）。",
        "implementation": "gi_simulator.skills.chongyun.battle:battle_adapter",
    },
    {
        "id": "character:chongyun.c4",
        "name": f"四命 · {C4_NAME}",
        "phase": "after_hit",
        "condition": "命之座至少为 4，重云在前台攻击命中处于冰元素影响（含冻结）下的敌人，且未处于 2 秒冷却",
        "effect": "重云恢复 1 点元素能量，进入 2 秒冷却。",
        "implementation": "gi_simulator.skills.chongyun.mechanics:after_hit",
    },
    {
        "id": "character:chongyun.c6",
        "name": f"六命 · {C6_NAME}",
        "phase": "before_hit",
        "condition": "命之座至少为 6，施放「灵刃·云开星落」",
        "effect": "额外召唤 1 柄灵刃（共 4 柄）；敌人生命值百分比低于重云时（显式输入 enemy_lower_hp_ratio），爆发伤害提升 15%。",
        "implementation": "gi_simulator.skills.chongyun.mechanics:before_hit",
    },
)

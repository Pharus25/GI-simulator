"""坎蒂丝：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import CANDACE
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = CANDACE.character_id

TALENT_NAMES = {"combat1": "流耀枪术·守势", "combat2": "圣仪·苍鹭庇卫", "combat3": "圣仪·灰鸰衒潮",
                "passive1": "流羽交护", "passive2": "漫沙陨穹"}
CONSTELLATION_NAMES = {"c1": "赤沙的归嗣", "c2": "贯月的耀锋", "c4": "守戍的誓命", "c6": "衍溢的汐潮"}
TERMS = {"赤冕祝祷": ("talents", "combat3"), "水波冲击": ("talents", "combat3"), "衍潮冲击": ("constellations", "c6")}

NORMAL_NAME = TALENT_NAMES["combat1"]
SKILL_NAME = TALENT_NAMES["combat2"]
BURST_NAME = TALENT_NAMES["combat3"]
A1_NAME = TALENT_NAMES["passive1"]
A4_NAME = TALENT_NAMES["passive2"]
C1_NAME = CONSTELLATION_NAMES["c1"]
C2_NAME = CONSTELLATION_NAMES["c2"]
C4_NAME = CONSTELLATION_NAMES["c4"]
C6_NAME = CONSTELLATION_NAMES["c6"]
CROWN_NAME = "赤冕祝祷"
OVERFLOW_NAME = "衍潮冲击"

C6_OVERFLOW_PERCENT = 15.0  # 生命值上限的 15%

DEFINITION = CharacterDefinition.for_character(CANDACE, {
    "normal_attack_1": DamageComponent("combat1", "param1", "none", "attack", "normal"),
    "normal_attack_2": DamageComponent("combat1", "param2", "none", "attack", "normal"),
    "normal_attack_3_hit_1": DamageComponent("combat1", "param3", "none", "attack", "normal"),
    "normal_attack_3_hit_2": DamageComponent("combat1", "param4", "none", "attack", "normal"),
    "normal_attack_4": DamageComponent("combat1", "param5", "none", "attack", "normal"),
    "charged_attack": DamageComponent("combat1", "param6", "none", "attack", "charged"),
    "plunge_collision": DamageComponent("combat1", "param8", "none", "attack", "plunge"),
    "low_plunge": DamageComponent("combat1", "param9", "none", "attack", "plunge"),
    "high_plunge": DamageComponent("combat1", "param10", "none", "attack", "plunge"),
    "skill_tap": DamageComponent("combat2", "param3", "hydro", "hp", "skill"),
    "skill_charged": DamageComponent("combat2", "param4", "hydro", "hp", "skill"),
    "burst_initial": DamageComponent("combat3", "param1", "hydro", "hp", "burst"),
    "wave": DamageComponent("combat3", "param4", "hydro", "hp", "burst"),
    "overflow": DamageComponent(None, None, "hydro", "hp", "burst", fixed_multiplier=C6_OVERFLOW_PERCENT,
                                name=f"{C6_NAME} · {OVERFLOW_NAME}"),
}, talent_upgrades={"combat3": 3, "combat2": 5}, extra_parameters={
    "shield_hp_ratio": ("combat2", "param1"),
    "shield_flat": ("combat2", "param2"),
    "skill_tap_cooldown": ("combat2", "param5"),
    "skill_hold_cooldown": ("combat2", "param6"),
    "burst_duration": ("combat3", "param2"),
    "crown_damage_bonus": ("combat3", "param3"),
    "wave_count": ("combat3", "param5"),
    "burst_cooldown": ("combat3", "param6"),
    "burst_energy": ("combat3", "param7"),
})

# 能获得水元素附魔的武器类型（单手剑、双手剑、长柄武器）。
MELEE_WEAPONS = frozenset(("WEAPON_SWORD_ONE_HAND", "WEAPON_CLAYMORE", "WEAPON_POLE"))
INFUSION_DAMAGE_TYPES = frozenset(("normal", "charged", "plunge"))

# 战技
SKILL_TAP_HITMARK = 16
SKILL_HOLD_HITMARK = 91
# 突破一「流羽交护」：长按期间受击立即完成蓄力，动画与命中提前 55 帧（gcsim skill[perfect=1]）。
PERFECT_WINDUP_FRAMES = 55
SKILL_HOLD_COOLDOWN_START = 89
SKILL_TAP_PARTICLES = 2
SKILL_HOLD_PARTICLES = 3
PARTICLE_GATE_FRAMES = 30  # gcsim AddStatus 0.5 秒，StatusIsActive 判断

# 爆发：赤冕祝祷从命中帧开始计时；每 30 帧与切人时给场上近战角色附魔 60 帧（退场、爆发结束后残留到期为止）。
BURST_HITMARK = 33
INFUSION_INTERVAL_FRAMES = 30
INFUSION_DURATION_FRAMES = 60

C1_EXTRA_SECONDS = 3.0
A4_BONUS_PER_1000_HP = 0.5
C2_HP_PERCENT = 20.0
C2_DURATION = 15.0
C6_GATE_FRAMES = 138  # gcsim AddStatus 2.3 秒，StatusIsActive 判断

_MECHANICS = "gi_simulator.skills.candace.mechanics"
_BATTLE = "gi_simulator.skills.candace.battle"
MECHANISMS = (
    {"id": "character:candace.shield", "name": f"{SKILL_NAME} · 护盾", "phase": "action",
     "condition": "长按战技",
     "effect": "举盾期间获得只保护坎蒂丝的水元素护盾，到挥出攻击为止（gcsim 点按也给护盾，本地描述只有长按）",
     "implementation": f"{_MECHANICS}:shield_event"},
    {"id": "character:candace.a1", "name": A1_NAME, "phase": "action",
     "condition": "突破等级 ≥ 1，长按写作 skill_hold[perfect=1]（长按期间受到攻击）",
     "effect": "立即完成蓄力，攻击提前 55 帧打出",
     "implementation": f"{_BATTLE}:adjust_timing"},
    {"id": "character:candace.cast_hp", "name": "出手时的生命值上限", "phase": "before_hit",
     "condition": "战技、爆发、水波冲击与衍潮冲击命中",
     "effect": "基础伤害按出手时的生命值上限计算（gcsim 同）",
     "implementation": f"{_MECHANICS}:apply_cast_hp"},
    {"id": "character:candace.crown_infusion", "name": f"{CROWN_NAME} · 水元素附魔", "phase": "before_hit",
     "condition": "赤冕祝祷期间，当前场上的单手剑、双手剑、长柄武器角色",
     "effect": "普攻、重击、下落攻击转为水元素伤害，每 30 帧与登场时刷新 60 帧",
     "implementation": f"{_MECHANICS}:before_hit"},
    {"id": "character:candace.crown_bonus", "name": f"{CROWN_NAME} · 伤害加成", "phase": "before_hit",
     "snapshot": "live", "condition": "赤冕祝祷期间，角色的普通攻击造成元素伤害",
     "effect": "伤害提高 20%", "implementation": f"{_MECHANICS}:before_hit"},
    {"id": "character:candace.a4", "name": A4_NAME, "phase": "before_hit", "snapshot": "live",
     "condition": "突破等级 ≥ 4，赤冕祝祷期间，角色的普通攻击造成元素伤害",
     "effect": "坎蒂丝每 1000 点生命值上限使伤害提高 0.5%（命中时的生命值上限）",
     "implementation": f"{_MECHANICS}:before_hit"},
    {"id": "character:candace.wave", "name": f"{BURST_NAME} · 水波冲击", "phase": "party_switch",
     "condition": "赤冕祝祷期间角色登场，每次爆发至多 3 次",
     "effect": "登场后 1 帧造成基于坎蒂丝生命值上限的水元素伤害",
     "implementation": f"{_BATTLE}:battle_adapter"},
    {"id": "character:candace.c1", "name": C1_NAME, "phase": "action", "condition": "命之座 ≥ 1",
     "effect": "赤冕祝祷延长 3 秒", "implementation": f"{_MECHANICS}:crown_duration"},
    {"id": "character:candace.c2", "name": C2_NAME, "phase": "after_hit", "condition": "命之座 ≥ 2，战技命中敌人",
     "effect": "坎蒂丝生命值上限 +20%，持续 15 秒", "implementation": f"{_MECHANICS}:after_hit"},
    {"id": "character:candace.c4", "name": C4_NAME, "phase": "action", "condition": "命之座 ≥ 4",
     "effect": "长按战技的冷却时间与点按相同", "implementation": f"{_BATTLE}:adjust_timing"},
    {"id": "character:candace.c6", "name": C6_NAME, "phase": "observe_hit",
     "condition": "命之座 ≥ 6，赤冕祝祷期间，坎蒂丝以外的当前场上角色用普通攻击造成元素伤害",
     "effect": "1 帧后造成坎蒂丝生命值上限 15% 的水元素伤害（元素爆发伤害），每 2.3 秒至多一次",
     "implementation": f"{_BATTLE}:battle_adapter"},
)

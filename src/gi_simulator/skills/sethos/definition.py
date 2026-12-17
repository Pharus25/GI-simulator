"""赛索斯：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import SETHOS
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = SETHOS.character_id
ENERGY_MAX = 60

TALENT_NAMES = {"combat1": "王家苇箭术", "combat2": "古仪·鸣砂掣雷", "combat3": "秘仪·瞑光贯影",
                "passive1": "黑鸢的密喻", "passive2": "砂王的赐礼"}
CONSTELLATION_NAMES = {"c1": "封龛谒灵歌", "c2": "寂秘纸草经", "c4": "真念鸵羽集", "c6": "巡日塔门书"}
TERMS = {"贯影箭": ("talents", "combat1"), "寂想瞑影": ("talents", "combat3"), "瞑弦矢": ("talents", "combat3"),
         "热砂炫影": ("talents", "passive2")}

SKILL_NAME = TALENT_NAMES["combat2"]
BURST_NAME = TALENT_NAMES["combat3"]
A1_NAME = TALENT_NAMES["passive1"]
A4_NAME = TALENT_NAMES["passive2"]
C1_NAME = CONSTELLATION_NAMES["c1"]
C2_NAME = CONSTELLATION_NAMES["c2"]
C6_NAME = CONSTELLATION_NAMES["c6"]
SHADOW_NAME = "贯影箭"
STATE_NAME = "寂想瞑影"
DUSK_BOLT_NAME = "瞑弦矢"
HOT_SAND_NAME = "热砂炫影"

DEFINITION = CharacterDefinition.for_character(SETHOS, {
    "normal_attack_1": DamageComponent("combat1", "param1", "none", "attack", "normal"),
    "normal_attack_2_hit_1": DamageComponent("combat1", "param2", "none", "attack", "normal"),
    "normal_attack_2_hit_2": DamageComponent("combat1", "param3", "none", "attack", "normal"),
    "normal_attack_3": DamageComponent("combat1", "param4", "none", "attack", "normal"),
    "aimed_shot": DamageComponent("combat1", "param5", "none", "attack", "charged"),
    "charged_attack_1": DamageComponent("combat1", "param6", "electro", "attack", "charged"),
    "shadowpiercing_shot": DamageComponent("combat1", "param7", "electro", "attack", "charged"),
    "plunge_collision": DamageComponent("combat1", "param9", "none", "attack", "plunge"),
    "low_plunge": DamageComponent("combat1", "param10", "none", "attack", "plunge"),
    "high_plunge": DamageComponent("combat1", "param11", "none", "attack", "plunge"),
    "skill_hit": DamageComponent("combat2", "param1", "electro", "attack", "skill"),
}, talent_upgrades={"combat1": 3, "combat3": 5}, extra_parameters={
    "shadowpiercing_mastery": ("combat1", "param8"),
    "skill_energy": ("combat2", "param2"),
    "skill_cooldown": ("combat2", "param3"),
    "dusk_bolt_mastery": ("combat3", "param1"),
    "burst_duration": ("combat3", "param2"),
    "burst_cooldown": ("combat3", "param3"),
    "burst_energy": ("combat3", "param4"),
})

NORMAL_HITS = frozenset(("normal_attack_1", "normal_attack_2_hit_1", "normal_attack_2_hit_2", "normal_attack_3"))
AIMED_KEYS = frozenset(("aimed_shot", "charged_attack_1", "charged_attack"))

DEFAULT_TRAVEL = 10
TRAVEL_PARAMS = frozenset(("travel",))
AIM_START_FRAME = 16  # 起手（无蓄力瞄准射击的出手帧）；突破一最多把出手帧缩短到这里

SKILL_PARTICLES = 2
PARTICLE_GATE_FRAMES = 30  # gcsim AddStatus 0.5 秒，StatusIsActive 判断

# 突破一：每点能量缩短 0.285 秒蓄力，至多计入 20 点；一段蓄力消耗其 50%。
A1_SECONDS_PER_ENERGY = 0.285
A1_MAX_ENERGY = 20
A1_LEVEL_1_RATIO = 0.5

A4_MASTERY_RATIO = 7.0
A4_MAX_HITS = 4
A4_DURATION = 5.0
A4_INTERVAL = 15.0

C1_CRIT_RATE = 15.0
C2_ELECTRO_BONUS = 15.0
C2_MAX_STACKS = 2
C2_DURATION = 10.0
C6_INTERVAL = 15.0

_MECHANICS = "gi_simulator.skills.sethos.mechanics"
_BATTLE = "gi_simulator.skills.sethos.battle"
MECHANISMS = (
    {"id": "character:sethos.shadowpiercing_shot", "name": SHADOW_NAME, "phase": "before_hit",
     "condition": "二段蓄力瞄准射击（charged_attack）",
     "effect": "攻击力倍率之外另加基于元素精通的基础伤害；寂想瞑影期间无法瞄准射击",
     "implementation": f"{_MECHANICS}:before_hit"},
    {"id": "character:sethos.skill_energy", "name": f"{SKILL_NAME} · 恢复能量", "phase": "on_event",
     "condition": "战技命中触发感电、月感电、超导、星超导、超载、原激化、超激化或超绽放（雷元素攻击不会触发扩散）",
     "effect": "恢复 12 点元素能量，每次施放至多一次", "implementation": f"{_MECHANICS}:on_event"},
    {"id": "character:sethos.dusk_bolt", "name": DUSK_BOLT_NAME, "phase": "before_hit",
     "condition": "寂想瞑影持续期间普通攻击出手",
     "effect": "转为无法被附魔覆盖的雷元素重击伤害，并附加基于元素精通的基础伤害（按爆发等级）；退场解除",
     "implementation": f"{_MECHANICS}:before_hit"},
    {"id": "character:sethos.a1", "name": A1_NAME, "phase": "action", "condition": "突破等级 ≥ 1，瞄准射击",
     "effect": "每点能量缩短 0.285 秒蓄力（至多计入 20 点）；出手时消耗计入的能量（一段蓄力消耗 50%）",
     "implementation": f"{_BATTLE}:battle_adapter"},
    {"id": "character:sethos.a4", "name": A4_NAME, "phase": "before_hit",
     "condition": "突破等级 ≥ 4，贯影箭出手时持有热砂炫影",
     "effect": "基础伤害提升元素精通的 700%；首次命中 5 秒后或命中 4 枚后移除，首次命中 15 秒后重新获得",
     "implementation": f"{_MECHANICS}:before_hit"},
    {"id": "character:sethos.c1", "name": C1_NAME, "phase": "before_hit", "condition": "命之座 ≥ 1，贯影箭",
     "effect": "暴击率 +15%", "implementation": f"{_MECHANICS}:before_hit"},
    {"id": "character:sethos.c2", "name": C2_NAME, "phase": "buffs",
     "condition": "命之座 ≥ 2，瞄准射击消耗能量、战技恢复能量、施放爆发",
     "effect": "雷元素伤害加成 +15%，每种条件独立计时 10 秒，至多 2 层", "implementation": f"{_MECHANICS}:collect_buffs"},
    {"id": "character:sethos.c4", "name": CONSTELLATION_NAMES["c4"], "phase": "action", "condition": "命之座 ≥ 4",
     "effect": "需要同时命中 2 名及以上敌人，单目标模型中不会触发，未实现", "implementation": f"{_MECHANICS}:build_effects"},
    {"id": "character:sethos.c6", "name": C6_NAME, "phase": "after_hit",
     "condition": "命之座 ≥ 6 且突破等级 ≥ 1，贯影箭命中", "effect": "返还突破一消耗的能量，每 15 秒至多一次",
     "implementation": f"{_MECHANICS}:shadow_hit"},
)

"""诺艾尔：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import NOELLE
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = NOELLE.character_id
ENERGY_MAX = 60

NORMAL_NAME = "西风剑术·女仆"
SKILL_NAME = "护心铠"
BURST_NAME = "大扫除"
A1_NAME = "全心全意"
A4_NAME = "干净利落"
A3_NAME = "女仆的态度"
C1_NAME = "支援就交给我吧"
C2_NAME = "旋风女仆"
C3_NAME = "女仆不会受伤"
C4_NAME = "之后会扫干净的"
C5_NAME = "骑士团扫除专家"
C6_NAME = "要一尘不染才行"

DEFINITION = CharacterDefinition.for_character(
    NOELLE,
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
        "skill": DamageComponent("combat2", "param6", "geo", "defense", "skill"),
        "c4_shield_explode": DamageComponent(
            None, None, "geo", "attack", "skill", fixed_multiplier=400, name=f"{SKILL_NAME}·{C4_NAME}"
        ),
        "burst": DamageComponent("combat3", "param1", "geo", "attack", "burst"),
        "burst_skill": DamageComponent("combat3", "param2", "geo", "attack", "burst"),
    },
    talent_upgrades={"combat2": 3, "combat3": 5},
    extra_parameters={
        "shield_def_percent": ("combat2", "param1"),
        "heal_def_percent": ("combat2", "param2"),
        "heal_chance": ("combat2", "param3"),
        "skill_duration": ("combat2", "param4"),
        "skill_cooldown": ("combat2", "param5"),
        "shield_flat": ("combat2", "param7"),
        "heal_flat": ("combat2", "param8"),
        "burst_def_to_atk": ("combat3", "param3"),
        "burst_duration": ("combat3", "param4"),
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
TERMS = {}

SHIELD_KEY = f"character:{CHARACTER_ID}"
A1_SHIELD_KEY = f"character:{CHARACTER_ID}.a1"

# 机制与命座常量
# 按本地描述：护心铠治疗仅由诺艾尔的普通攻击与重击命中触发（gcsim 也将战技初始与爆发两段计入治疗）。
A1_DEF_RATIO = 4.0
A1_HP_THRESHOLD = 0.3
A1_DURATION = 20.0
A1_COOLDOWN = 60.0

A4_HIT_COUNT = 4
A4_CD_REDUCTION_FRAMES = 60
A4_ICD_FRAMES = 6  # 每 0.1 秒至多计数一次

C1_HEAL_CHANCE = 1.0
# 二命：重击体力消耗降低 20%（当前引擎不模拟体力消耗，仅保留常量与注释）。
C2_STAMINA_REDUCTION = 20
C2_CHARGED_DAMAGE_BONUS = 15
C4_ATK_MULTIPLIER = 400
C6_EXTRA_DEF_TO_ATK = 0.5
# 六命：每击倒 1 个敌人延长大扫除 1 秒，至多 10 秒（当前引擎不模拟击杀，按帧战斗支持 burst[extend=0..10]，默认 10，同 gcsim）。
C6_MAX_EXTEND_SECONDS = 10

# gcsim: dur := 900 + burstStart (burstStart = 80)
BURST_EXTRA_FRAMES = 80

CHARGED_PARAMS = frozenset(("final", "no_limit"))
BURST_PARAMS = frozenset(("extend",))

# 重击帧常量（gcsim charge.go）
CHARGE_BASE_WINDUP = 56
CHARGE_WINDUP_REDUCTIONS = {
    "normal_3": 11,
    "charged": 15,
    "plunge": 9,
    "dash": 12,
}
CHARGE_SPIN_HITMARK = 23
CHARGE_FINAL_DELAY = 13
CHARGE_FINAL_HITMARK = 26
CHARGE_FINAL_DURATION = 108
CHARGE_FINAL_TRANSITIONS = {
    "normal": 106,
    "charged": 108,
    "skill": 63,
    "burst": 63,
    "dash": 0,
    "jump": 0,
    "swap": 0,
    "walk": 103,
}

MECHANISMS = (
    {
        "id": "character:noelle.normal_attack",
        "name": f"{NORMAL_NAME}·普通攻击与重击",
        "phase": "action",
        "condition": "施放普通攻击（四段）、旋转重击/终结重击或下落攻击",
        "effect": "造成对应物理伤害；处于「大扫除」期间转为无法被附魔覆盖的岩元素伤害，且普攻/重击无附着冷却",
        "implementation": "gi_simulator.skills.noelle.mechanics:build_effects",
    },
    {
        "id": "character:noelle.skill",
        "name": SKILL_NAME,
        "phase": "action",
        "condition": "施放元素战技「护心铠」",
        "effect": "基于诺艾尔的防御力造成岩元素伤害（第 14 帧命中，不产球），并在施放时基于当时防御力为当前场上角色生成持续 12 秒的岩元素护盾（对全伤害 150% 吸收）",
        "implementation": "gi_simulator.skills.noelle.mechanics:cast_skill",
    },
    {
        "id": "character:noelle.skill_heal",
        "name": f"{SKILL_NAME}·命中治疗",
        "phase": "after_hit",
        "condition": "「护心铠」护盾存在期间，诺艾尔的普通攻击或重击命中敌人",
        "effect": "按技能等级对应几率（一命且处于「大扫除」时为 100%）为全队恢复基于诺艾尔防御力的生命值（按帧战斗使用战斗 RNG 抽样）",
        "implementation": "gi_simulator.skills.noelle.mechanics:after_hit",
    },
    {
        "id": "character:noelle.burst",
        "name": BURST_NAME,
        "phase": "action",
        "condition": "施放元素爆发「大扫除」",
        "effect": "第 24、65 帧造成两次岩元素爆发伤害；施放第 0 帧按非 Extra 防御力快照转化为攻击力提升（Extra 属性），并使普攻、重击、下落攻击转为无法被覆盖的岩元素伤害，退场保留",
        "implementation": "gi_simulator.skills.noelle.mechanics:cast_burst",
    },
    {
        "id": "character:noelle.a1",
        "name": A1_NAME,
        "phase": "on_health_events",
        "condition": "突破一，诺艾尔处于队伍后台且当前场上角色生命值跌破 30%（60 秒冷却）",
        "effect": "为当前场上角色生成吸收量等同于诺艾尔防御力 400%、持续 20 秒的岩元素护盾（本地战斗默认无敌方扣血，仅通过健康事件可触发）",
        "implementation": "gi_simulator.skills.noelle.mechanics:on_health_events",
    },
    {
        "id": "character:noelle.a4",
        "name": A4_NAME,
        "phase": "battle",
        "condition": "突破四，诺艾尔的普通攻击或重击命中敌人（每 0.1 秒至多计数一次）",
        "effect": "每累计命中 4 次，减少「护心铠」1 秒（60 帧）冷却时间",
        "implementation": "gi_simulator.skills.noelle.battle:battle_adapter",
    },
    {
        "id": "character:noelle.a3",
        "name": A3_NAME,
        "phase": "note",
        "condition": "固有天赋，完美烹饪防御类食物",
        "effect": "有 12% 概率获得 2 倍产出（当前引擎不模拟烹饪系统）",
        "implementation": "gi_simulator.skills.noelle.mechanics:build_effects",
    },
    {
        "id": "character:noelle.c1",
        "name": C1_NAME,
        "phase": "after_hit",
        "condition": "解锁一命，同时处于「大扫除」与「护心铠」状态",
        "effect": "「护心铠」的生命值回复触发几率提升至 100%",
        "implementation": "gi_simulator.skills.noelle.mechanics:after_hit",
    },
    {
        "id": "character:noelle.c2",
        "name": C2_NAME,
        "phase": "buffs",
        "condition": "解锁二命",
        "effect": "诺艾尔的重击伤害提升 15%；重击体力消耗降低 20%（当前引擎不模拟体力消耗）",
        "implementation": "gi_simulator.skills.noelle.mechanics:collect_buffs",
    },
    {
        "id": "character:noelle.c4",
        "name": C4_NAME,
        "phase": "on_event",
        "condition": "解锁四命，「护心铠」效果结束、被击破或被新护心铠覆盖时",
        "effect": "对周围敌人造成 400% 攻击力的岩元素伤害（视为元素战技伤害，2U 岩元素）",
        "implementation": "gi_simulator.skills.noelle.mechanics:on_event",
    },
    {
        "id": "character:noelle.c6",
        "name": C6_NAME,
        "phase": "action",
        "condition": "解锁六命，施放「大扫除」",
        "effect": "额外提高诺艾尔防御力 50% 的攻击力；按击杀延长持续时间不模拟（按帧战斗支持 burst[extend=0..10]，默认 10 秒）",
        "implementation": "gi_simulator.skills.noelle.mechanics:cast_burst",
    },
)

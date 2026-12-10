"""北斗：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import BEIDOU
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = BEIDOU.character_id
ENERGY_MAX = 80

NORMAL_NAME = "征涛"
SKILL_NAME = "捉浪"
BURST_NAME = "斫雷"
A1_NAME = "遍宇灵光"
A4_NAME = "霹雳连霄"
A3_NAME = "拥涛踏潮"
C1_NAME = "鱼龙沉四方"
C2_NAME = "赫赫雷涌起"
C3_NAME = "潮奔蓦引电"
C4_NAME = "牵星觅乡岸"
C5_NAME = "踏浪霞连阶"
C6_NAME = "北斗祓幽孽"

DEFINITION = CharacterDefinition.for_character(
    BEIDOU,
    {
        "normal_attack_1": DamageComponent("combat1", "param1", "none", "attack", "normal"),
        "normal_attack_2": DamageComponent("combat1", "param2", "none", "attack", "normal"),
        "normal_attack_3": DamageComponent("combat1", "param3", "none", "attack", "normal"),
        "normal_attack_4": DamageComponent("combat1", "param4", "none", "attack", "normal"),
        "normal_attack_5": DamageComponent("combat1", "param5", "none", "attack", "normal"),
        "charged_attack": DamageComponent("combat1", "param6", "none", "attack", "charged"),
        "charged_attack_final": DamageComponent("combat1", "param7", "none", "attack", "charged"),
        "plunge_collision": DamageComponent("combat1", "param10", "none", "attack", "plunge"),
        "low_plunge": DamageComponent("combat1", "param11", "none", "attack", "plunge"),
        "high_plunge": DamageComponent("combat1", "param12", "none", "attack", "plunge"),
        "skill_base": DamageComponent("combat2", "param3", "electro", "attack", "skill"),
        "burst_initial": DamageComponent("combat3", "param1", "electro", "attack", "burst"),
        "lightning": DamageComponent("combat3", "param2", "electro", "attack", "burst"),
        "c4_electro": DamageComponent(
            None,
            None,
            "electro",
            "attack",
            None,
            fixed_multiplier=20,
            name=f"{C4_NAME}·额外雷元素伤害",
        ),
    },
    talent_upgrades={"combat2": 3, "combat3": 5},
    extra_parameters={
        "shield_hp_percent": ("combat2", "param1"),
        "shield_flat": ("combat2", "param2"),
        "skill_hit_bonus": ("combat2", "param4"),
        "skill_cooldown": ("combat2", "param5"),
        "burst_dmg_reduction": ("combat3", "param3"),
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
TERMS = {
    "雷兽之盾": ("talents", "combat3"),
}

SKILL_SHIELD_KEY = "beidou.skill_shield"
C1_SHIELD_KEY = "beidou.c1_shield"

# 机制与命座常量（帧数、ICD 与产球参考 gcsim internal/characters/beidou/）
SKILL_MAX_COUNTER = 2
SKILL_HITMARK = 23
SKILL_COOLDOWN_FRAMES = 450  # 7.5 秒
SKILL_PARTICLE_ICD_FRAMES = 24  # 0.4 秒
SKILL_BASE_PARTICLES = 2  # 受击 0/1/2 次产出 2/3/4 颗雷元素微粒

A4_DURATION = 10.0
A4_NORMAL_CHARGED_DMG_BONUS = 15.0
# gcsim asc.go 中突破四攻速为常驻 600 帧的 AddStatMod（不限 NormalAttackState）。
A4_ATTACK_SPEED = 0.15

BURST_DURATION = 15.0
BURST_DURATION_FRAMES = 900
BURST_COOLDOWN_FRAMES = 1200  # 20 秒
BURST_LIGHTNING_ICD_FRAMES = 60  # 1 秒至多触发 1 道闪雷
BURST_LIGHTNING_DELAY_FRAMES = 1  # gcsim QueueAttackEvent(&atk, 1)

C1_SHIELD_HP_PERCENT = 0.16
C1_SHIELD_DURATION = 15.0

C4_DURATION = 10.0
C4_DELAY_FRAMES = 1  # gcsim QueueAttack(ai, ..., 0, 1)

C6_ELECTRO_SHRED = 15.0
C6_CHECK_FIRST_FRAME = 30  # gcsim burst.go：第 30 帧起每 30 帧刷新 90 帧减抗至第 900 帧（第 28 帧初段不吃减抗）
C6_CHECK_INTERVAL_FRAMES = 30
C6_CHECK_END_FRAME = 900
C6_SHRED_DURATION = 1.5  # 90 帧

SKILL_PARAMS = frozenset(("counter",))

MECHANISMS = (
    {
        "id": "character:beidou.normal_attack",
        "name": f"{NORMAL_NAME}·普通攻击、重击与下落",
        "phase": "action",
        "condition": "施放普通攻击（五段）、重击或下落攻击",
        "effect": "造成对应物理伤害（钝击，标准附着冷却）；重击与下落攻击在 gcsim 中未实现，按帧战斗使用暂定帧",
        "implementation": "gi_simulator.skills.beidou.mechanics:build_effects",
    },
    {
        "id": "character:beidou.skill",
        "name": SKILL_NAME,
        "phase": "action",
        "condition": "施放元素战技「捉浪」（支持参数 counter=0/1/2，skill 默认 0、skill_hold 默认 2）",
        "effect": "生成仅保护北斗自身、持续至第 23 帧挥砍命中的雷元素护盾（对雷元素 250% 吸收）；第 23 帧造成 2U 雷元素钝击无附着冷却伤害（基础倍率 + counter × 受击提升倍率），命中产出 2 + counter 颗雷元素微粒（0.4 秒冷却）",
        "implementation": "gi_simulator.skills.beidou.mechanics:cast_skill",
    },
    {
        "id": "character:beidou.burst",
        "name": BURST_NAME,
        "phase": "action",
        "condition": "施放元素爆发「斫雷」",
        "effect": "第 28 帧造成 4U 雷元素无附着冷却初段伤害（命中时读取面板）；开启持续 15 秒的「雷兽之盾」，降低当前场上角色受到的伤害，并在施放第 0 帧锁定面板供后续闪雷使用",
        "implementation": "gi_simulator.skills.beidou.mechanics:cast_burst",
    },
    {
        "id": "character:beidou.lightning",
        "name": f"{BURST_NAME}·闪雷",
        "phase": "battle",
        "condition": "「雷兽之盾」持续期间，当前场上角色的普通攻击或重击命中敌人（每 1 秒至多触发 1 次）",
        "effect": "1 帧后释放 1 道 1U 雷元素标准附着冷却的闪雷（沿用施放「斫雷」第 0 帧锁定的面板）",
        "implementation": "gi_simulator.skills.beidou.battle:battle_adapter",
    },
    {
        "id": "character:beidou.burst_reduction",
        "name": f"{BURST_NAME}·伤害减免",
        "phase": "finalize_action",
        "condition": "「雷兽之盾」持续期间，当前场上角色动作带有敌方受击伤害",
        "effect": "按爆发等级降低受到的伤害（先于护盾吸收结算）；抗打断能力不模拟",
        "implementation": "gi_simulator.skills.beidou.mechanics:finalize_action",
    },
    {
        "id": "character:beidou.a1",
        "name": A1_NAME,
        "phase": "action",
        "condition": "突破一，在被攻击瞬间施放「捉浪」反击（通过 counter=2 或 skill_hold 表达）",
        "effect": "「捉浪」直接获得最高伤害加成（2 次受击提升）",
        "implementation": "gi_simulator.skills.beidou.mechanics:cast_skill",
    },
    {
        "id": "character:beidou.a4",
        "name": A4_NAME,
        "phase": "buffs",
        "condition": "突破四，施放拥有最高伤害加成（counter=2）的「捉浪」后的 10 秒内",
        "effect": "北斗的普通攻击与重击伤害提高 15%，普通攻击速度提高 15%（按 gcsim 为常驻攻速加成）；重击准备时间缩短因重击为暂定帧而未模拟",
        "implementation": "gi_simulator.skills.beidou.mechanics:collect_buffs",
    },
    {
        "id": "character:beidou.a3",
        "name": A3_NAME,
        "phase": "note",
        "condition": "固有天赋，队伍角色游泳时",
        "effect": "游泳消耗的体力降低 20%（当前引擎不模拟体力消耗）",
        "implementation": "gi_simulator.skills.beidou.mechanics:build_effects",
    },
    {
        "id": "character:beidou.c1",
        "name": C1_NAME,
        "phase": "action",
        "condition": "解锁一命，施放「斫雷」时",
        "effect": "生成吸收量等同于北斗生命值上限 16%、持续 15 秒的雷元素护盾（保护当前场上角色，对雷元素 250% 吸收；在闪雷锁面板之后生成）",
        "implementation": "gi_simulator.skills.beidou.mechanics:cast_burst",
    },
    {
        "id": "character:beidou.c2",
        "name": C2_NAME,
        "phase": "note",
        "condition": "解锁二命，「斫雷」的闪雷命中敌人",
        "effect": "闪雷可额外弹跳 2 个敌人；单目标战斗中无其他可弹跳目标，不产生额外命中（与 gcsim 单目标一致）",
        "implementation": "gi_simulator.skills.beidou.battle:battle_adapter",
    },
    {
        "id": "character:beidou.c4",
        "name": C4_NAME,
        "phase": "after_hit",
        "condition": "解锁四命，北斗在场受到攻击后的 10 秒内，普通攻击命中敌人",
        "effect": "1 帧后额外造成 20% 攻击力的雷元素伤害（无攻击类型，触发当帧锁面板，1U 雷元素并与闪雷共用附着冷却组）",
        "implementation": "gi_simulator.skills.beidou.mechanics:after_hit",
    },
    {
        "id": "character:beidou.c6",
        "name": C6_NAME,
        "phase": "battle",
        "condition": "解锁六命，「斫雷」持续期间",
        "effect": "周围敌人的雷元素抗性降低 15%（按帧战斗按 gcsim 自第 30 帧起每 30 帧刷新 1.5 秒至第 900 帧，初段第 28 帧不享受；显式接口直接施加 15 秒减抗）",
        "implementation": "gi_simulator.skills.beidou.battle:battle_adapter",
    },
)

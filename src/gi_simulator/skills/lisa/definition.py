"""丽莎：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import LISA

CHARACTER_ID = LISA.character_id
ENERGY_MAX = 80

DEFINITION = CharacterDefinition.for_character(LISA, {
    "normal_attack_1": DamageComponent("combat1", "param1", "electro", "attack", "normal"),  # 指尖雷暴 · 一段伤害
    "normal_attack_2": DamageComponent("combat1", "param2", "electro", "attack", "normal"),  # 指尖雷暴 · 二段伤害
    "normal_attack_3": DamageComponent("combat1", "param3", "electro", "attack", "normal"),  # 指尖雷暴 · 三段伤害
    "normal_attack_4": DamageComponent("combat1", "param4", "electro", "attack", "normal"),  # 指尖雷暴 · 四段伤害
    "charged_attack": DamageComponent("combat1", "param5", "electro", "attack", "charged"),  # 指尖雷暴 · 重击伤害
    "plunge_collision": DamageComponent("combat1", "param7", "electro", "attack", "plunge"),  # 指尖雷暴 · 下坠期间伤害
    "low_plunge": DamageComponent("combat1", "param8", "electro", "attack", "plunge"),  # 指尖雷暴 · 低空坠地冲击伤害
    "high_plunge": DamageComponent("combat1", "param9", "electro", "attack", "plunge"),  # 指尖雷暴 · 高空坠地冲击伤害
    "skill_press": DamageComponent("combat2", "param6", "electro", "attack", "skill"),  # 苍雷 · 点按伤害
    "skill_hold_0": DamageComponent("combat2", "param1", "electro", "attack", "skill"),  # 苍雷 · 无引雷长按伤害
    "skill_hold_1": DamageComponent("combat2", "param2", "electro", "attack", "skill"),  # 苍雷 · 一层引雷长按伤害
    "skill_hold_2": DamageComponent("combat2", "param3", "electro", "attack", "skill"),  # 苍雷 · 二层引雷长按伤害
    "skill_hold_3": DamageComponent("combat2", "param4", "electro", "attack", "skill"),  # 苍雷 · 三层引雷长按伤害
    # gcsim：蔷薇的雷光召唤时造成 10% 倍率、0U 附着的初始雷伤（不触发突破四降防）。
    "burst_initial": DamageComponent(None, None, "electro", "attack", "burst",
                                     fixed_multiplier=10.0, name="蔷薇的雷光 · 初始伤害"),
    "discharge_tick": DamageComponent("combat3", "param1", "electro", "attack", "burst"),  # 蔷薇的雷光 · 放电伤害
}, talent_upgrades={"combat3": 3, "combat2": 5}, extra_parameters={
    "skill_hold_cooldown": ("combat2", "param5"),
    "skill_press_cooldown": ("combat2", "param7"),
    "burst_duration": ("combat3", "param2"),
    "burst_cooldown": ("combat3", "param3"),
    "burst_energy": ("combat3", "param4"),
})

NORMAL_NAME = "指尖雷暴"
SKILL_NAME = "苍雷"
BURST_NAME = "蔷薇的雷光"
A1_NAME = "电感余震"
A4_NAME = "静电场力"
P3_NAME = "药剂通识"
C1_NAME = "无限的电回路"
C2_NAME = "空间电势结界"
C3_NAME = "谐振的雷光"
C4_NAME = "如雨的电浆"
C5_NAME = "等离态的落雷"
C6_NAME = "脉冲的魔女"
CONDUCTIVE_NAME = "引雷"

TALENT_NAMES = {
    "combat1": NORMAL_NAME,
    "combat2": SKILL_NAME,
    "combat3": BURST_NAME,
    "passive1": A1_NAME,
    "passive2": A4_NAME,
    "passive3": P3_NAME,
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
    CONDUCTIVE_NAME: ("talents", "combat2"),
}

# 机制数值常量（本地数据未提供，按 gcsim 与游戏机制设定）
MAX_CONDUCTIVE_STACKS = 3
CHARGE_WINDUP_FRAMES = 14  # gcsim：普攻或长按战技衔接重击省去 14 帧前摇
BURST_INTERVAL_SECONDS = 0.5
BURST_FIRST_TICK_FRAMES = 119  # gcsim：首次放电在第 119 帧
BURST_SNAPSHOT_FRAME = 55  # gcsim：burstHitmark - 1
BURST_TICK_COUNT = 30  # 15 秒内每 0.5 秒一次，共 30 次放电

A4_DEFENSE_SHRED = 15
A4_DURATION_SECONDS = 10.0

C1_ENERGY_PER_TARGET = 2
C1_MAX_ENERGY = 10
C1_DELAY_FRAMES = 24  # gcsim：长按战技命中后 0.4 秒（24 帧）回复能量

C2_DEFENSE_PERCENT = 25
C2_DURATION_SECONDS = 2.1  # gcsim：长按战技期间持续 126 帧；抗打断能力提升不模拟

C6_COOLDOWN_SECONDS = 5.0
C6_COOLDOWN_FRAMES = 300

SKILL_PARAMS = frozenset({"hold"})

MECHANISMS = (
    {
        "id": "character:lisa.normal_attack",
        "name": "指尖雷暴",
        "phase": "action",
        "condition": "施放普通攻击、重击或下落攻击",
        "effect": "造成雷元素伤害；普攻至多四段（与点按战技共用附着冷却），普攻或长按战技衔接重击省去 14 帧前摇",
        "implementation": "gi_simulator.skills.lisa.mechanics:build_effects",
    },
    {
        "id": "character:lisa.skill_press",
        "name": "苍雷·点按",
        "phase": "after_hit",
        "condition": "点按施放元素战技「苍雷」命中敌人（且丽莎在前台）",
        "effect": "造成雷元素伤害，为敌人施加 1 层「引雷」（至多 3 层；不产球）",
        "implementation": "gi_simulator.skills.lisa.mechanics:on_hit_effects",
    },
    {
        "id": "character:lisa.skill_hold",
        "name": "苍雷·长按",
        "phase": "action",
        "condition": "长按施放元素战技「苍雷」",
        "effect": "根据敌人当前「引雷」层数（0～3 层）造成对应倍率的雷元素范围伤害，命中时清除「引雷」并产生 5 颗雷元素微粒",
        "implementation": "gi_simulator.skills.lisa.mechanics:cast_skill_hold",
    },
    {
        "id": "character:lisa.burst",
        "name": "蔷薇的雷光",
        "phase": "action",
        "condition": "施放元素爆发「蔷薇的雷光」",
        "effect": "第 56 帧造成 10% 倍率无附着初始伤害；第 55 帧锁面板，第 119 帧起每 0.5 秒（30 帧）放电 1 次，共 30 次",
        "implementation": "gi_simulator.skills.lisa.mechanics:cast_burst",
    },
    {
        "id": "character:lisa.a1",
        "name": "电感余震",
        "phase": "after_hit",
        "condition": "突破一，重击命中敌人",
        "effect": "为敌人附加 1 层「引雷」（至多 3 层）",
        "implementation": "gi_simulator.skills.lisa.mechanics:on_hit_effects",
    },
    {
        "id": "character:lisa.a4",
        "name": "静电场力",
        "phase": "after_hit",
        "condition": "突破四，敌人受到「蔷薇的雷光」放电攻击命中",
        "effect": "降低敌人 15% 防御力，持续 10 秒（初始伤害不触发）",
        "implementation": "gi_simulator.skills.lisa.mechanics:on_hit_effects",
    },
    {
        "id": "character:lisa.p3",
        "name": "药剂通识",
        "phase": "note",
        "condition": "合成药剂时",
        "effect": "有 20% 概率返还部分合成材料（非战斗机制，不模拟）",
        "implementation": "gi_simulator.skills.lisa.mechanics:build_effects",
    },
    {
        "id": "character:lisa.c1",
        "name": "无限的电回路",
        "phase": "after_hit",
        "condition": "解锁一命，「苍雷」长按命中敌人",
        "effect": "每个命中敌人为丽莎恢复 2 点元素能量，至多 10 点（按帧战斗中命中后 24 帧到账）",
        "implementation": "gi_simulator.skills.lisa.mechanics:on_hit_effects",
    },
    {
        "id": "character:lisa.c2",
        "name": "空间电势结界",
        "phase": "action",
        "condition": "解锁二命，长按施放「苍雷」",
        "effect": "防御力提升 25%，持续 2.1 秒（126 帧）；抗打断能力提升不模拟",
        "implementation": "gi_simulator.skills.lisa.mechanics:cast_skill_hold",
    },
    {
        "id": "character:lisa.c3",
        "name": "谐振的雷光",
        "phase": "passive",
        "condition": "解锁三命",
        "effect": "「蔷薇的雷光」技能等级提高 3 级",
        "implementation": "gi_simulator.skills.lisa.mechanics:cast_burst",
    },
    {
        "id": "character:lisa.c4",
        "name": "如雨的电浆",
        "phase": "note",
        "condition": "解锁四命，「蔷薇的雷光」放电攻击时",
        "effect": "闪电数量增加至 1～3 道（当前单目标模型固定为 1 道）",
        "implementation": "gi_simulator.skills.lisa.mechanics:cast_burst",
    },
    {
        "id": "character:lisa.c5",
        "name": "等离态的落雷",
        "phase": "passive",
        "condition": "解锁五命",
        "effect": "「苍雷」技能等级提高 3 级",
        "implementation": "gi_simulator.skills.lisa.mechanics:cast_skill_press",
    },
    {
        "id": "character:lisa.c6",
        "name": "脉冲的魔女",
        "phase": "battle",
        "condition": "解锁六命，丽莎登场时",
        "effect": "对附近敌人施加 3 层「引雷」，冷却时间 5 秒（300 帧）",
        "implementation": "gi_simulator.skills.lisa.battle:battle_adapter",
    },
)

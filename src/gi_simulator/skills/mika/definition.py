"""米卡：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import MIKA

CHARACTER_ID = MIKA.character_id
ENERGY_MAX = 70

DEFINITION = CharacterDefinition.for_character(MIKA, {
    "normal_attack_1": DamageComponent("combat1", "param1", "none", "attack", "normal"),
    "normal_attack_2": DamageComponent("combat1", "param2", "none", "attack", "normal"),
    "normal_attack_3": DamageComponent("combat1", "param3", "none", "attack", "normal"),
    "normal_attack_4_hit_1": DamageComponent("combat1", "param4", "none", "attack", "normal"),
    "normal_attack_4_hit_2": DamageComponent("combat1", "param5", "none", "attack", "normal"),
    "normal_attack_5": DamageComponent("combat1", "param6", "none", "attack", "normal"),
    "charged_attack": DamageComponent("combat1", "param7", "none", "attack", "charged"),
    "plunge_collision": DamageComponent("combat1", "param9", "none", "attack", "plunge"),
    "low_plunge": DamageComponent("combat1", "param10", "none", "attack", "plunge"),
    "high_plunge": DamageComponent("combat1", "param11", "none", "attack", "plunge"),
    "skill_flowfrost_arrow": DamageComponent("combat2", "param1", "cryo", "attack", "skill"),
    "skill_rimestar_flare": DamageComponent("combat2", "param2", "cryo", "attack", "skill"),
    "skill_rimestar_shard": DamageComponent("combat2", "param3", "cryo", "attack", "skill"),
}, talent_upgrades={"combat3": 3, "combat2": 5}, extra_parameters={
    "skill_atk_spd": ("combat2", "param4"),
    "skill_duration": ("combat2", "param5"),
    "skill_cooldown": ("combat2", "param6"),
    "burst_heal_flat": ("combat3", "param1"),
    "burst_heal_percent": ("combat3", "param2"),
    "eagleplume_heal_flat": ("combat3", "param3"),
    "eagleplume_heal_percent": ("combat3", "param4"),
    "eagleplume_interval": ("combat3", "param5"),
    "eagleplume_duration": ("combat3", "param6"),
    "burst_cooldown": ("combat3", "param7"),
    "burst_energy": ("combat3", "param8"),
})

NORMAL_NAME = "西风枪术·镝传"
SKILL_NAME = "星霜的流旋"
BURST_NAME = "苍翎的颂愿"
SOULWIND_NAME = "灵风"
EAGLEPLUME_NAME = "鹰翎"
DETECTOR_NAME = "侦明"
A1_NAME = "速射牵制"
A4_NAME = "地貌测绘"
A4_PASSIVE_NAME = "勘界定标"
C1_NAME = "遇合的因缘"
C2_NAME = "伴行的旅路"
C4_NAME = "晴霜的祝念"
C6_NAME = "依随的策援"

TALENT_NAMES = {
    "combat1": NORMAL_NAME,
    "combat2": SKILL_NAME,
    "combat3": BURST_NAME,
    "passive1": A1_NAME,
    "passive2": A4_NAME,
    "passive3": A4_PASSIVE_NAME,
}
CONSTELLATION_NAMES = {
    "c1": C1_NAME,
    "c2": C2_NAME,
    "c4": C4_NAME,
    "c6": C6_NAME,
}
TERMS = {
    SOULWIND_NAME: ("talents", "combat2"),
    EAGLEPLUME_NAME: ("talents", "combat3"),
    DETECTOR_NAME: ("talents", "passive1"),
}

# 天赋与命座数值常量
A1_PHYSICAL_BONUS_PER_STACK = 10  # 10% 物理伤害加成 / 层
A1_BASE_MAX_STACKS = 3
A4_EXTRA_MAX_STACKS = 1
C6_EXTRA_MAX_STACKS = 1
C6_PHYSICAL_CRIT_DAMAGE = 60  # 60% 物理暴击伤害
C4_ENERGY = 3
C4_MAX_PROCS = 5
MAX_RIMESTAR_SHARDS = 3

# 探索天赋（在小地图上显示蒙德区域特产位置），当前引擎不模拟。
EXPLORATION_PASSIVE = A4_PASSIVE_NAME

MECHANISMS = (
    {
        "id": "character:mika.skill",
        "name": "星霜的流旋",
        "phase": "action / battle",
        "condition": "点按或长按施放元素战技「星霜的流旋」",
        "effect": "点按发射霜流矢、长按发射冰星信标（命中后向周围至多 3 名其他敌人发射冰星破片）造成冰元素伤害，并为全队赋予 12 秒「灵风」状态，提升当前场上角色普通攻击速度；重复施放时移除原有灵风与侦明层数",
        "implementation": "gi_simulator.skills.mika.mechanics:cast_skill",
    },
    {
        "id": "character:mika.burst",
        "name": "苍翎的颂愿",
        "phase": "action / battle",
        "condition": "施放元素爆发「苍翎的颂愿」",
        "effect": "基于米卡的生命值上限为全队恢复生命值，并施加持续 15 秒的「鹰翎」状态；鹰翎期间当前场上角色普通攻击命中敌人时按间隔为其恢复生命值",
        "implementation": "gi_simulator.skills.mika.mechanics:cast_burst",
    },
    {
        "id": "character:mika.a1",
        "name": A1_NAME,
        "phase": "buffs / after_hit",
        "condition": "突破一，处于「灵风」状态下，霜流矢额外命中敌人或冰星破片命中敌人",
        "effect": "产生「侦明」层数（基础上限 3 层），每层使当前场上角色造成的物理伤害提升 10%",
        "implementation": "gi_simulator.skills.mika.mechanics:collect_buffs",
    },
    {
        "id": "character:mika.a4",
        "name": A4_NAME,
        "phase": "on_party_damage",
        "condition": "突破四，同时处于「鹰翎」与「灵风」状态下的当前场上角色攻击造成暴击",
        "effect": "产生 1 层「侦明」效果（单次灵风至多 1 层），并使侦明层数上限提升 1 层",
        "implementation": "gi_simulator.skills.mika.mechanics:on_party_damage",
    },
    {
        "id": "character:mika.a4_exploration",
        "name": A4_PASSIVE_NAME,
        "phase": "note",
        "condition": "固有生活天赋",
        "effect": "在小地图上显示周围蒙德区域特产位置（当前引擎不模拟探索天赋，仅注释说明）",
        "implementation": "gi_simulator.skills.mika.mechanics:build_effects",
    },
    {
        "id": "character:mika.c1",
        "name": C1_NAME,
        "phase": "battle",
        "condition": "解锁一命，「灵风」持续期间",
        "effect": "「鹰翎」状态恢复生命值的间隔降低，降低比例等同于灵风提供的攻击速度提升比例",
        "implementation": "gi_simulator.skills.mika.battle:battle_adapter",
    },
    {
        "id": "character:mika.c2",
        "name": C2_NAME,
        "phase": "after_hit",
        "condition": "解锁二命且解锁突破一，霜流矢首次命中或冰星信标命中敌人",
        "effect": "产生 1 层「侦明」效果",
        "implementation": "gi_simulator.skills.mika.mechanics:on_hit_effects",
    },
    {
        "id": "character:mika.c4",
        "name": C4_NAME,
        "phase": "battle / action",
        "condition": "解锁四命，米卡自己的「鹰翎」为队伍角色进行治疗",
        "effect": "为米卡恢复 3 点元素能量，单次苍翎的颂愿至多触发 5 次",
        "implementation": "gi_simulator.skills.mika.battle:battle_adapter",
    },
    {
        "id": "character:mika.c6",
        "name": C6_NAME,
        "phase": "buffs",
        "condition": "解锁六命，处于「灵风」状态下的当前场上角色造成物理伤害",
        "effect": "侦明层数上限额外提升 1 层（需解锁突破一），且物理伤害的暴击伤害提高 60%",
        "snapshot": "live",
        "implementation": "gi_simulator.skills.mika.mechanics:collect_buffs",
    },
)

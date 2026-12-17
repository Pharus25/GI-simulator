"""卡维：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import KAVEH
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = KAVEH.character_id

TALENT_NAMES = {"combat1": "旋规设矩", "combat2": "画则巧施", "combat3": "繁绘隅穹",
                "passive1": "营造者的担当", "passive2": "工艺家的奇想"}
CONSTELLATION_NAMES = {"c1": "高门的谒礼", "c2": "御驿的径迹", "c4": "百柱的酣宴", "c6": "天园的理想"}
TERMS = {"天园之光": ("constellations", "c6")}

NORMAL_NAME = TALENT_NAMES["combat1"]
SKILL_NAME = TALENT_NAMES["combat2"]
BURST_NAME = TALENT_NAMES["combat3"]
A1_NAME = TALENT_NAMES["passive1"]
A4_NAME = TALENT_NAMES["passive2"]
C1_NAME = CONSTELLATION_NAMES["c1"]
C2_NAME = CONSTELLATION_NAMES["c2"]
C4_NAME = CONSTELLATION_NAMES["c4"]
C6_NAME = CONSTELLATION_NAMES["c6"]
LIGHT_NAME = "天园之光"

C6_LIGHT_PERCENT = 61.8  # 攻击力的 61.8%

DEFINITION = CharacterDefinition.for_character(KAVEH, {
    "normal_attack_1": DamageComponent("combat1", "param1", "none", "attack", "normal"),
    "normal_attack_2": DamageComponent("combat1", "param2", "none", "attack", "normal"),
    "normal_attack_3": DamageComponent("combat1", "param3", "none", "attack", "normal"),
    "normal_attack_4": DamageComponent("combat1", "param4", "none", "attack", "normal"),
    "charged_attack": DamageComponent("combat1", "param5", "none", "attack", "charged"),
    "charged_attack_final": DamageComponent("combat1", "param6", "none", "attack", "charged"),
    "plunge_collision": DamageComponent("combat1", "param9", "none", "attack", "plunge"),
    "low_plunge": DamageComponent("combat1", "param10", "none", "attack", "plunge"),
    "high_plunge": DamageComponent("combat1", "param11", "none", "attack", "plunge"),
    "skill_scan": DamageComponent("combat2", "param1", "dendro", "attack", "skill"),
    "burst_initial": DamageComponent("combat3", "param1", "dendro", "attack", "burst"),
    # gcsim 为 AttackTagNone：不属于普攻 / 重击 / 战技 / 爆发伤害。
    "light": DamageComponent(None, None, "dendro", "attack", None, fixed_multiplier=C6_LIGHT_PERCENT,
                             name=f"{C6_NAME} · {LIGHT_NAME}"),
}, talent_upgrades={"combat3": 3, "combat2": 5}, extra_parameters={
    "skill_cooldown": ("combat2", "param2"),
    "burst_duration": ("combat3", "param2"),
    "core_damage_bonus": ("combat3", "param3"),
    "burst_cooldown": ("combat3", "param4"),
    "burst_energy": ("combat3", "param5"),
})

INFUSION_DAMAGE_TYPES = frozenset(("normal", "charged", "plunge"))

# 战技
SKILL_HITMARK = 35
SKILL_RUPTURE_DELAY = 3  # 命中后 3 帧令草原核迸发（gcsim）
SKILL_PARTICLES = 2
PARTICLE_GATE_FRAMES = 12  # gcsim AddStatus 0.2 秒，StatusIsActive 判断

# 爆发：状态从命中帧开始计时，退场解除。
BURST_HITMARK = 36

A1_HEAL_EM_PERCENT = 300.0
A1_GATE_FRAMES = 30  # gcsim AddStatus 0.5 秒，StatusIsActive 判断
A4_MASTERY_PER_STACK = 25.0
A4_MAX_STACKS = 4
A4_GATE_FRAMES = 6  # gcsim AddStatus 0.1 秒，StatusIsActive 判断

C1_START_FRAME = 33
C1_DURATION = 3.0
C1_INCOMING_HEALING = 25.0
C2_ATTACK_SPEED = 0.15
C4_CORE_BONUS = 60.0
C6_GATE_FRAMES = 180  # gcsim AddStatus 3 秒，StatusIsActive 判断
C6_LIGHT_DELAY = 18

_MECHANICS = "gi_simulator.skills.kaveh.mechanics"
_BATTLE = "gi_simulator.skills.kaveh.battle"
MECHANISMS = (
    {"id": "character:kaveh.rupture", "name": f"{SKILL_NAME} / {BURST_NAME} · 草原核迸发", "phase": "action",
     "condition": "战技命中 3 帧后、爆发命中时、六命天园之光命中时",
     "effect": "场上的草原核立即迸发（丰穰之核、诳言之核不受影响）", "implementation": f"{_BATTLE}:battle_adapter"},
    {"id": "character:kaveh.burst_infusion", "name": f"{BURST_NAME} · 草元素附魔", "phase": "before_hit",
     "condition": "繁绘隅穹持续期间，卡维在场",
     "effect": "普攻、重击、下落攻击转为无法被附魔覆盖的草元素伤害", "implementation": f"{_MECHANICS}:before_hit"},
    {"id": "character:kaveh.burst_core_bonus", "name": f"{BURST_NAME} · 草原核增伤", "phase": "prepare_reaction_damage",
     "snapshot": "live", "condition": "繁绘隅穹持续期间，队伍中角色触发的草原核（含丰穰之核）迸发",
     "effect": "迸发伤害提升（按爆发等级）", "implementation": f"{_MECHANICS}:prepare_reaction_damage"},
    {"id": "character:kaveh.a1", "name": A1_NAME, "phase": "on_reaction_damage",
     "condition": "突破等级 ≥ 1，卡维在场时草原核迸发或烈绽放（单目标模型中超绽放的小范围伤害打不到角色，gcsim 默认站位同）",
     "effect": "恢复卡维元素精通 300% 的生命值，每 0.5 秒至多一次；草原核对角色的伤害本身不结算",
     "implementation": f"{_MECHANICS}:on_reaction_damage"},
    {"id": "character:kaveh.a4", "name": A4_NAME, "phase": "after_hit",
     "condition": "突破等级 ≥ 4，繁绘隅穹持续期间普攻、重击或下落攻击命中",
     "effect": "元素精通 +25，至多 4 层，每 0.1 秒至多一次；随繁绘隅穹结束移除",
     "implementation": f"{_MECHANICS}:add_mastery_stack"},
    {"id": "character:kaveh.c1", "name": C1_NAME, "phase": "action", "condition": "命之座 ≥ 1，施放战技",
     "effect": "3 秒内卡维受治疗加成 +25%（草元素抗性提升不影响伤害，未模拟）", "implementation": f"{_MECHANICS}:c1_effect"},
    {"id": "character:kaveh.c2", "name": C2_NAME, "phase": "action", "condition": "命之座 ≥ 2，繁绘隅穹持续期间",
     "effect": "普通攻击攻速 +15%", "implementation": f"{_BATTLE}:battle_adapter"},
    {"id": "character:kaveh.c4", "name": C4_NAME, "phase": "prepare_reaction_damage", "snapshot": "live",
     "condition": "命之座 ≥ 4，卡维触发的草原核迸发", "effect": "迸发伤害提升 60%",
     "implementation": f"{_MECHANICS}:prepare_reaction_damage"},
    {"id": "character:kaveh.c6", "name": C6_NAME, "phase": "resolved",
     "condition": "命之座 ≥ 6，繁绘隅穹持续期间普攻、重击或下落攻击命中",
     "effect": "18 帧后造成攻击力 61.8% 的草元素伤害并令草原核迸发，每 3 秒至多一次",
     "implementation": f"{_BATTLE}:battle_adapter"},
)

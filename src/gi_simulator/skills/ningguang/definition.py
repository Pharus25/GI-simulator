"""凝光：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import NINGGUANG
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = NINGGUANG.character_id

DEFINITION = CharacterDefinition.for_character(
    NINGGUANG,
    {
        "normal_attack": DamageComponent("combat1", "param1", "geo", "attack", "normal"),  # 千金掷 · 普通攻击伤害（每发2枚）
        "charged_attack": DamageComponent("combat1", "param2", "geo", "attack", "charged"),  # 千金掷 · 重击伤害
        "star_jade": DamageComponent("combat1", "param3", "geo", "attack", "charged"),  # 千金掷 · 星璇伤害（重击类型）
        "plunge_collision": DamageComponent("combat1", "param5", "geo", "attack", "plunge"),  # 千金掷 · 下坠期间伤害
        "low_plunge": DamageComponent("combat1", "param6", "geo", "attack", "plunge"),  # 千金掷 · 低空坠地冲击伤害
        "high_plunge": DamageComponent("combat1", "param7", "geo", "attack", "plunge"),  # 千金掷 · 高空坠地冲击伤害
        "skill": DamageComponent("combat2", "param2", "geo", "attack", "skill"),  # 璇玑屏 · 技能伤害
        "burst": DamageComponent("combat3", "param1", "geo", "attack", "burst"),  # 天权崩玉 · 宝石伤害
        "screen_gem": DamageComponent("combat3", "param1", "geo", "attack", "burst"),  # 天权崩玉 · 璇玑屏协同宝石伤害
    },
    talent_upgrades={"combat3": 3, "combat2": 5},
    extra_parameters={
        "skill_hp_ratio": ("combat2", "param3"),
        "skill_cd": ("combat2", "param4"),
        "burst_cd": ("combat3", "param2"),
        "burst_energy": ("combat3", "param3"),
    },
)

TALENT_NAMES = {"combat1": "千金掷", "combat2": "璇玑屏", "combat3": "天权崩玉"}
CONSTELLATION_NAMES = {
    "c1": "悬星尽散击云碎",
    "c2": "璇玑合璧镇昆仑",
    "c4": "攻守易形著神机",
    "c6": "七星璨璨凝流光",
}
TERMS = {
    "星璇": ("talents", "combat1"),
    "璇玑屏": ("talents", "combat2"),
}

A1_NAME = "星移势转"
A4_NAME = "储之千日，用之一刻"
C1_NAME = CONSTELLATION_NAMES["c1"]
C2_NAME = CONSTELLATION_NAMES["c2"]
C4_NAME = CONSTELLATION_NAMES["c4"]
C6_NAME = CONSTELLATION_NAMES["c6"]

# 资源与数量上限
NORMAL_GEMS = 2
MAX_STAR_JADES_NORMAL = 3
MAX_STAR_JADES_C6 = 7
BURST_BASE_JADES = 6
BURST_SCREEN_JADES = 6

# 持续时间、冷却与增益（秒 / 帧，60 FPS）
SKILL_HITMARK = 17
SKILL_CD_FRAMES = 720
SKILL_PARTICLE_ICD_FRAMES = 360
SKILL_PARTICLE_FOUR_CHANCE = 0.33
SCREEN_DURATION = 30.0
SCREEN_DURATION_FRAMES = 1800

A4_GEO_DMG_BONUS = 12.0
A4_DURATION = 10.0
A4_DURATION_FRAMES = 600
C2_CD_FRAMES = 360

# 投射物默认飞行时间与爆发命中帧（取自 gcsim）
DEFAULT_NORMAL_TRAVEL = 10
DEFAULT_CHARGE_TRAVEL = 10
DEFAULT_BURST_TRAVEL = 0
BURST_HITMARKS = (62, 97, 106, 110, 116, 124)
BURST_SCREEN_EXTRA_DELAY = 30

# 普攻三变体（left / right / twirl）与行秋协同起手延迟（取自 gcsim attack.go / ningguang.go）
ATTACK_OPTIONS = {
    "left": ("right", "twirl"),
    "right": ("left", "twirl"),
    "twirl": ("left", "right"),
}
NORMAL_HITMARKS = {"left": 29, "right": 19, "twirl": 27}
NORMAL_DURATIONS = {"left": 61, "right": 56, "twirl": 66}
NORMAL_TRANSITIONS = {
    "left": {"normal": 61.0, "charged": 42.0, "skill": 15.0, "burst": 15.0, "dash": 15.0, "jump": 15.0, "walk": 44.0, "swap": 15.0},
    "right": {"normal": 56.0, "charged": 40.0, "skill": 5.0, "burst": 5.0, "dash": 5.0, "jump": 5.0, "walk": 41.0, "swap": 5.0},
    "twirl": {"normal": 66.0, "charged": 40.0, "skill": 13.0, "burst": 13.0, "dash": 13.0, "jump": 13.0, "walk": 42.0, "swap": 13.0},
}

# 重击三变体与省前摇帧数（取自 gcsim charge.go）
CHARGE_WINDUP_SAVED = 15
CHARGE_HITMARKS = {"left": 35, "right": 58, "twirl": 66}
CHARGE_JADE_HITMARKS = {"left": 45, "right": 66, "twirl": 74}
CHARGE_C6_HITMARKS = {"left": 40, "right": 58, "twirl": 67}
CHARGE_DURATIONS = {"left": 52, "right": 74, "twirl": 82}
CHARGE_TRANSITIONS = {
    "left": {"normal": 46.0, "charged": 47.0, "skill": 48.0, "burst": 47.0, "dash": 32.0, "jump": 32.0, "swap": 46.0},
    "right": {"normal": 68.0, "charged": 69.0, "skill": 72.0, "burst": 69.0, "dash": 54.0, "jump": 54.0, "swap": 67.0},
    "twirl": {"normal": 76.0, "charged": 76.0, "skill": 77.0, "burst": 77.0, "dash": 61.0, "jump": 62.0, "swap": 76.0},
}

NORMAL_PARAMS = frozenset({"travel"})
CHARGE_PARAMS = frozenset({"travel"})
SKILL_PARAMS = frozenset({"noscreen"})
BURST_PARAMS = frozenset({"jade", "screen", "travel"})

MECHANISMS = (
    {
        "id": "character:ningguang.normal_star_jade",
        "name": "千金掷 · 普通攻击与星璇",
        "phase": "resolved / after_hit",
        "condition": "凝光在前台施放普通攻击命中敌人（每次普攻发射 2 枚宝石，只赋予 1 枚星璇）",
        "effect": "普通状态下星璇上限为 3 枚；六命爆发期间已有 7 枚时保持不变；退场时清空星璇",
        "implementation": "gi_simulator.skills.ningguang.mechanics:award_star_jade",
    },
    {
        "id": "character:ningguang.charged_star_jade",
        "name": "千金掷 · 重击发射星璇",
        "phase": "action / adjust_timing",
        "condition": "施放重击时凝光持有星璇",
        "effect": "消耗全部星璇发射等量额外宝石（重击伤害类型，2U 岩附着），紧接普攻或重击时省去 15 帧前摇",
        "implementation": "gi_simulator.skills.ningguang.mechanics:build_effects",
    },
    {
        "id": "character:ningguang.jade_screen",
        "name": "璇玑屏",
        "phase": "action / sample_cast",
        "condition": "施放元素战技（支持 noscreen=1 参数在施放后 1 帧碎裂）",
        "effect": "造成岩元素范围伤害（第 17 帧锁面板并产 3/4 颗岩微粒，产球冷却 6 秒），展开存在 30 秒的岩元素创造物璇玑屏（同时至多 1 个）",
        "implementation": "gi_simulator.skills.ningguang.battle:battle_adapter",
    },
    {
        "id": "character:ningguang.starshatter",
        "name": "天权崩玉",
        "phase": "action / sample_cast",
        "condition": "施放元素爆发（支持 jade/screen/travel 参数）",
        "effect": "第 0 帧锁面板发射 6 枚宝石；若场上有璇玑屏，摧毁屏风并沿用战技快照于第 154+travel 帧额外发射 6 枚宝石",
        "implementation": "gi_simulator.skills.ningguang.battle:battle_adapter",
    },
    {
        "id": "character:ningguang.a1",
        "name": "星移势转（突破一）",
        "phase": "passive",
        "condition": "拥有星璇时施放重击",
        "effect": "不消耗体力（本项目不模拟体力消耗，仅作记录说明）",
        "implementation": "gi_simulator.skills.ningguang.mechanics:build_effects",
    },
    {
        "id": "character:ningguang.a4",
        "name": "储之千日，用之一刻（突破四）",
        "phase": "prepare_inputs / on_event",
        "condition": "突破 4 级以上且场上存在璇玑屏时，任意前台角色施放冲刺（模拟穿过璇玑屏）",
        "effect": "当前场上角色获得 12% 岩元素伤害加成，持续 10 秒",
        "implementation": "gi_simulator.skills.ningguang.mechanics:a4_applied_effect",
    },
    {
        "id": "character:ningguang.a3_mining",
        "name": "奇石珠宝录（生活天赋）",
        "phase": "passive",
        "condition": "探索采集",
        "effect": "小地图显示矿脉位置（探索类天赋不参与战斗模拟）",
        "implementation": "gi_simulator.skills.ningguang.mechanics:build_effects",
    },
    {
        "id": "character:ningguang.c1",
        "name": "悬星尽散击云碎（一命）",
        "phase": "passive",
        "condition": "解锁第 1 命之座",
        "effect": "普通攻击命中改为范围伤害（单目标模型下数值与攻击频率不受影响）",
        "implementation": "gi_simulator.skills.ningguang.mechanics:build_effects",
    },
    {
        "id": "character:ningguang.c2",
        "name": "璇玑合璧镇昆仑（二命）",
        "phase": "sample_cast / schedule",
        "condition": "解锁第 2 命之座，璇玑屏碎裂（含替换、noscreen=1 与爆发消耗）且战技在冷却中，距上次触发不少于 6 秒",
        "effect": "立即清除元素战技的冷却时间",
        "implementation": "gi_simulator.skills.ningguang.battle:battle_adapter",
    },
    {
        "id": "character:ningguang.c3",
        "name": "星罗宿列天权临（三命）",
        "phase": "talent_level",
        "condition": "解锁第 3 命之座",
        "effect": "天权崩玉技能等级提高 3 级",
        "implementation": "gi_simulator.skills.ningguang.actions:cast_burst",
    },
    {
        "id": "character:ningguang.c4",
        "name": "攻守易形著神机（四命）",
        "phase": "passive",
        "condition": "解锁第 4 命之座",
        "effect": "璇玑屏附近角色全元素抗性提升 10%（受击端抗性，不模拟输出影响）",
        "implementation": "gi_simulator.skills.ningguang.mechanics:build_effects",
    },
    {
        "id": "character:ningguang.c5",
        "name": "琼屏千扇正天衡（五命）",
        "phase": "talent_level",
        "condition": "解锁第 5 命之座",
        "effect": "璇玑屏技能等级提高 3 级",
        "implementation": "gi_simulator.skills.ningguang.actions:cast_skill",
    },
    {
        "id": "character:ningguang.c6",
        "name": "七星璨璨凝流光（六命）",
        "phase": "action",
        "condition": "解锁第 6 命之座并施放天权崩玉",
        "effect": "为凝光生成 7 枚星璇（此状态下普攻命中不会将其重置为 3 枚）",
        "implementation": "gi_simulator.skills.ningguang.mechanics:build_effects",
    },
)

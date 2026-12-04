"""芭芭拉：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import BARBARA

CHARACTER_ID = BARBARA.character_id
ENERGY_MAX = 80

DEFINITION = CharacterDefinition.for_character(BARBARA, {
    "normal_attack_1": DamageComponent("combat1", "param1", "hydro", "attack", "normal"),
    "normal_attack_2": DamageComponent("combat1", "param2", "hydro", "attack", "normal"),
    "normal_attack_3": DamageComponent("combat1", "param3", "hydro", "attack", "normal"),
    "normal_attack_4": DamageComponent("combat1", "param4", "hydro", "attack", "normal"),
    "charged_attack": DamageComponent("combat1", "param5", "hydro", "attack", "charged"),
    "plunge_collision": DamageComponent("combat1", "param7", "hydro", "attack", "plunge"),
    "low_plunge": DamageComponent("combat1", "param8", "hydro", "attack", "plunge"),
    "high_plunge": DamageComponent("combat1", "param9", "hydro", "attack", "plunge"),
    "skill_droplet": DamageComponent("combat2", "param5", "hydro", "attack", "skill"),
    # 歌声之环旋律命中：gcsim 为 0 伤害、无攻击类型的 1U 水元素命中，与水珠共用战技附着冷却。
    "melody_tick": DamageComponent(None, None, "hydro", "attack", None, fixed_multiplier=0,
                                   name="演唱，开始♪·歌声之环"),
}, talent_upgrades={"combat3": 3, "combat2": 5}, extra_parameters={
    "skill_tick_heal_percent": ("combat2", "param1"),
    "skill_tick_heal_flat": ("combat2", "param2"),
    "skill_hit_heal_percent": ("combat2", "param3"),
    "skill_hit_heal_flat": ("combat2", "param4"),
    "skill_duration": ("combat2", "param6"),
    "skill_cooldown": ("combat2", "param7"),
    "burst_heal_percent": ("combat3", "param1"),
    "burst_heal_flat": ("combat3", "param2"),
    "burst_cooldown": ("combat3", "param3"),
    "burst_energy": ("combat3", "param4"),
})

NORMAL_NAME = "水之浅唱"
SKILL_NAME = "演唱，开始♪"
BURST_NAME = "闪耀奇迹♪"
MELODY_LOOP_NAME = "歌声之环"
A1_NAME = "光辉的季节"
A4_NAME = "安可"
C1_NAME = "彩色歌谣"
C2_NAME = "元气迸发"
C4_NAME = "努力即魔法"
C6_NAME = "将一切美好献给你"

TALENT_NAMES = {
    "combat1": NORMAL_NAME,
    "combat2": SKILL_NAME,
    "combat3": BURST_NAME,
    "passive1": A1_NAME,
    "passive2": A4_NAME,
}
CONSTELLATION_NAMES = {
    "c1": C1_NAME,
    "c2": C2_NAME,
    "c4": C4_NAME,
    "c6": C6_NAME,
}
TERMS = {
    MELODY_LOOP_NAME: ("talents", "combat2"),
    "潮湿": ("talents", "combat2"),
}

# 天赋与命座数值常量
SKILL_HIT_HEAL_CHARGED_MULT = 4
SKILL_DROPLET_COUNT = 2
SKILL_EFFECT_FRAME = 3
# 战技在第 3 帧开启持续 15 秒（900 帧），以施放帧为起点时结束帧为 start + 903；允许第 903 帧的跳结算。
SKILL_DURATION_EXTRA_FRAMES = 3
SELF_AURA_FRAMES = 18  # gcsim: 0.3s 自身水附着
CHARGE_WINDUP_FRAMES = 14  # gcsim: 普攻衔接重击省去 14 帧前摇

# 突破一：歌声之环内体力消耗降低 12%（引擎不模拟体力消耗，仅注释说明）。
A1_STAMINA_REDUCTION = 12
A4_EXTENSION_SECONDS = 1.0
A4_MAX_EXTENSIONS = 5

C1_INTERVAL_SECONDS = 10
C1_ENERGY = 1
C1_INITIAL_DELAY_FRAMES = 1  # gcsim: c.c1(1)
C2_COOLDOWN_REDUCTION = 15
C2_HYDRO_BONUS = 15
C4_ENERGY = 1
C4_MAX_ENERGY_PER_CA = 5
# 六命：芭芭拉后台时，场上角色倒下后复苏并恢复至 100% 生命值，每 15 分钟一次（引擎不模拟倒下与复活，仅注释说明）。
C6_COOLDOWN_MINUTES = 15

MECHANISMS = (
    {
        "id": "character:barbara.skill_droplet",
        "name": "演唱，开始♪·水珠伤害",
        "phase": "action",
        "condition": "施放元素战技「演唱，开始♪」",
        "effect": "召唤 2 颗跃动水珠对周围敌人造成水元素伤害，并开启「歌声之环」",
        "implementation": "gi_simulator.skills.barbara.mechanics:cast_skill",
    },
    {
        "id": "character:barbara.melody_tick",
        "name": "歌声之环·旋律附着",
        "phase": "battle",
        "condition": "「歌声之环」持续期间，按帧战斗中首次第 3 帧、之后每 1.5 秒（90 帧）",
        "effect": "对周围敌人造成一次 0 伤害的 1U 水元素命中（与水珠共用战技附着冷却）",
        "implementation": "gi_simulator.skills.barbara.mechanics:build_effects",
    },
    {
        "id": "character:barbara.self_tick",
        "name": "歌声之环·持续治疗与潮湿",
        "phase": "battle",
        "condition": "「歌声之环」持续期间，首次第 3 帧、之后每 5 秒（300 帧）",
        "effect": "按施放时面板为当前场上角色恢复生命值，并对当前场上角色施加 0.3 秒（18 帧）水元素自身附着",
        "implementation": "gi_simulator.skills.barbara.battle:sample_cast",
    },
    {
        "id": "character:barbara.hit_heal",
        "name": "歌声之环·普重命中治疗",
        "phase": "after_hit",
        "condition": "「歌声之环」持续期间，芭芭拉的普通攻击或重击命中敌人",
        "effect": "为全队恢复生命值；重击命中时恢复量为普通攻击的 4 倍",
        "implementation": "gi_simulator.skills.barbara.mechanics:on_hit_effects",
    },
    {
        "id": "character:barbara.burst_heal",
        "name": "闪耀奇迹♪",
        "phase": "action",
        "condition": "施放元素爆发「闪耀奇迹♪」",
        "effect": "基于芭芭拉的生命值上限为全队恢复大量生命值",
        "implementation": "gi_simulator.skills.barbara.mechanics:cast_burst",
    },
    {
        "id": "character:barbara.a1",
        "name": "光辉的季节",
        "phase": "note",
        "condition": "突破一，角色处于「歌声之环」中",
        "effect": "体力消耗降低 12%（当前引擎不模拟体力消耗，仅注释说明）",
        "implementation": "gi_simulator.skills.barbara.mechanics:cast_skill",
    },
    {
        "id": "character:barbara.a4",
        "name": "安可",
        "phase": "battle",
        "condition": "突破四，「歌声之环」持续期间，当前场上角色获得元素微粒或元素晶球",
        "effect": "延长「歌声之环」持续时间 1 秒（60 帧），单次战技期间至多延长 5 次",
        "implementation": "gi_simulator.skills.barbara.battle:on_particles",
    },
    {
        "id": "character:barbara.c1",
        "name": "彩色歌谣",
        "phase": "battle",
        "condition": "解锁一命",
        "effect": "每 10 秒（600 帧）为芭芭拉恢复 1 点元素能量",
        "implementation": "gi_simulator.skills.barbara.battle:initialize",
    },
    {
        "id": "character:barbara.c2",
        "name": "元气迸发",
        "phase": "buffs",
        "condition": "解锁二命",
        "effect": "「演唱，开始♪」冷却时间降低 15%；战技持续期间当前场上自己的角色获得 15% 水元素伤害加成",
        "implementation": "gi_simulator.skills.barbara.mechanics:collect_buffs",
    },
    {
        "id": "character:barbara.c4",
        "name": "努力即魔法",
        "phase": "after_hit",
        "condition": "解锁四命，「歌声之环」持续期间（gcsim 口径），芭芭拉重击命中敌人",
        "effect": "每命中一个敌人恢复 1 点元素能量，单次重击至多恢复 5 点",
        "implementation": "gi_simulator.skills.barbara.mechanics:on_hit_effects",
    },
    {
        "id": "character:barbara.c6",
        "name": "将一切美好献给你",
        "phase": "note",
        "condition": "解锁六命，芭芭拉处于后台且队友倒下",
        "effect": "立即复苏该角色并恢复至 100% 生命值，每 15 分钟一次（当前引擎不模拟角色倒下与复活，仅注释说明）",
        "implementation": "gi_simulator.skills.barbara.mechanics:build_effects",
    },
)

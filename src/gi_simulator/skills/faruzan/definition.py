"""珐露珊：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import FARUZAN
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = FARUZAN.character_id

DEFINITION = CharacterDefinition.for_character(
    FARUZAN,
    {
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),  # 迴身箭术 · 一段伤害
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),  # 迴身箭术 · 二段伤害
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),  # 迴身箭术 · 三段伤害
        'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),  # 迴身箭术 · 四段伤害
        'aimed_shot': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),  # 迴身箭术 · 瞄准射击
        'charged_attack': DamageComponent('combat1', 'param6', 'anemo', 'attack', 'charged'),  # 迴身箭术 · 满蓄力瞄准射击
        'plunge_collision': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),  # 迴身箭术 · 下坠期间伤害
        'low_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),  # 迴身箭术 · 低空坠地冲击伤害
        'high_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),  # 迴身箭术 · 高空坠地冲击伤害
        'skill_damage': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),  # 非想风天 · 技能伤害
        'pressurized_collapse': DamageComponent('combat2', 'param2', 'anemo', 'attack', 'skill'),  # 非想风天 · 风压坍陷风涡伤害
        'burst_damage': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),  # 抟风秘道 · 技能伤害
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        'manifest_gale_duration': ('combat2', 'param4'),
        'skill_cooldown': ('combat2', 'param5'),
        'particle_cooldown': ('combat2', 'param6'),
        'anemo_damage_bonus': ('combat3', 'param2'),
        'prayerful_wind_duration': ('combat3', 'param3'),
        'anemo_res_shred': ('combat3', 'param4'),
        'perfidious_wind_duration': ('combat3', 'param5'),
        'burst_duration': ('combat3', 'param6'),
        'burst_cooldown': ('combat3', 'param7'),
        'burst_energy': ('combat3', 'param8'),
    },
)

TALENT_NAMES = {
    'combat1': '迴身箭术',
    'combat2': '非想风天',
    'combat3': '抟风秘道',
    'passive1': '迅捷流风',
    'passive2': '七窟遗智',
}
CONSTELLATION_NAMES = {
    'c1': '舍径求真',
    'c2': '忘形炼智',
    'c3': '漫行灵圃',
    'c4': '神机明悟',
    'c5': '繁想奇境',
    'c6': '妙道合真',
}
TERMS = {
    '疾风示现': ('talents', 'combat2'),
    '飓烈箭': ('talents', 'combat2'),
    '风压坍陷': ('talents', 'combat2'),
    '祈风之赐': ('talents', 'combat3'),
    '诡风之祸': ('talents', 'combat3'),
    '烈风波': ('talents', 'combat3'),
    '烈风护持': ('talents', 'passive2'),
}

NORMAL_NAME = TALENT_NAMES['combat1']
SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

MANIFEST_GALE_TERM = '疾风示现'
HURRICANE_ARROW_TERM = '飓烈箭'
PRESSURIZED_COLLAPSE_TERM = '风压坍陷'
PRAYERFUL_WIND_TERM = '祈风之赐'
PERFIDIOUS_WIND_TERM = '诡风之祸'
HURRICANE_GUARD_TERM = '烈风护持'

# gcsim 帧数据与机制常量
DEFAULT_TRAVEL = 10
NORMAL_HITMARKS = (14, 10, 24, 29)
AIMED_HITMARKS = (15, 86)  # hold=0, hold=1
AIMED_DURATIONS = (26, 96)
AIMED_A1_HITMARK = 49  # 突破一：疾风示现下蓄力时间减少 60%
AIMED_A1_DURATION = 60

SKILL_EFFECT_FRAME = 12
SKILL_HITMARK = 14
MANIFEST_GALE_DURATION_SECONDS = 18.0
MANIFEST_GALE_DURATION_FRAMES = 1080
SKILL_COOLDOWN_FRAMES = 360
PRESSURIZED_COLLAPSE_DELAY_FRAMES = 33
PARTICLE_COUNT = 2
PARTICLE_ICD_SECONDS = 5.5
PARTICLE_ICD_FRAMES = 330

BURST_ENERGY_FRAME = 3
BURST_EFFECT_FRAME = 43
BURST_HITMARK = 54
# 本地持续时间 12 秒（720 帧）；gcsim 实测含部署动画为 745 帧，保留 745 以触发第 6 次烈风波（43+737=780 帧）
BURST_DURATION_FRAMES = 745
BURST_C2_EXTRA_FRAMES = 360
BURST_WHIRLWIND_FIRST_OFFSET = 137
BURST_WHIRLWIND_INTERVAL_FRAMES = 120
BURST_BUFF_REFRESH_INTERVAL_FRAMES = 239
BURST_BUFF_DURATION_SECONDS = 4.0
BURST_SHRED_DURATION_SECONDS = 4.0

A4_BASE_ATK_RATIO = 0.32
A4_ICD_SECONDS = 0.8
# gcsim internal/characters/faruzan/asc.go:51,59（AddStatus 48 帧，StatusIsActive 判断）
A4_ICD_FRAMES = 48

C4_ENERGY_SINGLE = 2.0
C4_ENERGY_EXTRA = 0.5
C4_ENERGY_MAX = 4.0

C6_ANEMO_CRIT_DAMAGE = 40.0
C6_ICD_SECONDS = 3.0
# gcsim internal/characters/faruzan/cons.go:76,79（AddStatus 180 帧，StatusIsActive 判断）
C6_ICD_FRAMES = 180

NORMAL_PARAMS = frozenset(('travel',))
AIM_PARAMS = frozenset(('hold', 'travel'))

MECHANISMS = (
    {
        'id': 'character:faruzan.skill',
        'name': SKILL_NAME,
        'phase': 'action / battle',
        'condition': '施放非想风天并在「疾风示现」期间发射蓄力完毕的瞄准射击（1 命至多 2 次）',
        'effect': '第 12 帧获得 18 秒疾风示现并进入 6 秒冷却；本地文本规定蓄力完毕的瞄准射击才消耗次数（gcsim 未蓄满也会消耗）；命中后快照面板并于 33 帧后产生风压坍陷风涡（元素战技伤害），产 2 个风元素微粒（5.5 秒限频）。单目标模型不模拟风涡牵引效果',
        'implementation': 'gi_simulator.skills.faruzan.mechanics:cast_skill',
    },
    {
        'id': 'character:faruzan.burst',
        'name': BURST_NAME,
        'phase': 'action / battle',
        'condition': '施放抟风秘道',
        'effect': '第 3 帧耗能 80，第 54 帧命中并施加 4 秒诡风之祸（风元素抗性 -30%）；第 43 帧起每 239 帧（及结束帧）为全队施加 4 秒祈风之赐（风元素伤害加成，按爆发等级）；多面体持续 745 帧（2 命 +360 帧），每 120 帧在三角形顶点轮流释放烈风波，在 gcsim 默认敌人位置 (0, 2.4) 半径 2 下仅第 3 顶点 (0, 1.5) 命中目标',
        'implementation': 'gi_simulator.skills.faruzan.mechanics:cast_burst',
    },
    {
        'id': 'character:faruzan.a1',
        'name': A1_NAME,
        'phase': 'battle adjust_timing / resolved',
        'condition': '突破 1：处于「疾风示现」状态，或风压坍陷风涡命中敌人',
        'effect': '疾风示现下满蓄力瞄准射击出手帧由 86 帧缩短至 49 帧；风压坍陷风涡命中时施加「诡风之祸」',
        'implementation': 'gi_simulator.skills.faruzan.battle:battle_adapter',
    },
    {
        'id': 'character:faruzan.a4',
        'name': A4_NAME,
        'phase': 'before_hit',
        'condition': '突破 4：处于「祈风之赐」下的角色使用普攻、重击、下落、战技或爆发造成风元素伤害',
        'effect': '基于珐露珊基础攻击力的 32% 提高造成的伤害，每 0.8 秒（49 帧）全队至多触发一次；扩散等反应伤害不触发',
        'snapshot': 'live',
        'implementation': 'gi_simulator.skills.faruzan.mechanics:before_hit',
    },
    {
        'id': 'character:faruzan.c1',
        'name': C1_NAME,
        'phase': 'action / battle',
        'condition': '1 命：处于一次「疾风示现」效果下',
        'effect': '至多可通过蓄力完毕的瞄准射击释放 2 枚飓烈箭',
        'implementation': 'gi_simulator.skills.faruzan.mechanics:cast_skill',
    },
    {
        'id': 'character:faruzan.c2',
        'name': C2_NAME,
        'phase': 'battle',
        'condition': '2 命：施放抟风秘道',
        'effect': '赫耀多方面体的存在时间延长 6 秒（+360 帧）',
        'implementation': 'gi_simulator.skills.faruzan.battle:battle_adapter',
    },
    {
        'id': 'character:faruzan.c4',
        'name': C4_NAME,
        'phase': 'action / battle resolved',
        'condition': '4 命：风压坍陷产生的风涡命中敌人',
        'effect': '单目标模型下每次风涡命中为珐露珊恢复 2 点元素能量（多目标至多 4 点，受限于单目标模型仅计 2 点）',
        'implementation': 'gi_simulator.skills.faruzan.mechanics:cast_pressurized_collapse',
    },
    {
        'id': 'character:faruzan.c6_crit',
        'name': f'{C6_NAME}·风伤暴伤',
        'phase': 'before_hit / prepare_reaction_damage',
        'condition': '6 命：处于「祈风之赐」下的角色造成风元素伤害',
        'effect': '风元素伤害的暴击伤害提高 40%（含星扩散风元素伤害）',
        'snapshot': 'live',
        'implementation': 'gi_simulator.skills.faruzan.mechanics:before_hit',
    },
    {
        'id': 'character:faruzan.c6_collapse',
        'name': f'{C6_NAME}·风压坍陷',
        'phase': 'on_party_damage / on_reaction_damage',
        'condition': '6 命：处于「祈风之赐」下的当前场上角色造成非 0 伤害（含扩散、感电等反应伤害）',
        'effect': '对敌人施加「风压坍陷」，3 秒（181 帧）全队共享冷却，触发时快照珐露珊面板，33 帧后风涡命中',
        'implementation': 'gi_simulator.skills.faruzan.mechanics:on_party_damage',
    },
)

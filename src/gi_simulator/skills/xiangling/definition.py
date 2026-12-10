"""香菱：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import XIANGLING

CHARACTER_ID = XIANGLING.character_id
CONSTELLATION_RECORD_ID = 2301
ENERGY_MAX = 80

DEFINITION = CharacterDefinition.for_character(XIANGLING, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    # 三段为 param3 + param3，四段为 param4 × 4（上游标签）。
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'guoba': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill'),
    'burst_swing_1': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
    'burst_swing_2': DamageComponent('combat3', 'param2', 'pyro', 'attack', 'burst'),
    'burst_swing_3': DamageComponent('combat3', 'param3', 'pyro', 'attack', 'burst'),
    'pyronado': DamageComponent('combat3', 'param4', 'pyro', 'attack', 'burst'),
    # 二命内爆：75% 攻击力的火元素范围伤害，不属于普通攻击（gcsim 同）。
    'c2_implosion': DamageComponent(None, None, 'pyro', 'attack', None, fixed_multiplier=75, name='大火宽油'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'skill_cooldown': ('combat2', 'param2'),
    'burst_duration': ('combat3', 'param5'),
    'burst_cooldown': ('combat3', 'param6'),
    'burst_energy': ('combat3', 'param7'),
})

talent_level = DEFINITION.talent_level

# 日志与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '锅巴出击'  # combat2
BURST_NAME = '旋火轮'  # combat3
A1_NAME = '交叉火力'  # passive1
A4_NAME = '绝云朝天椒'  # passive2
C1_NAME = '外酥里嫩'
C2_NAME = '大火宽油'
C4_NAME = '文火慢煨'
C6_NAME = '大龙卷旋火轮'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
GUOBA_NAME = '锅巴'
CHILI_NAME = '辣椒'
TERMS = {GUOBA_NAME: ('talents', 'combat2'), CHILI_NAME: ('talents', 'passive2')}

# 天赋与命座描述中的数值（百分点或秒）；业务代码只引用这些名称。
A4_ATTACK_BONUS = 10
A4_DURATION = 10
# gcsim ``skill[a4_delay=N]``：锅巴消失 N 帧后（至多 600 帧）才拾取辣椒；不写时在消失时拾取。
SKILL_PARAMS = frozenset({'a4_delay'})
A4_MAX_DELAY_FRAMES = 600
C1_SHRED = 15
C1_DURATION = 6
C2_DELAY = 2
C4_EXTENSION = 40
C6_PYRO_BONUS = 15

# 按帧战斗（gcsim）：锅巴在战技第 13 帧出现并锁定面板，存在 438 帧，第 126、226、326、426 帧喷火（共 4 次）；
# 旋火轮在爆发第 56 帧开始，每 73 帧一次，持续 10 秒（四命 14 秒）内共 9 次（四命 12 次）。
GUOBA_TICKS = 4
GUOBA_SPAWN_FRAME = 13
GUOBA_LIFETIME_FRAMES = 438
PYRONADO_INTERVAL_FRAMES = 73


def burst_duration(level: int, cons: int) -> float:
    base = DEFINITION.named_parameter('burst_duration', level)
    return base * (100 + (C4_EXTENSION if cons >= 4 else 0)) / 100


def pyronado_ticks(duration: float) -> int:
    """旋火轮从开始起每 73 帧一次，含持续时间结束那一帧之前的最后一次。"""
    return int(round(duration * 60)) // PYRONADO_INTERVAL_FRAMES + 1


MECHANISMS = (
    {
        'id': 'character:xiangling.guoba',
        'name': GUOBA_NAME,
        'phase': 'action',
        'condition': '施放锅巴出击',
        'effect': '唤出锅巴，存在期间喷火四次造成火元素伤害（锁定锅巴出现时的面板）',
        'implementation': 'gi_simulator.skills.xiangling.mechanics:summon_guoba',
    },
    {
        'id': 'character:xiangling.a1',
        'name': A1_NAME,
        'phase': 'none',
        'condition': '突破一',
        'effect': '锅巴喷火距离提高（单目标模拟不影响结果）',
        'implementation': 'gi_simulator.skills.xiangling.mechanics:summon_guoba',
    },
    {
        'id': 'character:xiangling.a4',
        'name': A4_NAME,
        'phase': 'action',
        'condition': '突破四，锅巴消失时留下辣椒并被当前场上角色拾取（状态 chili_pickup 为真时，默认）',
        'effect': '拾取的角色攻击力提高百分之十，持续十秒',
        'implementation': 'gi_simulator.skills.xiangling.mechanics:pick_up_chili',
    },
    {
        'id': 'character:xiangling.pyronado',
        'name': BURST_NAME,
        'phase': 'action',
        'condition': '施放旋火轮',
        'effect': '三段挥舞伤害，之后旋火轮持续造成火元素伤害（锁定施放时的面板）；四命持续时间延长百分之四十',
        'implementation': 'gi_simulator.skills.xiangling.mechanics:open_pyronado',
    },
    {
        'id': 'character:xiangling.c1',
        'name': C1_NAME,
        'phase': 'action',
        'condition': '一命，锅巴的喷火命中敌人',
        'effect': '敌人火元素抗性降低百分之十五，持续六秒（在该次伤害之后生效）',
        'implementation': 'gi_simulator.skills.xiangling.mechanics:guoba_tick',
    },
    {
        'id': 'character:xiangling.c2',
        'name': C2_NAME,
        'phase': 'after_hit',
        'condition': '二命，普通攻击最后一击命中且敌人没有内爆效果',
        'effect': '两秒后爆炸，造成百分之七十五攻击力的火元素伤害（不属于普通攻击）',
        'implementation': 'gi_simulator.skills.xiangling.mechanics:apply_c2',
    },
    {
        'id': 'character:xiangling.c6',
        'name': C6_NAME,
        'phase': 'action',
        'condition': '六命，旋火轮开始（第一次旋火轮伤害之后）至持续时间结束',
        'effect': '队伍中所有角色火元素伤害加成提高百分之十五（gcsim 同，锁面板不含此加成）',
        'implementation': 'gi_simulator.skills.xiangling.mechanics:start_c6',
    },
    {
        'id': 'character:xiangling.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.xiangling.definition:talent_level',
    },
)

"""水仙之梦：身份、件数规则与机制索引。"""
SOURCE = 'artifact:nymphsdream'
KEY = 'nymphsdream'
IDENTITY = 15029

EFFECT_2PC = "获得15%水元素伤害加成。"
EFFECT_4PC = "普通攻击、重击、下落攻击、元素战技或元素爆发命中敌人后，将产生1层持续8秒的「镜中水仙」效果。处于1/2/3层及以上「镜中水仙」效果下时，攻击力将提高7%/16%/25%，水元素伤害加成提升4%/9%/15%。由普通攻击、重击、下落攻击、元素战技或元素爆发产生的「镜中水仙」将分别独立存在。"

HYDRO_BONUS = 15
NYMPH_NAME = '镜中水仙'
STACK_DURATION = 8
ATTACK_TIERS = (7, 16, 25)
HYDRO_TIERS = (4, 9, 15)
# 五种攻击各自独立的一层：damage_type -> 状态字段。gcsim：只计装备者为场上角色时自己的命中。
SOURCES = {'normal': 'normal', 'charged': 'charged', 'plunge': 'plunge', 'skill': 'skill', 'burst': 'burst'}
STACK_KEYS = {field: f'nymphsdream.{field}' for field in SOURCES.values()}

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'elemental_damage_bonus': {'hydro': HYDRO_BONUS}}, 'damage_types': []},
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {'attack_percent': ATTACK_TIERS[-1], 'elemental_damage_bonus': {'hydro': HYDRO_TIERS[-1]}},
            'damage_types': [],
            'condition': '普攻、重击、下落、战技、爆发命中后各自产生一层镜中水仙（8 秒，独立计时）；按层数 1/2/3 取攻击力 '
                         '7/16/25% 与水伤 4/9/15%（EquipmentState 记录各层，按帧战斗自动到期）。',
        },
    ),
}

MECHANISMS = (
    {
        'id': 'artifact:nymphsdream.static_2pc',
        'name': '2件套常驻属性',
        'phase': 'collect',
        'condition': '至少装备2件',
        'effect': '水元素伤害加成15%',
        'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
    },
    {
        'id': 'artifact:nymphsdream.stack',
        'name': f'4件套{NYMPH_NAME}',
        'phase': 'hit',
        'condition': '至少装备4件，装备者为场上角色时自己的普攻、重击、下落、战技或爆发命中敌人（gcsim）',
        'effect': '对应攻击类型的一层开启或刷新 8 秒；五种来源各自独立',
        'implementation': 'gi_simulator.equipment.artifacts.nymphs_dream.mechanics:gain_stack',
    },
    {
        'id': 'artifact:nymphsdream.bonus',
        'name': f'4件套{NYMPH_NAME}加成',
        'phase': 'collect',
        'condition': '至少一层',
        'effect': '1/2/3 层及以上：攻击力提高 7/16/25%，水元素伤害加成提高 4/9/15%',
        'implementation': 'gi_simulator.equipment.artifacts.nymphs_dream.mechanics:collect_passive_buffs',
    },
    {
        'id': 'artifact:nymphsdream.expiry',
        'name': '层数结束',
        'phase': 'expiry',
        'condition': '某一来源的 8 秒结束',
        'effect': '移除该来源的一层',
        'implementation': 'gi_simulator.equipment.artifacts.nymphs_dream.mechanics:expire_nymphs_dream',
    },
)

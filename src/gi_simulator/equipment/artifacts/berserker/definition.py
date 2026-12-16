"""战狂：身份、件数规则与机制索引。"""
SOURCE = 'artifact:berserker'
KEY = 'berserker'
IDENTITY = 10005

EFFECT_2PC = "暴击率提高12%。"
EFFECT_4PC = "生命值低于70%时，暴击率额外提升24%。"

CRIT_RATE = 12
LOW_HP_CRIT_RATE = 24
# 描述为「生命值低于70%」，按严格小于判断；gcsim 以 CurrentHPRatio() > 0.7 关闭，恰好 70% 时也生效。
HP_RATIO_THRESHOLD = 0.7

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'crit_rate': CRIT_RATE}, 'damage_types': []},
    ),
    'manual': (
        {'pieces': 4, 'stats': {'crit_rate': LOW_HP_CRIT_RATE}, 'damage_types': [],
         'condition': '装备者当前生命值低于生命值上限的 70% 时生效，按命中时的生命值实时判断（gcsim 同；恰好 70% 时 gcsim 也生效）。'},
    ),
}

_IMPL = 'gi_simulator.equipment.artifacts.berserker'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '暴击率提高12%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.low_hp_crit_rate', 'name': '4件套低生命值暴击率', 'phase': 'collect', 'snapshot': 'live',
     'condition': '至少装备4件，装备者当前生命值低于70%（读取 health_states；未初始化生命值时视为满血）',
     'effect': '暴击率额外提升24%', 'implementation': f'{_IMPL}.mechanics:collect_low_hp_buffs'},
)

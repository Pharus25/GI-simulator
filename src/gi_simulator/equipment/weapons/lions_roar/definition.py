"""匣里龙吟与同效果附着增伤武器（雨裁等）：身份、参数语义与机制索引。"""
SOURCE = 'weapon:lionsroar'
KEY = 'lionsroar'
IDENTITY = 11405

# 上游 r1～r5 values：r1 为 20%（对特定元素附着敌人造成的伤害提升，百分点）。
PARAMETER_SEMANTICS = ('damage_bonus',)

WEAPON_SPECS = {
    'lionsroar': {
        'passive_name': '踏火息雷',
        'auras': ('pyro', 'electro', 'burning'),
        'condition': '本次命中时敌人处于火元素或雷元素影响下（含燃烧、感电等并存附着），不限伤害类型与前后台',
        'description_template': '对处于火元素或雷元素影响下的敌人，造成的伤害提高{values[0]}。',
        'effect': '造成的伤害提高 20%/24%/28%/32%/36%',
        'reason': 'enemy_not_affected_by_pyro_or_electro',
    },
    'rainslasher': {
        'passive_name': '止水息雷',
        'auras': ('hydro', 'electro'),
        'condition': '本次命中时敌人处于水元素或雷元素影响下（含感电等水雷并存附着，不含冻结、激化），不限伤害类型与前后台',
        'description_template': '对处于水元素或雷元素影响下的敌人，造成的伤害提高{values[0]}。',
        'effect': '造成的伤害提高 20%/24%/28%/32%/36%',
        'reason': 'enemy_not_affected_by_hydro_or_electro',
    },
    'coolsteel': {
        'passive_name': '止水融冰',
        # 冻结算作冰元素影响：gcsim AuraContains(Cryo) 对冻结同样返回真。
        'auras': ('hydro', 'cryo', 'frozen'),
        'condition': '本次命中时敌人处于水元素或冰元素影响下（含冻结、感电等并存附着），不限伤害类型与前后台',
        'description_template': '对处于水元素或冰元素影响下的敌人，造成的伤害提高{values[0]}。',
        'effect': '造成的伤害提高 12%/15%/18%/21%/24%',
        'reason': 'enemy_not_affected_by_hydro_or_cryo',
    },
    'bloodtaintedgreatsword': {
        'passive_name': '踏火息雷',
        'auras': ('pyro', 'electro', 'burning'),
        'condition': '本次命中时敌人处于火元素或雷元素影响下（含燃烧、感电等并存附着），不限伤害类型与前后台',
        'description_template': '对处于火元素或雷元素影响下的敌人，造成的伤害提高{values[0]}。',
        'effect': '造成的伤害提高 12%/15%/18%/21%/24%',
        'reason': 'enemy_not_affected_by_pyro_or_electro',
    },
    'ravenbow': {
        'passive_name': '踏火止水',
        'auras': ('hydro', 'pyro', 'burning'),
        'condition': '本次命中时敌人处于水元素或火元素影响下（含燃烧、蒸发残留等并存附着），不限伤害类型与前后台',
        'description_template': '对处于水元素或火元素影响下的敌人，造成的伤害提高{values[0]}。',
        'effect': '造成的伤害提高 12%/15%/18%/21%/24%',
        'reason': 'enemy_not_affected_by_hydro_or_pyro',
    },
    'magicguide': {
        'passive_name': '止水息雷',
        # 按本地描述仅计入水、雷；gcsim AuraContains 额外包含 Cryo（含冻结）。
        'auras': ('hydro', 'electro'),
        'condition': '本次命中时敌人处于水元素或雷元素影响下（含感电等并存附着，不含冰/冻结），不限伤害类型与前后台',
        'description_template': '对处于水元素或雷元素影响下的敌人，造成的伤害提高{values[0]}。',
        'effect': '造成的伤害提高 12%/15%/18%/21%/24%',
        'reason': 'enemy_not_affected_by_hydro_or_electro',
    },
}


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


def mechanisms_for(key, passive_name=None):
    """同效果的附着增伤武器各自的机制索引。"""
    spec = WEAPON_SPECS[key]
    name = passive_name or spec['passive_name']
    return (
        {
            'id': f'weapon:{key}.damage_bonus',
            'name': name,
            'phase': 'hit',
            'snapshot': 'live',
            'condition': spec['condition'],
            'effect': spec['effect'],
            'implementation': 'gi_simulator.equipment.weapons.lions_roar.mechanics:hit_damage_bonus',
        },
    )


MECHANISMS = mechanisms_for(KEY)
RAINSLASHER_MECHANISMS = mechanisms_for('rainslasher')
COOLSTEEL_MECHANISMS = mechanisms_for('coolsteel')
BLOODTAINTED_MECHANISMS = mechanisms_for('bloodtaintedgreatsword')
RAVENBOW_MECHANISMS = mechanisms_for('ravenbow')
MAGICGUIDE_MECHANISMS = mechanisms_for('magicguide')

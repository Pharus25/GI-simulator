"""祭礼系列：四套只有理之冠一个部位和一件套效果，按元素区分，共用同一份规则。"""
_IMPL = 'gi_simulator.equipment.artifacts.prayers'

# 套装 key -> (ID, 元素, 元素中文名)
SETS = {
    'prayersforillumination': (15009, 'pyro', '火'),
    'prayersfordestiny': (15010, 'hydro', '水'),
    'prayersforwisdom': (15011, 'electro', '雷'),
    'prayerstospringtime': (15013, 'cryo', '冰'),
}
REDUCTION = 40   # 持续时间减少 40%


def element(key):
    return SETS[key][1]


def effect_1pc(key):
    return f'受到的{SETS[key][2]}元素附着效果的持续时间减少40%。'


def artifact_rules(key):
    name = SETS[key][2]
    return {
        'automatic': (),
        'manual': (
            {'pieces': 1, 'stats': {}, 'damage_types': [],
             'condition': f'装备者在场时，新附着在自身的{name}元素持续时间减少40%（按帧战斗自动结算；只模拟队伍技能'
                          '给自身附着的元素，如班尼特的鼓舞领域，敌人攻击带来的附着未模拟）。'},
        ),
    }


def mechanisms(key):
    name = SETS[key][2]
    return (
        {'id': f'artifact:{key}.self_aura_duration', 'name': '1件套缩短自身元素附着', 'phase': 'battle',
         'condition': f'装备1件，装备者在场时自身被附着{name}元素',
         'effect': f'新附着的{name}元素持续时间乘以0.6；已有附着被补充时沿用原衰减速度（与自身附着的补充规则一致）。'
                   'gcsim 未实现该套装',
         'implementation': f'{_IMPL}.battle:self_aura_duration'},
    )

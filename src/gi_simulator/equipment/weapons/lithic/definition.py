"""千岩系列武器（千岩古剑、千岩长枪）：身份、参数语义与机制索引。"""
SOURCE = 'weapon:lithicblade'
KEY = 'lithicblade'
IDENTITY = 12410
PASSIVE_NAME = '千岩诀·同心'
MAX_STACKS = 4

# 上游 r1～r5 values（百分点）：r1 为 7% 攻击力 / 3% 暴击率。
PARAMETER_SEMANTICS = ('attack_percent_per_stack', 'crit_rate_per_stack')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


def mechanisms_for(key, name=PASSIVE_NAME):
    """同效果的千岩系列武器各自的机制索引。"""
    return (
        {
            'id': f'weapon:{key}.liyue_party',
            'name': name,
            'phase': 'party_buffs',
            'condition': '队伍中每有一位璃月角色（含装备者自身与兹白），至多 4 层',
            'effect': '每层提升装备者 7%/8%/9%/10%/11% 攻击力与 3%/4%/5%/6%/7% 暴击率',
            'implementation': 'gi_simulator.equipment.weapons.lithic.mechanics:party_liyue_buffs',
        },
    )


MECHANISMS = mechanisms_for(KEY, PASSIVE_NAME)
SPEAR_MECHANISMS = mechanisms_for('lithicspear', PASSIVE_NAME)

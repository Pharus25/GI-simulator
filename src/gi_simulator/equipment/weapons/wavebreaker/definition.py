"""驭浪的海祇民系列（恶王丸等）：身份、参数语义与机制索引。"""
SOURCE = 'weapon:akuoumaru'
KEY = 'akuoumaru'
IDENTITY = 12416
PASSIVE_NAME = '驭浪的海祇民'

# 上游 r1～r5 values（百分点）：每点元素能量上限提高 0.12%～0.24% 爆发伤害，至多 40%～80%。
PARAMETER_SEMANTICS = ('burst_damage_per_energy', 'max_burst_damage_bonus')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


def mechanisms_for(key, name=PASSIVE_NAME):
    """同效果的驭浪的海祇民系列武器各自的机制索引。"""
    return (
        {
            'id': f'weapon:{key}.burst_damage',
            'name': name,
            'phase': 'party_buffs',
            'snapshot': 'live',
            'condition': '常驻，按队伍所有角色元素能量上限总和计算（仅对元素爆发伤害生效；无元素能量角色按 0 计）',
            'effect': '每 1 点能量上限使元素爆发伤害提高 0.12%/0.15%/0.18%/0.21%/0.24%，至多提高 40%/50%/60%/70%/80%',
            'implementation': 'gi_simulator.equipment.weapons.wavebreaker.mechanics:party_burst_buffs',
        },
    )


MECHANISMS = mechanisms_for(KEY, PASSIVE_NAME)
SPEAR_MECHANISMS = mechanisms_for('wavebreakersfin', PASSIVE_NAME)
BOW_MECHANISMS = mechanisms_for('mouunsmoon', PASSIVE_NAME)

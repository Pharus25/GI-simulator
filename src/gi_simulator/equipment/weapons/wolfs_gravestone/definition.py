"""狼的末路：身份、参数语义与机制索引。"""
SOURCE = 'weapon:wolfsgravestone'
KEY = 'wolfsgravestone'
IDENTITY = 12502
PASSIVE_NAME = '如狼般狩猎者'

# 上游 r1～r5 values（百分点）：r1 为 20% / 40%。
PARAMETER_SEMANTICS = ('attack_percent', 'party_attack_percent')

HP_THRESHOLD = 0.30
BUFF_DURATION = 12
COOLDOWN = 30
COOLDOWN_KEY = 'wolfsgravestone.cooldown'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:wolfsgravestone.attack',
        'name': f'{PASSIVE_NAME}·攻击力',
        'phase': 'buffs',
        'condition': '常驻',
        'effect': '装备者的攻击力按精炼提升',
        'implementation': 'gi_simulator.equipment.weapons.wolfs_gravestone.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:wolfsgravestone.party_attack',
        'name': f'{PASSIVE_NAME}·全队攻击力',
        'phase': 'hit',
        'condition': '装备者在场时攻击命中生命值低于 30% 的敌人（由显式输入 enemy_low_hp=True 指定；按帧战斗暂不支持敌人生命值追踪）且不在 30 秒冷却中',
        'effect': f'全队攻击力按精炼提升，持续 {BUFF_DURATION} 秒，触发后进入 {COOLDOWN} 秒冷却',
        'implementation': 'gi_simulator.equipment.weapons.wolfs_gravestone.mechanics:trigger_party_buff',
    },
    {
        'id': 'weapon:wolfsgravestone.expiry',
        'name': '冷却结束',
        'phase': 'expiry',
        'condition': f'{COOLDOWN} 秒冷却结束',
        'effect': '恢复可触发全队攻击力加成',
        'implementation': 'gi_simulator.equipment.weapons.wolfs_gravestone.mechanics:expire_wolfs_gravestone',
    },
)

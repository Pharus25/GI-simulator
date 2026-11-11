"""Equipment identity, parameter semantics, and reviewable rule catalog."""
SOURCE = 'weapon:favoniussword'
KEY = 'favoniussword'
IDENTITY = 11401

def passive_summary(ranks):
    return dict(probability=ranks[0] / 100, cooldown=ranks[1], particles=3)

PARTICLE_COUNT = 3

PARAMETER_SEMANTICS = ('proc_probability_percent', 'cooldown_seconds')

MECHANISMS = (
    {
        'id': 'weapon:favoniussword.critical_particles',
        'name': '暴击产球',
        'phase': 'hit',
        'condition': '装备者在场、命中且暴击、冷却就绪；概率不足100%时须显式判定成功，显式失败始终拒绝',
        'effect': '生成3个无元素微粒并启动精炼对应冷却',
        'implementation': 'gi_simulator.equipment.weapons.favonius.mechanics:trigger_critical_particles',
    },
)

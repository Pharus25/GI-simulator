"""Equipment identity, parameter semantics, and reviewable rule catalog."""
SOURCE = 'weapon:favoniussword'
KEY = 'favoniussword'
IDENTITY = 11401

def passive_summary(ranks):
    return dict(probability=ranks[0] / 100, cooldown=ranks[1], particles=3)

PARTICLE_COUNT = 3

PARAMETER_SEMANTICS = ('proc_probability_percent', 'cooldown_seconds')

def mechanisms_for(key):
    """同效果的西风武器（西风剑、西风长枪、西风秘典、西风猎弓、西风大剑）各自的机制索引。"""
    return (
        {
            'id': f'weapon:{key}.critical_particles',
            'name': '暴击产球',
            'phase': 'hit',
            'condition': '装备者在场、命中且暴击、冷却就绪；概率不足100%时须显式判定成功，显式失败始终拒绝；'
                         '武器设为必定触发（always_proc）时不要求暴击和概率判定',
            'effect': '生成3个无元素微粒并启动精炼对应冷却',
            'implementation': 'gi_simulator.equipment.weapons.favonius.mechanics:trigger_critical_particles',
        },
    )


MECHANISMS = mechanisms_for(KEY)
LANCE_MECHANISMS = mechanisms_for('favoniuslance')
CODEX_MECHANISMS = mechanisms_for('favoniuscodex')
WARBOW_MECHANISMS = mechanisms_for('favoniuswarbow')
GREATSWORD_MECHANISMS = mechanisms_for('favoniusgreatsword')

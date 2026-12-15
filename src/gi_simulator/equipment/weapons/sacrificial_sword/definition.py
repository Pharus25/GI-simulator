"""祭礼剑：身份、参数语义与机制索引。"""
SOURCE = 'weapon:sacrificialsword'
KEY = 'sacrificialsword'
IDENTITY = 11403

# 上游 r1～r5 values 的顺序：r1 为 40%（概率百分点）/ 30（限频秒数）。
PARAMETER_SEMANTICS = ('reset_probability_percent', 'cooldown_seconds')

COOLDOWN_KEY = 'sacrificial.cooldown'
RESET_KEY = 'sacrificial.reset'


def passive_summary(ranks):
    return dict(probability=ranks[0] / 100, cooldown=ranks[1])


def mechanisms_for(key):
    """同效果的祭礼武器（祭礼剑、祭礼残章）各自的机制索引。"""
    return (
        {
            'id': f'weapon:{key}.reset',
            'name': '重置元素战技冷却',
            'phase': 'hit',
            'condition': ('装备者在场，元素战技造成伤害，战技处于冷却中且限频就绪；概率不足 100% 时须显式确认判定成功'
                          '（按帧战斗用战斗随机数），武器设为必定触发（always_proc）时不判定概率'),
            'effect': '重置元素战技冷却并启动按精炼的限频；显式接口由调用方重置自己的冷却记录',
            'implementation': 'gi_simulator.equipment.weapons.sacrificial_sword.mechanics:reset_skill_cooldown',
        },
    )


MECHANISMS = mechanisms_for(KEY)
FRAGMENTS_MECHANISMS = mechanisms_for('sacrificialfragments')
GREATSWORD_MECHANISMS = mechanisms_for('sacrificialgreatsword')
BOW_MECHANISMS = mechanisms_for('sacrificialbow')

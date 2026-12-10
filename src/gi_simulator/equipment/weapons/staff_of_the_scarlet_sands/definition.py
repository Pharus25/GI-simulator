"""赤沙之杖：身份、参数语义与机制索引。"""
SOURCE = 'weapon:staffofthescarletsands'
KEY = 'staffofthescarletsands'
IDENTITY = 13511
BUFF_NAME = '赤沙之梦'
MAX_STACKS = 3
STACK_DURATION = 10
ICD_SECONDS = 0.3
STACKS_KEY = f'{KEY}.stacks'
ICD_KEY = f'{KEY}.icd'

PARAMETER_SEMANTICS = ('em_to_atk_base', 'em_to_atk_per_stack')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MODULE = 'gi_simulator.equipment.weapons.staff_of_the_scarlet_sands.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.em_to_atk',
        'name': '蜃气尽头的热梦·常驻转化',
        'phase': 'buffs',
        'condition': '常驻',
        'effect': '基于装备者元素精通按精炼比例获得攻击力加成',
        'implementation': f'{_MODULE}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.stacks',
        'name': BUFF_NAME,
        'phase': 'hit',
        'condition': '装备者在场时元素战技命中敌人（每 0.3 秒最多计 3 次）',
        'effect': '产生持续 10 秒的赤沙之梦，每层基于元素精通额外获得攻击力加成，至多 3 层并刷新持续时间',
        'implementation': f'{_MODULE}:gain_stack',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '赤沙之梦结束',
        'phase': 'expiry',
        'condition': '10 秒持续时间或 0.3 秒叠层计数窗口结束',
        'effect': '清除层数或释放叠层计数',
        'implementation': f'{_MODULE}:expire_staff_of_the_scarlet_sands',
    },
)

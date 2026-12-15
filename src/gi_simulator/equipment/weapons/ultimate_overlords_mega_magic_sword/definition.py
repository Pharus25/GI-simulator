"""「究极霸王超级魔剑」：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:ultimateoverlordsmegamagicsword'
KEY = 'ultimateoverlordsmegamagicsword'
IDENTITY = 12426

PASSIVE_NAME = '加油！'
# 上游 r1～r5 values：r1 为 12% / 12%（常驻攻击力提升与美露莘声援至多额外提升，百分点）。
PARAMETER_SEMANTICS = ('base_attack_percent', 'melusine_max_attack_percent')

MELUSINES_CAP = 6
# 本项目武器没有用户参数，按 gcsim 默认值（6 位美露莘，额外攻击力加成拉满）实现。
DEFAULT_MELUSINES = 6


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.attack',
        'name': PASSIVE_NAME,
        'phase': 'collect',
        'condition': '常驻生效（按 gcsim 默认 6 位美露莘、额外加成拉满实现）',
        'effect': '攻击力提升 12%/15%/18%/21%/24%，并进一步提升 12%/15%/18%/21%/24%（合计 24%/30%/36%/42%/48%）',
        'implementation': (
            'gi_simulator.equipment.weapons.ultimate_overlords_mega_magic_sword.mechanics:collect_passive_buffs'
        ),
    },
)

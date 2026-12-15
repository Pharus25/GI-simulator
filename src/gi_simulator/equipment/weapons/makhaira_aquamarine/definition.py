"""玛海菈的水色：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:makhairaaquamarine'
KEY = 'makhairaaquamarine'
IDENTITY = 12415

PASSIVE_NAME = '沙上楼阁'
# 上游 r1～r5 values：r1 为 24%（基于元素精通提升自身攻击力的比例，百分点）。
PARAMETER_SEMANTICS = ('em_to_atk_percent',)

INTERVAL_SECONDS = 10
INTERVAL_FRAMES = INTERVAL_SECONDS * 60
DURATION_SECONDS = 12
PARTY_SHARE_RATIO = 0.3


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.atk_buff',
        'name': PASSIVE_NAME,
        'phase': 'battle',
        'condition': '战斗开始时立即生效，此后每 10 秒生效一次（装备者任务，切人与后台均生效）',
        'effect': (
            '按装备者此刻不含额外加成（NonExtraStat）的元素精通的 24%/30%/36%/42%/48% '
            '提升装备者攻击力（Extra 类固定攻击力加成），并为队伍中其他角色提升该数值的 30%，'
            '持续 12 秒；多把同名武器可叠加'
        ),
        'implementation': 'gi_simulator.equipment.weapons.makhaira_aquamarine.mechanics:apply_aquamarine_effects',
    },
)

"""天目影打刀：身份、参数语义与机制索引。"""
SOURCE = 'weapon:amenomakageuchi'
KEY = 'amenomakageuchi'
IDENTITY = 11414

# 上游 r1～r5 values：r1 为 6（每个胤种恢复的元素能量）。
PARAMETER_SEMANTICS = ('energy_per_seed',)
SEED_DURATION = 30
INTERVAL = 5
MAX_SEEDS = 3
# 本地描述为施放爆发「在2秒之后」恢复能量，取 2 秒（120 帧，从施放爆发起算）；
# gcsim 使用 180 帧（120+60），并自注多出的 1 秒是对爆发动画时长的猜测。
ENERGY_DELAY = 2
ENERGY_DELAY_FRAMES = ENERGY_DELAY * 60


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:amenomakageuchi.seeds',
        'name': '岩藏之胤·叠种',
        'phase': 'on_cast',
        'condition': '装备者在场施放元素战技（不含后续或周期动作），5 秒至多触发 1 次',
        'effect': '获得 1 个胤种，每个独立计时 30 秒，至多同时存在 3 个（满 3 个时覆盖最早到期的一个）',
        'implementation': 'gi_simulator.equipment.weapons.amenoma_kageuchi.mechanics:cast_handler',
    },
    {
        'id': 'weapon:amenomakageuchi.refund',
        'name': '岩藏之胤·回能',
        'phase': 'on_cast / battle',
        'condition': '装备者在场施放元素爆发时持有至少 1 个胤种',
        'effect': '立即清除持有的全部胤种，2 秒（120 帧）后按消耗数量恢复 6/7.5/9/10.5/12 点元素能量',
        'implementation': 'gi_simulator.equipment.weapons.amenoma_kageuchi.mechanics:cast_handler',
    },
    {
        'id': 'weapon:amenomakageuchi.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '胤种持续 30 秒到期，或 5 秒限频结束',
        'effect': '移除对应胤种或恢复战技叠种可触发',
        'implementation': 'gi_simulator.equipment.weapons.amenoma_kageuchi.mechanics:expire_in_place',
    },
)

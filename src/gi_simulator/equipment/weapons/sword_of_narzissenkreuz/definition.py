"""水仙十字之剑：身份、参数语义与机制索引。"""
SOURCE = 'weapon:swordofnarzissenkreuz'
KEY = 'swordofnarzissenkreuz'
IDENTITY = 11428
PASSIVE_NAME = '勇者之剑'

# 上游 r1～r5 values：能量冲击造成的攻击力倍率物理伤害（百分点），r1 为 160%。
PARAMETER_SEMANTICS = ('proc_attack_ratio',)

INTERVAL = 12.0
PROC_DELAY_FRAMES = 6
ICD_KEY = 'swordofnarzissenkreuz.icd'
PROC_KEY = 'swordofnarzissenkreuz.proc'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.proc',
        'name': f'{PASSIVE_NAME}·能量冲击',
        'phase': 'on_hit / battle',
        'condition': '装备者不具备「始基力」（has_arkhe 为 False），在前台以普通攻击、重击或下落攻击命中敌人且不在 12 秒限频内',
        'effect': '命中后 6 帧造成指定比例攻击力的物理伤害（在第 6 帧快照并命中，切人后仍会发生），命中时起算 12 秒限频；荒/芒类型对伤害没有影响',
        'implementation': 'gi_simulator.equipment.weapons.sword_of_narzissenkreuz.mechanics:trigger_energy_blast',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '限频结束',
        'phase': 'expiry',
        'condition': '12 秒限频结束',
        'effect': '恢复可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.sword_of_narzissenkreuz.mechanics:expire_in_place',
    },
)

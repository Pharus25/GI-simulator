"""东花坊时雨：身份、参数语义与机制索引。"""
SOURCE = 'weapon:toukaboushigure'
KEY = 'toukaboushigure'
IDENTITY = 11422
PASSIVE_NAME = '怪谭·时雨心地一本足'

# 上游 r1～r5 values：对处于「纸伞作祟」状态下的敌人造成的伤害提升（百分点），r1 为 16%。
PARAMETER_SEMANTICS = ('damage_bonus',)

DEBUFF_DURATION = 10.0
INTERVAL = 15.0
DEBUFF_KEY = 'toukaboushigure.debuff'
ICD_KEY = 'toukaboushigure.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.debuff',
        'name': f'{PASSIVE_NAME}·施加纸伞作祟',
        'phase': 'on_hit / on_reaction_damage',
        'condition': '装备者任意伤害命中敌人（含后台与独立反应伤害）且不在 15 秒限频内；触发段本身不吃加成',
        'effect': f'施加「纸伞作祟」状态持续 {DEBUFF_DURATION:.0f} 秒，并进入 {INTERVAL:.0f} 秒限频',
        'implementation': 'gi_simulator.equipment.weapons.toukabou_shigure.mechanics:trigger_parasol',
    },
    {
        'id': f'{SOURCE}.damage_bonus',
        'name': f'{PASSIVE_NAME}·伤害提升',
        'phase': 'collect',
        'snapshot': 'live',
        'condition': '处于「纸伞作祟」状态期间（不限伤害类型、不限前后台）',
        'effect': '装备者造成的伤害提升指定比例（命中时实时读取，不随锁面板冻结）',
        'implementation': 'gi_simulator.equipment.weapons.toukabou_shigure.mechanics:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.defeat_reset',
        'name': f'{PASSIVE_NAME}·击败重置',
        'phase': 'on_hit',
        'condition': '「纸伞作祟」持续期间显式输入 enemy_defeated=True（按帧战斗单目标模型不会自动触发）',
        'effect': '清除限频并清除「纸伞作祟」状态',
        'implementation': 'gi_simulator.equipment.weapons.toukabou_shigure.mechanics:trigger_parasol',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '状态与限频结束',
        'phase': 'expiry',
        'condition': '10 秒「纸伞作祟」或 15 秒限频结束',
        'effect': '移除「纸伞作祟」状态或恢复可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.toukabou_shigure.mechanics:expire_in_place',
    },
)

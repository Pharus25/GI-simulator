"""决斗之枪：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:deathmatch'
KEY = 'deathmatch'
IDENTITY = 13405

PASSIVE_NAME = '角斗士'
# 上游 r1～r5 values：身边至少 2 个敌人时攻击力提升、防御力提升；少于 2 个敌人时攻击力提升（百分点）。
PARAMETER_SEMANTICS = ('multi_attack_percent', 'multi_defense_percent', 'single_attack_percent')

# 本项目为单目标战斗模型，仅模拟少于 2 个敌人的分支（常驻生效，与 gcsim 单敌第 0 帧起一致）；
# 多敌人分支（身边至少 2 个敌人时攻击力、防御力各 +16%～32%，gcsim 每 1 秒在场检查、0.8 秒后切换）未模拟。
MULTI_ENEMY_SIMULATED = False


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.single_target',
        'name': PASSIVE_NAME,
        'phase': 'collect_buffs',
        'condition': '身边的敌人少于 2 个时（本项目单目标模型常驻满足，第 0 帧起生效）',
        'effect': '攻击力提升 24%/30%/36%/42%/48%',
        'implementation': 'gi_simulator.equipment.weapons.deathmatch.mechanics:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.multi_target',
        'name': PASSIVE_NAME,
        'phase': 'collect_buffs',
        'condition': '身边至少有 2 个敌人时（本项目单目标模型未模拟此分支）',
        'effect': '攻击力与防御力各提升 16%/20%/24%/28%/32%（仅文档与参数校验保留，战斗中不触发）',
        'implementation': 'gi_simulator.equipment.weapons.deathmatch.mechanics:collect_passive_buffs',
    },
)

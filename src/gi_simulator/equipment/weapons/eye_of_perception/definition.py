"""昭心：身份、参数语义与机制索引。"""
SOURCE = 'weapon:eyeofperception'
KEY = 'eyeofperception'
IDENTITY = 14409
PASSIVE_NAME = '回响'

# 上游 r1～r5 values：damage_from_attack 为百分点（r1=240%），cooldown_seconds 为秒（r1=12）。
# 差异说明：gcsim perception.go 倍率写为 2.1 * refine * 0.3 且无 50% 概率；本实现均以本地数据为准。
PARAMETER_SEMANTICS = ('damage_from_attack', 'cooldown_seconds')

PROC_CHANCE = 0.5
ORB_DELAY_FRAMES = 10
ICD_KEY = 'eyeofperception.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.orb',
        'name': PASSIVE_NAME,
        'phase': 'resolved',
        'condition': '装备者的普通攻击或重击命中敌人后（不要求在场，不含反应伤害），冷却就绪且 50% 概率判定成功'
                     '（always_proc=True 时跳过概率；失败不进冷却）',
        'effect': '按触发时锁定的面板，10 帧后对敌人造成一次昭心法球物理伤害并进入精炼冷却；'
                  '单目标模型下首目标已带 36 帧已弹射标记，不发生额外弹射',
        'implementation': 'gi_simulator.equipment.weapons.eye_of_perception.battle:resolved',
    },
)

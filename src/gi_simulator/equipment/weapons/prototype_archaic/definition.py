"""试作古华：身份、参数语义与机制索引。"""
SOURCE = 'weapon:prototypearchaic'
KEY = 'prototypearchaic'
IDENTITY = 12406
PASSIVE_NAME = '粉碎'

# 上游 r1～r5 values：240%～480% 攻击力伤害倍率（百分点）。
# 触发概率 50% 与 15 秒限频写在描述文本中，不在 values 里，由 validation.py 模板校验。
PARAMETER_SEMANTICS = ('damage_from_attack',)

PROBABILITY_PERCENT = 50
COOLDOWN = 15
DAMAGE_DELAY_FRAMES = 1
COOLDOWN_KEY = 'prototypearchaic.cooldown'


def passive_summary(ranks):
    return dict(
        probability=PROBABILITY_PERCENT / 100,
        damage_from_attack=ranks[0],
        cooldown=COOLDOWN,
    )


MECHANISMS = (
    {
        'id': 'weapon:prototypearchaic.proc',
        'name': PASSIVE_NAME,
        'phase': 'hit',
        'condition': '装备者在前台以普通攻击或重击命中敌人、不在 15 秒冷却中，且 50% 概率判定成功'
                     '（武器设为必定触发 always_proc 时跳过概率判定；概率失败不进入冷却）',
        'effect': '触发时锁定面板，1 帧后在小范围内造成 240%/300%/360%/420%/480% 攻击力的物理伤害，并进入 15 秒冷却',
        'implementation': 'gi_simulator.equipment.weapons.prototype_archaic.mechanics:trigger_proc',
    },
)

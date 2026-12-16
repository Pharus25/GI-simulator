"""钺矛：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:halberd'
KEY = 'halberd'
IDENTITY = 13302
PASSIVE_NAME = '沉重'

# 上游 r1～r5 values（百分点）：r1 为 160%（攻击力倍率）。
PARAMETER_SEMANTICS = ('damage_from_attack',)
COOLDOWN = 10
COOLDOWN_KEY = 'halberd.cooldown'
DAMAGE_DELAY_FRAMES = 1


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'cooldown': COOLDOWN,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.proc',
        'name': PASSIVE_NAME,
        'phase': 'hit',
        'condition': '装备者的普通攻击命中敌人且不在 10 秒冷却中（与 gcsim 一致，不检查装备者是否在场、无概率；'
                     '普攻附魔转元素后仍为普通攻击，不处理反应伤害；卡肉不延长冷却）',
        'effect': '触发当帧锁面板、1 帧后造成 160%/200%/240%/280%/320% 攻击力的物理伤害，并进入 10 秒冷却',
        'implementation': 'gi_simulator.equipment.weapons.halberd.mechanics:trigger_proc',
    },
)

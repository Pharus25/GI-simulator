"""信使：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:messenger'
KEY = 'messenger'
IDENTITY = 15305
PASSIVE_NAME = '飞矢传书'

# 上游 r1～r5 values（百分点）：100%/125%/150%/175%/200% 攻击力伤害。
PARAMETER_SEMANTICS = ('damage_from_attack',)

COOLDOWN = 10
COOLDOWN_FRAMES = COOLDOWN * 60
DAMAGE_DELAY_FRAMES = 1
COOLDOWN_KEY = 'messenger.cooldown'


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
        'condition': '装备者在场，重击（非反应伤害）命中且命中要害（action.params.weakspot == 1 或显式输入 weak_point_hit=True），且不在 10 秒冷却中（按本地描述限重击；gcsim 未检查 AttackTagExtra）',
        'effect': '进入 10 秒冷却（600 帧，不模拟卡肉延长），1 帧后对敌人造成 100%/125%/150%/175%/200% 攻击力的物理伤害（触发帧锁面板），且必定暴击',
        'implementation': 'gi_simulator.equipment.weapons.messenger.mechanics:trigger_messenger_proc',
    },
    {
        'id': f'{SOURCE}.crit',
        'name': f'{PASSIVE_NAME}·必定暴击',
        'phase': 'hit_buffs',
        'snapshot': 'live',
        'condition': '信使被动触发的物理伤害命中时',
        'effect': '暴击率提高 100%（引擎将总暴击率上限封顶在 100%，保证期望与随机模式均必定暴击）',
        'implementation': 'gi_simulator.equipment.weapons.messenger.mechanics:hit_proc_crit_buff',
    },
)

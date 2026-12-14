"""「一心传」名刀：身份、常量、参数摘要与机制索引。"""
KEY = 'prizedisshinblade'
KEY_01 = 'prizedisshinblade-01'
KEY_02 = 'prizedisshinblade-02'

IDENTITY = 11419
IDENTITY_01 = 11420
IDENTITY_02 = 11421

PASSIVE_NAME = '徊徊切舍刀'
HEAL_KEYS = frozenset({KEY, KEY_02})

# 上游 r1 只有一条记录且 values 为空，数值写在常量中。
PROC_ATK_RATIO = 180.0
HEAL_ATK_RATIO = 100.0
# 未查到单独乘区的依据，按增伤区相加处理
DMG_PENALTY = -50.0
INTERVAL = 8.0
PROC_DELAY_FRAMES = 1

ICD_KEY = 'prizedisshinblade.icd'
PROC_KEY = 'prizedisshinblade.proc'


def passive_summary_with_heal(ranks):
    return {
        'proc_attack_ratio': PROC_ATK_RATIO,
        'heal_attack_ratio': HEAL_ATK_RATIO,
        'damage_bonus': DMG_PENALTY,
        'cooldown': INTERVAL,
    }


def passive_summary_no_heal(ranks):
    return {
        'proc_attack_ratio': PROC_ATK_RATIO,
        'damage_bonus': DMG_PENALTY,
        'cooldown': INTERVAL,
    }


def mechanisms_for(key, *, has_heal=True):
    source = f'weapon:{key}'
    trigger_effect = (
        f'1 帧后造成 {PROC_ATK_RATIO:.0f}% 攻击力的物理范围伤害，同时恢复等同于攻击力 {HEAL_ATK_RATIO:.0f}% 的生命值，进入 {INTERVAL:.0f} 秒限频'
        if has_heal
        else f'1 帧后造成 {PROC_ATK_RATIO:.0f}% 攻击力的物理范围伤害，进入 {INTERVAL:.0f} 秒限频'
    )
    return (
        {
            'id': f'{source}.penalty',
            'name': f'{PASSIVE_NAME}·伤害降低',
            'phase': 'collect',
            'condition': '常驻生效（不限伤害类型，附加伤害本身也受影响）',
            'effect': f'装备者造成的伤害降低 {abs(DMG_PENALTY):.0f}%',
            'implementation': 'gi_simulator.equipment.weapons.prized_isshin_blade.mechanics:collect_passive_buffs',
        },
        {
            'id': f'{source}.proc',
            'name': f'{PASSIVE_NAME}·祟灵',
            'phase': 'on_hit / battle',
            'condition': '装备者在前台以普通攻击、重击或下落攻击命中敌人且不在 8 秒限频内',
            'effect': trigger_effect,
            'implementation': 'gi_simulator.equipment.weapons.prized_isshin_blade.mechanics:trigger_cursed_spirit',
        },
        {
            'id': f'{source}.expiry',
            'name': '限频结束',
            'phase': 'expiry',
            'condition': '8 秒限频结束',
            'effect': '恢复可触发状态',
            'implementation': 'gi_simulator.equipment.weapons.prized_isshin_blade.mechanics:expire_in_place',
        },
    )


MECHANISMS = mechanisms_for(KEY, has_heal=True)
MECHANISMS_01 = mechanisms_for(KEY_01, has_heal=False)
MECHANISMS_02 = mechanisms_for(KEY_02, has_heal=True)

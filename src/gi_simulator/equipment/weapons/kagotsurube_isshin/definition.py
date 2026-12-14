"""笼钓瓶一心：身份、常量与机制索引。"""
SOURCE = 'weapon:kagotsurubeisshin'
KEY = 'kagotsurubeisshin'
IDENTITY = 11416
PASSIVE_NAME = '澄澄一心传'

# 上游 r1 只有一条记录且 values 为空，数值写在常量中。
PROC_ATK_RATIO = 180.0
ATK_PERCENT_BONUS = 15.0
DURATION = 8.0
INTERVAL = 8.0
PROC_DELAY_FRAMES = 1

BUFF_KEY = 'kagotsurubeisshin.buff'
ICD_KEY = 'kagotsurubeisshin.icd'
PROC_KEY = 'kagotsurubeisshin.proc'


def passive_summary(ranks):
    return {
        'proc_attack_ratio': PROC_ATK_RATIO,
        'attack_percent': ATK_PERCENT_BONUS,
        'duration': DURATION,
        'cooldown': INTERVAL,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.attack',
        'name': f'{PASSIVE_NAME}·攻击力提升',
        'phase': 'on_hit / collect',
        'condition': '装备者在前台以普通攻击、重击或下落攻击命中敌人且不在 8 秒限频内',
        'effect': f'获得 {ATK_PERCENT_BONUS:.0f}% 攻击力提升，持续 {DURATION:.0f} 秒（随面板快照），并进入 {INTERVAL:.0f} 秒限频',
        'implementation': 'gi_simulator.equipment.weapons.kagotsurube_isshin.mechanics:trigger_hewing_gale',
    },
    {
        'id': f'{SOURCE}.damage',
        'name': f'{PASSIVE_NAME}·切落风',
        'phase': 'on_hit / battle',
        'condition': '触发「澄澄一心传」后 1 帧（在触发帧锁面板，含刚获得的 15% 攻击力加成）',
        'effect': f'造成 {PROC_ATK_RATIO:.0f}% 攻击力的物理范围伤害',
        'implementation': 'gi_simulator.equipment.weapons.kagotsurube_isshin.mechanics:hewing_gale_damage',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '状态与限频结束',
        'phase': 'expiry',
        'condition': '8 秒攻击力提升或 8 秒限频结束',
        'effect': '移除攻击力提升或恢复可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.kagotsurube_isshin.mechanics:expire_in_place',
    },
)

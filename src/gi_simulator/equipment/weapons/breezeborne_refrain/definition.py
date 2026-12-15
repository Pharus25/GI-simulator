"""柔风游弦：身份、参数语义与机制索引。"""
SOURCE = 'weapon:breezebornerefrain'
KEY = 'breezebornerefrain'
IDENTITY = 15437
PASSIVE_NAME = '蝰蛇的谣歌'
HYMN_NAME = '纯净者的圣咏'
VIPER_NAME = '蛇信的死毒'

# 上游 r1～r5 values（百分点）：r1 为 20% 充能，24% 星烁增伤。
PARAMETER_SEMANTICS = ('energy_recharge', 'stellar_damage_bonus')

MAX_STACKS = 3
ICD_FRAMES = 2
ICD_SECONDS = ICD_FRAMES / 60
VIPER_SECONDS = 12
VIPER_FRAMES = VIPER_SECONDS * 60

ICD_KEY = 'breezebornerefrain.hymn_icd'
VIPER_KEY = 'breezebornerefrain.viper'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.er',
        'name': f'{PASSIVE_NAME}·充能',
        'phase': 'collect',
        'condition': '装备即生效',
        'effect': '元素充能效率提升',
        'implementation': 'gi_simulator.equipment.weapons.breezeborne_refrain.mechanics:collect_er_buff',
    },
    {
        'id': f'{SOURCE}.hymn',
        'name': HYMN_NAME,
        'phase': 'party_hit',
        'condition': '装备者的元素战技或元素爆发命中敌人前（不要求在场，不含反应伤害），'
                     '「蛇信的死毒」未生效且每 2 帧（0.03 秒）至多 1 层',
        'effect': '获得 1 层「纯净者的圣咏」，叠至 3 层时清零并进入 12 秒「蛇信的死毒」',
        'implementation': 'gi_simulator.equipment.weapons.breezeborne_refrain.mechanics:on_skill_or_burst_hit',
    },
    {
        'id': f'{SOURCE}.viper',
        'name': VIPER_NAME,
        'phase': 'party_buffs',
        'condition': '「蛇信的死毒」持续 12 秒（720 帧）期间；多名装备者不叠加，取最高精炼',
        'effect': '全队造成的星烁反应伤害提升',
        'snapshot': 'live',
        'implementation': 'gi_simulator.equipment.weapons.breezeborne_refrain.mechanics:party_stellar_buffs',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '状态到期',
        'phase': 'expiry',
        'condition': '2 帧叠层间隔或 12 秒「蛇信的死毒」结束（到期帧仍生效，下一帧失效）',
        'effect': '恢复叠层资格或结束「蛇信的死毒」',
        'implementation': 'gi_simulator.equipment.weapons.breezeborne_refrain.mechanics:expire_breezeborne_refrain',
    },
)

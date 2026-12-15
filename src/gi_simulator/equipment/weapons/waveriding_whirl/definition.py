"""乘浪的回旋：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:waveridingwhirl'
KEY = 'waveridingwhirl'
IDENTITY = 14430
PASSIVE_NAME = '长牙飞去来'

# 上游 r1～r5 values：r1 为 20%（基础生命值上限提升，百分点）、12%（每名水元素角色额外提升，百分点）、24%（额外提升上限，百分点）。
PARAMETER_SEMANTICS = ('base_hp_percent', 'per_hydro_hp_percent', 'max_hydro_hp_percent')

BUFF_SECONDS = 10
BUFF_FRAMES = BUFF_SECONDS * 60
COOLDOWN_SECONDS = 15
COOLDOWN_FRAMES = COOLDOWN_SECONDS * 60
BUFF_KEY = 'waveridingwhirl.buff'
ICD_KEY = 'waveridingwhirl.icd'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_SECONDS,
        'cooldown': COOLDOWN_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.whirl',
        'name': PASSIVE_NAME,
        'phase': 'on_cast / collect',
        'condition': '装备者在前台施放元素战技（每 15 秒至多触发一次）',
        'effect': '10 秒内生命值上限提升 values[0] + min(values[2], 队内水元素角色数 × values[1])（普通属性增益，非 Extra；游泳体力不模拟）',
        'implementation': 'gi_simulator.equipment.weapons.waveriding_whirl.mechanics:on_skill_cast',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '10 秒持续时间结束或 15 秒冷却结束（到期帧仍生效，下一帧失效）',
        'effect': '清除生命值上限加成或恢复触发冷却',
        'implementation': 'gi_simulator.equipment.weapons.waveriding_whirl.mechanics:expire_waveriding_whirl',
    },
)

"""雪葬的星银：身份、参数语义与机制索引。"""
SOURCE = 'weapon:snowtombedstarsilver'
KEY = 'snowtombedstarsilver'
IDENTITY = 12411
PASSIVE_NAME = '霜葬'

# 上游 r1～r5 values：60%～100% 触发概率（百分点）/ 80%～140% 基础倍率 / 200%～360% 冰元素影响下倍率。
PARAMETER_SEMANTICS = ('proc_probability_percent', 'damage_from_attack', 'cryo_damage_from_attack')

COOLDOWN = 10
DAMAGE_DELAY_FRAMES = 1
CRYO_AURAS = ('cryo', 'frozen')


def cooldown_key_for(weapon_key):
    """按武器键生成冷却状态键，保证同效果武器互不串用。"""
    return f'{weapon_key}.cooldown'


COOLDOWN_KEY = cooldown_key_for(KEY)


def passive_summary(ranks):
    return dict(
        probability=ranks[0] / 100,
        damage_from_attack=ranks[1],
        cryo_damage_from_attack=ranks[2],
        cooldown=COOLDOWN,
    )


def mechanisms_for(key, name=PASSIVE_NAME):
    """同效果的霜葬系列武器（雪葬的星银、龙脊长枪）各自的机制索引。"""
    return (
        {
            'id': f'weapon:{key}.proc',
            'name': name,
            'phase': 'hit',
            'condition': '装备者在前台以普通攻击或重击命中敌人、不在 10 秒冷却中，且按精炼 60%～100% 概率判定成功'
                         '（精炼 5 概率 100% 或武器设为必定触发 always_proc 时跳过概率判定；概率失败不进入冷却）',
            'effect': '触发时锁定面板与倍率（敌人处于冰附着或冻结下改用 200%～360%，否则 80%～140%），'
                      '1 帧后造成对应攻击力倍率的物理伤害，并进入 10 秒冷却',
            'implementation': 'gi_simulator.equipment.weapons.snowtombed_starsilver.mechanics:trigger_proc',
        },
    )


MECHANISMS = mechanisms_for(KEY, PASSIVE_NAME)
DRAGONSPINE_MECHANISMS = mechanisms_for('dragonspinespear', PASSIVE_NAME)

"""终末嗟叹之诗：身份、参数语义与机制索引。"""
SOURCE = 'weapon:elegyfortheend'
KEY = 'elegyfortheend'
IDENTITY = 15503

# 上游 r1～r5 values（百分点与数值）：r1 为 60 / 100 / 20%。
PARAMETER_SEMANTICS = ('elemental_mastery', 'song_elemental_mastery', 'song_attack_percent')

SONG_NAME = '千年的大乐章·别离之歌'
SIGILS_TO_TRIGGER = 4
SIGIL_INTERVAL = 0.2
SONG_DURATION = 12
SIGIL_COOLDOWN = 20
SIGIL_DAMAGE_TYPES = ('skill', 'burst')
# 「千年的大乐章」同类数值不叠加：攻击力与松籁响起之时、苍古自由之誓共用互斥组。
MILLENNIAL_ATTACK_GROUP = 'millennial_movement.attack'
MILLENNIAL_EM_GROUP = 'millennial_movement.elemental_mastery'

SIGIL_ICD_KEY = f'{KEY}.sigil_icd'
COOLDOWN_KEY = f'{KEY}.cooldown'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MECHANICS = 'gi_simulator.equipment.weapons.elegy_for_the_end.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.mastery',
        'name': '元素精通提高',
        'phase': 'collect',
        'condition': '装备即生效',
        'effect': '装备者的元素精通按精炼提高',
        'implementation': f'{_MECHANICS}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.sigil',
        'name': '追思之符',
        'phase': 'hit',
        'condition': '元素战技或元素爆发命中敌人（前后台均可），每 0.2 秒至多一次，不在二十秒冷却中',
        'effect': '获得一枚追思之符',
        'implementation': f'{_MECHANICS}:gain_sigil',
    },
    {
        'id': f'{SOURCE}.song',
        'name': SONG_NAME,
        'phase': 'hit',
        'condition': '拥有四枚追思之符',
        'effect': '消耗全部符，全队十二秒元素精通与攻击力提升（同类千年大乐章效果不叠加），二十秒内不再获得符',
        'implementation': f'{_MECHANICS}:gain_sigil',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '限频与冷却结束',
        'phase': 'expiry',
        'condition': '追思之符限频或二十秒冷却结束',
        'effect': '恢复可获得追思之符',
        'implementation': f'{_MECHANICS}:expire_elegy',
    },
)

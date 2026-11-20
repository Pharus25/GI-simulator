"""昔时之歌：身份、件数规则与机制索引。"""
SOURCE = 'artifact:songofdayspast'
KEY = 'songofdayspast'
IDENTITY = 15033

EFFECT_2PC = "治疗加成提高15%。"
EFFECT_4PC = "装备者对队伍中的角色进行治疗时，将产生持续6秒的渴盼效果，记录治疗的生命值回复量（包括溢出值）。持续时间结束时，渴盼效果将转变为「彼时的浪潮」效果：队伍中自己的当前场上角色的普通攻击、重击、下落攻击、元素战技与元素爆发命中敌人时，将基于渴盼效果所记录的回复量的8%提高造成的伤害，「彼时的浪潮」将在生效5次或10秒后移除。一次渴盼效果至多记录15000点回复量，同时至多存在一个，能够记录多个装备者的产生的回复量；装备者处于队伍后台时，依然能触发该效果。"

HEALING_BONUS = 15
YEARNING_NAME = '渴盼'
WAVES_NAME = '彼时的浪潮'
YEARNING_DURATION = 6
WAVES_DURATION = 10
WAVES_HITS = 5
DAMAGE_RATIO = .08
MAX_RECORDED = 15000
WAVE_DAMAGE_TYPES = ('normal', 'charged', 'plunge', 'skill', 'burst')
YEARNING_KEY = 'songofdayspast.yearning'
WAVES_KEY = 'songofdayspast.waves'

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'healing_bonus': HEALING_BONUS}, 'damage_types': []},
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {},
            'damage_types': list(WAVE_DAMAGE_TYPES),
            'condition': ('装备者治疗时开始六秒的渴盼（同时至多一个，多名装备者的治疗记入同一个，含溢出，至多 15000）；结束后转为彼时的浪潮：'
                          '当前场上角色的普攻、重击、下落、战技、爆发命中时附加记录量 8% 的基础伤害，生效 5 次或 10 秒后移除。'),
        },
    ),
}

MECHANISMS = (
    {'id': 'artifact:songofdayspast.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect',
     'condition': '至少装备2件', 'effect': '治疗加成提高15%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:songofdayspast.yearning', 'name': YEARNING_NAME, 'phase': 'healing',
     'condition': '至少装备4件，装备者进行治疗（前后台均可）', 'effect': '开始或延续六秒的渴盼，记录治疗量（含溢出，至多 15000；多名装备者共用一个）',
     'implementation': 'gi_simulator.equipment.artifacts.song_of_days_past.mechanics:record_healing'},
    {'id': 'artifact:songofdayspast.waves', 'name': WAVES_NAME, 'phase': 'party_hit',
     'condition': '渴盼结束后十秒内，当前场上角色的普攻、重击、下落、战技或爆发命中', 'effect': '附加记录量 8% 的基础伤害，至多 5 次',
     'implementation': 'gi_simulator.equipment.artifacts.song_of_days_past.mechanics:wave_hit'},
    {'id': 'artifact:songofdayspast.expiry', 'name': '效果转变与结束', 'phase': 'expiry',
     'condition': '渴盼六秒或彼时的浪潮十秒结束', 'effect': '渴盼转为彼时的浪潮；彼时的浪潮移除',
     'implementation': 'gi_simulator.equipment.artifacts.song_of_days_past.mechanics:expire_song'},
)

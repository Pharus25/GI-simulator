"""Chinese names for character-specific actions, shown by the browser frontend (web/).

``MANUAL`` actions are written by hand in a rotation (aimed shots, charge levels, alternate holds).
``AUTO`` actions are ones the engine switches to by itself — stance forms resolved from ``normal`` /
``skill`` / ``burst`` (the adapter's ``resolve_action``), or follow-ups the engine starts on its own —
so a rotation normally never names them; they are still accepted, and the names label them wherever
they appear. Generic actions (``skill_hold``, plunges, ``aimed_shot`` …) are named in the frontend;
list one here only to give a character its own wording (Bennett's two charge levels).

tests/test_web.py checks that every action a character declares beyond the common ones is listed here.
"""
MANUAL = 'manual'
AUTO = 'auto'


def _hits(prefix, label, count, kind=AUTO, first=1):
    return {f'{prefix}{n}': (f'{label}第 {n} 段', kind) for n in range(first, first + count)}


def _plunges(prefix, label, kind=AUTO):
    # 形态下落的碰撞键由引擎在 ``<前缀>low_plunge[collision=1]`` 中使用，不单独作为动作提供。
    return {f'{prefix}plunge_collision': (f'{label}·下坠伤害', AUTO),
            f'{prefix}low_plunge': (f'{label}·低空下落', kind),
            f'{prefix}high_plunge': (f'{label}·高空下落', kind)}


AIMED = {'aimed_shot': ('瞄准射击', MANUAL)}
CHARGE_1 = {'charged_attack_1': ('一段蓄力瞄准射击', MANUAL)}

ACTION_NAMES: dict[str, dict[str, tuple[str, str]]] = {
    'albedo': {'transient_blossom': ('刹那之花', AUTO), 'fatal_blossom': ('生灭之花', AUTO)},
    'alhaitham': {**{f'projection_{n}': (f'{n} 枚光幕攻击', AUTO) for n in (1, 2, 3)},
                  'burst_mirrors': ('殊境·显象缚结·返还琢光镜', AUTO)},
    'aloy': AIMED,
    'amber': {**AIMED, 'bunny_explode': ('兔兔伯爵·爆炸', AUTO), 'bunny_manual_explode': ('兔兔伯爵·被击中引爆', AUTO)},
    'arlecchino': {'directive_tick': ('血偿勒令伤害', AUTO), 'c2_bloodfire': ('二命·血火追击', AUTO)},
    'bennett': {'skill_hold': ('长按 E·一段蓄力', MANUAL), 'skill_hold_2': ('长按 E·二段蓄力', MANUAL)},
    'candace': {'wave': ('水波冲击', AUTO), 'overflow': ('六命·衍潮冲击', AUTO)},
    'chasca': {**AIMED, 'skill_exit': ('结束夜魂加持', AUTO), 'multitarget_normal': ('多重瞄准·点按', AUTO),
               'blessing_dash': ('夜魂加持冲刺', AUTO), 'burning_shell': ('焕光追影弹', AUTO),
               **{f'charged_shadowhunt_{n}': (f'多重瞄准·装填 {n} 枚', MANUAL) for n in range(1, 7)}},
    'charlotte': {'spiritbreath_thorn': ('灵息之刺', AUTO), 'snappy_mark': ('瞬时剪影·印记', AUTO),
                  'focused_mark': ('聚焦印象·印记', AUTO), 'kamera_tick': ('临事场域·相机攻击', AUTO),
                  'c6_coordinated': ('六命·温亨廷先生协同攻击', AUTO)},
    'chevreuse': {'arkhe': ('流涌之刃', AUTO), 'c2_explosion': ('二命·连锁殉爆', AUTO),
                  'heal_tick': ('持续治疗', AUTO), 'c6_heal': ('六命·治疗', AUTO)},
    'chiori': {'skill_recast': ('再按 E·上挑攻击', AUTO), 'tamoto': ('袖·攻击', AUTO),
               'tamoto_construct': ('袖·造物追加', AUTO), 'a1_tapestry': ('量体裁衣·上挑攻击', AUTO),
               'kinu': ('二命·小绢', AUTO)},
    'clorinde': {**_hits('vigil_normal_attack_', '夜巡·驰猎', 3), 'impale': ('夜巡·贯夜', AUTO)},
    'collei': {**AIMED, 'sprout': ('新叶', AUTO), 'leap': ('猫猫秘宝·跃动', AUTO),
               'c6_mini_cuilein': ('六命·迷你柯里安巴', AUTO)},
    'columbina': {'charged_moondew': ('月露涤荡', MANUAL)},
    'cyno': {'mortuary_rite': ('冥祭', AUTO), **_hits('pactsworn_normal_', '启途誓使·普攻', 5),
             'pactsworn_charged': ('启途誓使·重击', AUTO), **_plunges('pactsworn_', '启途誓使')},
    'dehya': {'skill_recast': ('再按 E·剑域炽焰', AUTO), 'skill_field': ('领域伤害', AUTO),
              'flame_manes_fist': ('炽鬃拳', AUTO), 'incineration_drive': ('焚落踢', AUTO)},
    'diona': {**AIMED, 'field_tick': ('冰气酒雾领域·持续伤害', AUTO)},
    'dori': {'after_sales_round': ('售后服务弹', AUTO), 'jinni_connector': ('灯中幽精·连接伤害', AUTO),
             'c2_jinni_toop': ('特许经营·镇灵炮', AUTO)},
    'durin': {'skill_white': ('转变·白化之是', AUTO), 'skill_black': ('转变·黑度之否', AUTO),
              'burst_white_dot': ('白焰之龙', AUTO), 'burst_black_dot': ('黑蚀之龙', AUTO)},
    'eula': {'icewhirl_brand': ('冰涡之剑', AUTO), 'shattered_lightfall_sword': ('破碎光降之剑', AUTO),
             'lightfall_sword': ('光降之剑', AUTO)},
    'fischl': {**AIMED, 'skill_recast': ('再按 E·重新召唤奥兹', MANUAL), 'oz_summon': ('奥兹·召唤伤害', AUTO),
               'oz_tick': ('奥兹·攻击', AUTO), 'a4': ('突破四·协同落雷', AUTO), 'c6': ('六命·协同攻击', AUTO),
               'c4_heal': ('四命·治疗', AUTO)},
    'faruzan': {**AIMED, 'pressurized_collapse': ('风压坍陷', AUTO)},
    'flins': {'skill_spearstorm': ('北国枪阵', AUTO), **_hits('flame_normal_attack_', '幽焰显迹·普攻', 5),
              'flame_charged_attack': ('幽焰显迹·重击', AUTO), 'burst_symphony': ('雷霆交响', AUTO)},
    'freminet': {'pers_frost': ('浮冰增压·霜寒', AUTO), 'shattering_pressure': ('浮冰增压·高压粉碎', AUTO),
                 'spiritbreath_thorn': ('浮冰增压·灵息之刺', AUTO)},
    'ganyu': {**AIMED, **CHARGE_1},
    'gorou': {**AIMED, 'crystal_collapse': ('岩晶崩破', AUTO)},
    'ifa': {
        'tonic_normal_tap': ('夜魂加持·点按援护射击', AUTO),
        'tonic_normal_hold': ('夜魂加持·长按援护射击', AUTO),
        'c6_tonic_shot': ('六命·额外秘药弹', AUTO),
        'skill_exit': ('结束夜魂加持', AUTO),
        'skill_low_plunge': ('夜魂加持·下落攻击', AUTO),
        'blessing_dash': ('夜魂加持·冲刺', AUTO),
        'burst_blessing': ('复合镇静域（夜魂加持）', AUTO),
        'sedation_mark': ('镇静标记', AUTO),
    },
    'iansan': {'swift_stormflight': ('夜魂状态·雷霆飞缒', AUTO)},
    'jahoda': AIMED,
    'kaveh': {'light': ('六命·天园之光', AUTO)},
    'kachina': {
        'skill_ride': ('再按 E·搭乘冲天转转', AUTO),
        'skill_dismount': ('再按 E·脱离冲天转转', AUTO),
        'ride_slam': ('冲天转转·搭乘冲击', AUTO),
        'twirly_tick': ('冲天转转·独立冲击', AUTO),
    },
    'kaedeharakazuha': {'midare_ranzan': ('乱岚拨止', AUTO)},
    'kamisatoayaka': {'senho': ('霰步', AUTO)},
    'kamisatoayato': {**_hits('shunsuiken_normal_attack_', '瞬水剑', 3), 'water_illusion': ('水影', AUTO),
                      'bloomwater_tick': ('水花剑', AUTO), 'c6_shunsuiken': ('六命·追加瞬水剑', AUTO)},
    'keqing': {'skill_recast': ('再按 E·雷楔突进', AUTO)},
    'kinich': {'cannon': ('迴猎贯鳞炮', AUTO), 'cannon_hold': ('迴猎贯鳞炮（长按）', AUTO),
               **_hits('loop_shot_', '环绕射击', 2)},
    'kujousara': {**AIMED, 'ambush': ('天狗咒雷·伏', AUTO), 'ambush_c2': ('鸦羽·天狗咒雷·伏', AUTO)},
    'lanyan': {'ring': ('翦月环', AUTO)},
    'layla': {'shooting_star': ('垂裳端凝之夜·飞星', AUTO), 'starlight_slug': ('星流摇床之梦·星光弹', AUTO)},
    'linnea': {**AIMED, 'skill_feed': ('连续点按·百万吨重锤', MANUAL), 'lumi_tick': ('露米·攻击', AUTO),
               'heal_tick': ('绝境生存指南·持续治疗', AUTO)},
    'lohen': {**_hits('qimou_normal_attack_', '奇谋·普攻', 5),
              'qimou_charged_attack': ('奇谋·重击', AUTO), **_plunges('qimou_', '奇谋'),
              'skill_etched': ('镂骨彻心', MANUAL)},
    'lynette': {'surging_blade': ('流涌之刃', AUTO), 'bogglecat_tick': ('惊奇猫猫盒·攻击', AUTO),
                'vivid_shot': ('彩练术弹', AUTO)},
    'lyney': {**AIMED, **CHARGE_1, 'skill_burst': ('眩惑光戏法（大魔术期间）', AUTO)},
    'mitya': {'skill_recast': ('再按 E·切换炉心状态', MANUAL), 'core_tick': ('稳态炉心·攻击', AUTO)},
    'mavuika': {**_hits('bike_attack_', '驰轮车·普攻', 5), 'ring': ('焚曜之环·攻击', AUTO),
                'skill_recast': ('再按 E·切换焚曜之环 / 驰轮车', MANUAL)},
    'mona': {'torrent': ('虚实流动', AUTO)},
    'mualani': {'skill_exit': ('结束夜魂加持', AUTO), 'shark_bite': ('鲨鲨撕咬', AUTO),
                'surging_bite': ('巨浪鲨鲨撕咬', AUTO), 'missile': ('额外鲨鲨飞弹', AUTO)},
    'nefer': {'phantasm': ('幻戏', MANUAL)},
    'neuvillette': {'charged_attack_short': ('重击（不进入衡平推裁）', MANUAL), 'judgment_drain': ('衡平推裁·生命值消耗', AUTO),
                    'droplet_heal': ('源水之滴·治疗', AUTO)},
    'nilou': {**_hits('dance_', '剑舞步', 3), **_hits('whirl_', '旋舞步', 3)},
    'odette': {'skill_recast': ('破晓终奏', AUTO)},
    'ororon': {**AIMED, 'soundwave': ('音波碰撞', AUTO)},
    'qiqi': {'herald_tick': ('寒病鬼差·攻击', AUTO), 'herald_heal': ('寒病鬼差·治疗', AUTO),
             'talisman_heal': ('度厄真符·治疗', AUTO), 'coordinated': ('寒病鬼差·协同攻击', AUTO)},
    'raidenshogun': {**_hits('isshin_normal_attack_', '梦想一心·普攻', 5),
                     'isshin_charged_attack': ('梦想一心·重击', AUTO), **_plunges('isshin_', '梦想一心')},
    'sayu': {'skill_windwheel_elemental': ('风风轮·附带元素伤害', AUTO),
             'skill_kick_elemental': ('风风轮舞踢·附带元素伤害', AUTO),
             'daruma': ('不倒貉貉·行动', AUTO)},
    'sethos': {**AIMED, **CHARGE_1},
    'sigewinne': {**AIMED, 'charged_attack_1': ('满蓄力瞄准射击', MANUAL), 'bubble_bounce': ('激愈水球·弹跳', AUTO),
                  'surging_blade': ('流涌之刃', AUTO)},
    'skirk': {'burst_ruin': ('极恶技·灭', AUTO), 'burst_extinction': ('极恶技·尽', AUTO),
              **_hits('flash_normal_attack_', '七相一闪·普攻', 5), 'flash_charged_attack': ('七相一闪·重击', AUTO),
              **_plunges('flash_', '七相一闪')},
    'tartaglia': {**AIMED, 'skill_exit': ('退出近战状态', AUTO), **_hits('melee_normal_attack_', '近战·普攻', 6),
                  'melee_charged_attack': ('近战·重击', AUTO), 'burst_melee': ('尽灭水光（近战）', AUTO)},
    'tighnari': {**AIMED, **CHARGE_1},
    'traveleranemo': {'wind_blade': ('裂空之风·风刃', AUTO), 'vortex_absorb': ('风涡剑·附加元素伤害', AUTO),
                      'tornado_tick': ('风息激荡·龙卷风', AUTO), 'tornado_absorb': ('风息激荡·附加元素伤害', AUTO),
                      'a4_heal': ('复苏之风·持续治疗', AUTO)},
    'travelerdendro': {'lamp_tick': ('草灯莲攻击', AUTO), 'lamp_explode': ('草灯莲·激烈爆发', AUTO)},
    'travelerelectro': {'falling_thunder': ('威光落雷', AUTO)},
    'travelergeo': {'a4_collapse': ('狂乱的崩岩·崩毁', AUTO), 'c2_explosion': ('二命·不稳的熔岩', AUTO)},
    'travelerhydro': {'dewdrop': ('露滴', AUTO), 'torrent_surge': ('喷发激流', AUTO),
                      'spiritbreath_thorn': ('灵息之刺', AUTO)},
    'travelerpyro': {'blazing_threshold': ('焰烈之槛', AUTO), 'scorching_threshold': ('灼火之槛', AUTO)},
    'valeriy': {'mortar_shot': ('臼炮直射·抵近轰击', AUTO)},
    'varesa': {**_hits('fiery_normal_attack_', '炽热激情·普攻', 3), 'fiery_charged_attack': ('炽热激情·重击', AUTO),
               **_plunges('fiery_', '炽热激情'), 'fiery_skill': ('炽热激情·战技', AUTO),
               'fiery_skill_free': ('炽热激情·战技（不进冷却）', AUTO), 'fiery_burst': ('炽热激情·爆发', AUTO),
               'burst_kablam': ('大火山崩落', AUTO)},
    'varka': {'four_winds': ('四风将起', AUTO), 'azure_devour': ('苍噬', AUTO)},
    'venti': {**AIMED, 'burst_dot': ('风神之诗·持续伤害', AUTO), 'burst_absorb': ('风神之诗·附加元素伤害', AUTO)},
    'vesna': {'windborne': ('翔风剑', AUTO), 'transpose': ('翔风剑·变移', AUTO)},
    'wanderer': {'skill_exit': ('退出优风倾姿', AUTO), **_hits('windfavored_normal_', '优风倾姿·普攻', 3),
                 'windfavored_charged': ('优风倾姿·重击', AUTO), 'windfavored_dash': ('优风倾姿·冲刺', AUTO),
                 'windfavored_jump': ('优风倾姿·跳跃', AUTO), 'windfavored_burst': ('优风倾姿·爆发', AUTO),
                 'a4_arrow': ('突破四·风矢', AUTO), 'c6_extra': ('六命·追加攻击', AUTO)},
    'xianyun': {'skill_2': ('朝起鹤云·第二跳', AUTO), 'skill_3': ('朝起鹤云·第三跳', AUTO),
                **{f'driftcloud_wave_{n}': (f'闲云冲击波（{n} 跳后）', AUTO) for n in (1, 2, 3)},
                'starwicker': ('竹星', AUTO), 'heal_tick': ('暮集竹星·持续治疗', AUTO)},
    'xilonen': {'skill_exit': ('结束夜魂加持', AUTO), **_hits('roller_attack_', '刃轮巡猎', 4),
                'rhythm_heal': ('欢兴律动·治疗', AUTO)},
    'xinyan': {'shield_dot': ('热情拂扫·三级护盾持续伤害', AUTO), 'riff_dot': ('叛逆刮弦·火元素持续伤害', AUTO),
               'c2_pulse': ('二命·护盾脉冲', AUTO)},
    'yelan': AIMED,
    'yoimiya': {**AIMED, 'aurous_blaze': ('琉金火光·爆炸', AUTO),
                **{f'c6_kindling_{n}': (f'六命·额外焰硝矢 {n}', AUTO) for n in range(1, 6)}},
    'yumemizukimizuki': {'skill_cancel': ('结束梦浮', AUTO), 'cloud': ('梦浮·持续攻击', AUTO),
                         'snack': ('梦念冲击波', AUTO)},
    'zibai': {'skill_stride': ('灵驹飞踏', AUTO), **_hits('phase_normal_attack_', '月转时隙·普攻', 4),
              'phase_charged_attack': ('月转时隙·重击', AUTO)},
}


def action_names(character: str) -> dict[str, tuple[str, str]]:
    return ACTION_NAMES.get(character, {})

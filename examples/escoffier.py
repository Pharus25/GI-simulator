"""Compare a level-100 C6 Escoffier build against in-game numbers.

Run: python -m examples.escoffier
Optional: --cryo-aura (Cryo resonance condition), --enemy-level, --resistance.
Artifact inputs below INCLUDE main stats; they must not be added twice.
Each action prints its buffs through the shared calculate_action logger.
"""
import argparse

from enka.enums.gi import FightPropType

from gi_simulator import (
    ActionRequest, Buff, Enemy, PartyMember, apply_action_result, artifacts_from_stats,
    calculate_action, load_character, load_weapon, get_character_state, resolve_character_id,
)
from gi_simulator.engine.stats import fight_value
from gi_simulator.skills.escoffier import actions as escoffier


ARTIFACT_TOTALS = {
    'hp': 4780, 'attack': 1197, 'defense': 16, 'crit_rate': 58.3,
    'crit_damage': 135.2, 'energy_recharge': 27.9, 'cryo_damage_bonus': 46.6,
}


def make_request(*, enemy_level=110, resistance=10, cryo_aura=False):
    character = load_character('escoffier', level=100, ascension=6)
    weapon = load_weapon('symphonistofscents', level=90, ascension=6, refinement=5)
    base_attack = (fight_value(character, FightPropType.FIGHT_PROP_BASE_ATTACK)
                   + weapon.to_display_dict()['base_attack'])
    # The supplied 1197 is an already converted ATK contribution, not 1197 flat
    # substat ATK. Keep the actual mains, and represent the unknown remainder as
    # equivalent flat ATK for THIS fixed character/weapon base ATK. This does not
    # reconstruct actual substat rolls; recompute if the level/weapon changes.
    remaining_attack = ARTIFACT_TOTALS['attack'] - 311 - base_attack * .466
    artifacts = artifacts_from_stats(
        main_stats={'sands': 'attack_percent', 'goblet': 'cryo_damage_bonus', 'circlet': 'crit_damage'},
        substats={
            'flat_hp': ARTIFACT_TOTALS['hp'] - 4780,
            'flat_attack': remaining_attack,
            'flat_defense': ARTIFACT_TOTALS['defense'],
            'crit_rate': ARTIFACT_TOTALS['crit_rate'],
            'crit_damage': ARTIFACT_TOTALS['crit_damage'] - 62.2,
            'energy_recharge': ARTIFACT_TOTALS['energy_recharge'],
        },
        sets={'goldentroupe': 4},
    )
    # Conditional attack CR must not raise the character's panel CR or the C4
    # healing proc chance. All damage rows use one of these attack categories.
    buffs = [Buff(name='冰元素共鸣：敌人处于冰附着或冻结状态', crit_rate=15,
                  damage_types=['normal', 'charged', 'plunge', 'skill', 'burst'])] if cryo_aura else []
    # Three Cryo + one Hydro: no Hydro resonance. Teammates cast no skills;
    # Chongyun does NOT infuse Escoffier's normal attacks in this example.
    return ActionRequest(
        action=escoffier.cast_skill(level=10),
        party=[
            PartyMember(character=character, constellation=6, weapon=weapon,
                        artifacts=artifacts, buffs=buffs),
            PartyMember(character=load_character('kaeya')),
            PartyMember(character=load_character('chongyun')),
            PartyMember(character=load_character('barbara')),
        ],
        enemy=Enemy(level=enemy_level, resistance=resistance),
    )


def carry(request, result):
    return apply_action_result(request, result)


def prepared_request(base, *, sweet_echo=False):
    # E hits first: C1 and the 55% Hydro/Cryo shred now apply to later hits.
    # Weapon healing bonus is NOT present unless we explicitly cast Q below.
    print('\n准备：释放战技，施加一命效果与水冰减抗')
    result = calculate_action(base, print_buffs=True)
    request = carry(base, result)
    if sweet_echo:
        request.action = escoffier.cast_burst(level=10)
        print('\n准备：释放爆发，通过治疗触发甘美回奏')
        request = carry(request, calculate_action(request, print_buffs=True))
    return request


def position(request, *, off_field=False, recently_swapped=False):
    result = request.model_copy(deep=True)
    result.active_index = 1 if off_field else 0
    from gi_simulator import EquipmentState
    identity = result.party[0].character.id
    state = result.equipment_states.setdefault(identity, EquipmentState())
    state.effect('artifact:goldentroupe').recent_switch = recently_swapped
    return result


def panel(request):
    from gi_simulator.engine.member_stats import resolve_member_stats
    return resolve_member_stats(request, 0)


def damage_rows(request):
    rows = []
    # Independent observations of the same prepared state, not a time sequence.
    for label, factory in [('普攻第一段', escoffier.cast_normal_attack_1),
                           ('普攻第二段', escoffier.cast_normal_attack_2),
                           ('普攻第三段', escoffier.cast_normal_attack_3)]:
        current = position(request)
        current.action = factory(level=10)
        print(f'\n{label}')
        result = calculate_action(current, print_buffs=True)
        for index, hit in enumerate(result.damages, 1):
            suffix = f'·第{index}次命中' if len(result.damages) > 1 else ''
            rows.append((label + suffix, hit))
    for label, off_field, recent in [('前台超过2秒', False, False),
                                     ('前台登场2秒内', False, True), ('后台', True, False)]:
        current = position(request, off_field=off_field, recently_swapped=recent)
        current.action = escoffier.cast_skill_tick(level=10)
        print(f'\n战技持续·{label}')
        rows.append((f'战技持续·{label}', calculate_action(current, print_buffs=True).damages[0]))
        current.action = escoffier.cast_c6_followup()
        get_character_state(current, 'escoffier').c6_ready = True
        print(f'\n六命追加·{label}')
        rows.append((f'六命追加·{label}', calculate_action(current, print_buffs=True).damages[0]))
    current = position(request)
    current.action = escoffier.cast_burst(level=10)
    print('\n元素爆发·前台已有减抗')
    rows.append(('元素爆发·前台已有减抗', calculate_action(current, print_buffs=True).damages[0]))
    return rows


def healing_rows(request):
    current = position(request)
    current.action = escoffier.cast_burst(level=10)
    print('\n爆发初始治疗·每人')
    result = calculate_action(current, print_buffs=True)
    rows = [('爆发初始治疗·每人', result.healings[0].healing.amount)]
    # Deliberately carry only the C4 counter here. Applying the NEW weapon buff
    # would mix the two comparison columns. Each row is an independent sample.
    current.character_states[resolve_character_id('escoffier')] = get_character_state(result, 'escoffier').model_copy(deep=True)
    current.action = escoffier.recovery_tick()
    for mode, label in [('none', '康复食疗·四命未触发'),
                        ('triggered', '康复食疗·四命触发'), ('expected', '康复食疗·期望')]:
        get_character_state(current, 'escoffier').c4_mode = mode
        print(f'\n{label}')
        rows.append((label, calculate_action(current, print_buffs=True).healings[0].healing.amount))
    return rows


def print_damage(rows):
    print('项目 | 未暴击 | 暴击 | 期望（非单次跳字）')
    for label, hit in rows:
        print(f'{label} | {hit.non_critical:.2f} | {hit.critical:.2f} | {hit.expected:.2f}')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--enemy-level', type=int, default=110)
    parser.add_argument('--resistance', type=float, default=10, help='敌人基础抗性，百分数')
    parser.add_argument('--cryo-aura', action='store_true', help='启用敌人冰附着/冻结时的冰共鸣15%%暴击率')
    args = parser.parse_args(argv)
    base = make_request(enemy_level=args.enemy_level, resistance=args.resistance, cryo_aura=args.cryo_aura)
    print('100级爱可菲 / 6命 / 天赋基础10-10-10，实际10-13-13')
    print('90级精5香韵奏者 / 黄金剧团4件 / 攻击沙、冰伤杯、爆伤头（五星+20）')
    print('圣遗物主副词条合计：', ARTIFACT_TOTALS)
    print('1197为圣遗物攻击总贡献；代码按固定基础攻击等效还原，未重复计算主词条。')
    print(f'敌人{args.enemy_level}级，物理/冰基础抗性均为{args.resistance:g}%；无反应、食物或队友技能。')
    print('队伍：爱可菲、凯亚、重云、芭芭拉（3冰1水；普攻无附魔）。')
    print('冰共鸣条件：', '启用15%暴击率' if args.cryo_aura else '未启用；敌人有冰附着/冻结时加 --cryo-aura')
    print('冰共鸣仅提高符合条件的伤害暴击率，不计入面板或四命治疗触发概率。')
    print('普通攻击不享受一命冰暴伤及水冰减抗；二命不加成爱可菲自身。')
    print('以下为独立条件对照，未模拟完整时间轴；输入面板已四舍五入，实测可能有小幅差异。')

    fresh = base.model_copy(deep=True)
    fresh.action = escoffier.cast_burst(level=10)
    print('\n首次直接爆发（未先用战技减抗、无甘美回奏；一命在本次施放生效）')
    first = calculate_action(fresh, print_buffs=True)
    print_damage([('首次爆发', first.damages[0])])
    print(f'本次初始治疗/人：{first.healings[0].healing.amount:.2f}；治疗后才获得甘美回奏。')

    for sweet_echo in (False, True):
        print('\n' + ('甘美回奏生效（治疗后3秒内）' if sweet_echo else '无甘美回奏'))
        request = prepared_request(base, sweet_echo=sweet_echo)
        print('已有一命冰伤暴伤+60%，敌人水冰抗性已降低55%；持续时间分别为15秒、12秒。')
        for off_field in (False, True):
            stats = panel(position(request, off_field=off_field))
            print(('后台面板' if off_field else '前台面板') +
                  f"：生命{stats['hp']:.2f} 攻击{stats['attack']:.2f} 防御{stats['defense']:.2f} "
                  f"暴击率{stats['crit_rate']*100:.2f}% 爆伤{stats['crit_damage']*100:.2f}% "
                  f"充能{stats['energy_recharge']*100:.2f}% 冰伤46.60%（面板爆伤不含一命条件加成）")
        print_damage(damage_rows(request))
        healings = healing_rows(request)
        print('治疗项目 | 单次理论治疗量（不扣满血溢出）')
        for label, amount in healings:
            print(f'{label} | {amount:.2f}')
    print('\n前台超过2秒：剧团战技增伤45%；登场2秒内或后台：70%。后台另计武器后台攻击加成。')


if __name__ == '__main__':
    main()

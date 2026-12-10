"""杜林示例：白化之是（白焰之龙）与黑度之否（黑蚀之龙）两套循环的按帧战斗演示。"""
from gi_simulator import (
    ActionCommand,
    BattleRequest,
    Rotation,
    Swap,
    Wait,
    build_artifacts,
    load_character,
    load_weapon,
    simulate_battle,
)


def main() -> None:
    durin = load_character('durin', level=90)
    sucrose = load_character('sucrose', level=90)
    xingqiu = load_character('xingqiu', level=90)
    bennett = load_character('bennett', level=90)

    request = BattleRequest(
        party=[
            {
                'character': durin,
                'constellation': 0,
                'weapon': load_weapon('absolution', level=90, refinement=1),
                'artifacts': build_artifacts({
                    'mode': 'manual',
                    'main_stats': {'sands': 'energy_recharge', 'goblet': 'pyro_damage_bonus', 'circlet': 'crit_rate'},
                    'substats': {'attack_percent': 25, 'crit_rate': 30, 'crit_damage': 60, 'energy_recharge': 195},
                    'sets': {'emblemofseveredfate': 4},
                }),
            },
            {
                'character': sucrose,
                'constellation': 6,
                'weapon': load_weapon('kagurasverity', level=90, refinement=1),
                'artifacts': build_artifacts({
                    'mode': 'manual',
                    'main_stats': {'sands': 'elemental_mastery', 'goblet': 'elemental_mastery', 'circlet': 'elemental_mastery'},
                    'substats': {'elemental_mastery': 100, 'energy_recharge': 40},
                    'sets': {'viridescentvenerer': 4},
                }),
            },
            {
                'character': xingqiu,
                'constellation': 6,
                'weapon': load_weapon('mistsplitterreforged', level=90, refinement=1),
                'artifacts': build_artifacts({
                    'mode': 'manual',
                    'main_stats': {'sands': 'attack_percent', 'goblet': 'hydro_damage_bonus', 'circlet': 'crit_rate'},
                    'substats': {'attack_percent': 20, 'crit_rate': 25, 'crit_damage': 50, 'energy_recharge': 60},
                    'sets': {'emblemofseveredfate': 4},
                }),
            },
            {
                'character': bennett,
                'constellation': 5,
                'weapon': load_weapon('skywardblade', level=90, refinement=1),
                'artifacts': build_artifacts({
                    'mode': 'manual',
                    'main_stats': {'sands': 'energy_recharge', 'goblet': 'hp_percent', 'circlet': 'healing_bonus'},
                    'substats': {'hp_percent': 30, 'energy_recharge': 170},
                    'sets': {'noblesseoblige': 4},
                }),
            },
        ],
        damage_mode='expected',
        log_mode='attacks',
        rotations=[
            Rotation(steps=[
                Swap(actor='bennett'),
                ActionCommand(action='skill'),
                ActionCommand(action='burst'),
                Swap(actor='durin'),
                ActionCommand(action='skill'),
                ActionCommand(action='skill'),
                ActionCommand(action='burst'),
                Swap(actor='sucrose'),
                ActionCommand(action='skill'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                Wait(frames=1320),
                Swap(actor='durin'),
                ActionCommand(action='skill'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                Swap(actor='bennett'),
                ActionCommand(action='skill'),
                ActionCommand(action='normal'),
                Swap(actor='xingqiu'),
                ActionCommand(action='skill'),
                ActionCommand(action='burst'),
                Swap(actor='durin'),
                ActionCommand(action='burst'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='charged_attack'),
                Wait(frames=1320),
            ]),
        ],
    )

    result = simulate_battle(request)
    assert result.completed, result.error
    print(result.format_panels())
    print(f'总伤害: {result.total_damage:,.0f}  DPS: {result.dps:,.0f}  帧数: {result.duration_frames}')
    for cid, dmg in result.damage_by_character.items():
        print(f'  {cid}: {dmg:,.0f}')


if __name__ == '__main__':
    main()

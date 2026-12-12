"""夏洛蒂示例：按帧战斗演示战技、爆发、重击灵息之刺与突破四加成。"""
from gi_simulator import ActionCommand, BattleRequest, Rotation, Wait, simulate_battle


def main() -> None:
    request = BattleRequest(
        party=[
            {'character': 'charlotte', 'constellation': 6, 'weapon': {'key': 'prototypeamber', 'refinement': 5}},
            {'character': 'furina', 'constellation': 0},
            {'character': 'kaedeharakazuha', 'constellation': 0},
            {'character': 'kamisatoayaka', 'constellation': 0},
        ],
        rotations=[
            Rotation(steps=[
                ActionCommand(action='skill[hold=1]'),
                ActionCommand(action='burst'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='charged_attack'),
                Wait(frames=360),
            ])
        ],
    )
    result = simulate_battle(request)
    print(f'completed={result.completed}, total_damage={result.total_damage:.1f}, dps={result.dps:.1f}')
    for skill_name, dmg in sorted(result.damage_by_skill.items()):
        print(f'  {skill_name}: {dmg:.1f}')


if __name__ == '__main__':
    main()

"""Run the configured battle and write JSON results and readable attack logs.

python -m examples.battle
Or run this file directly in your IDE. Edit constellations in battle.team.json.
"""
from pathlib import Path
from gi_simulator import run_battle_config


CONFIG_PATH = Path(__file__).with_name('battle.run.json')


def main():
    result = run_battle_config(CONFIG_PATH)
    return 0 if result.completed else 1


if __name__ == '__main__':
    raise SystemExit(main())

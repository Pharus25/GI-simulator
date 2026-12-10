"""Run the fixed battle configuration directly from an IDE or any working directory."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from gi_simulator import run_battle_config

CONFIG_PATH = ROOT / 'configs' / 'battle' / 'run.json'


def main():
    try:
        result = run_battle_config(CONFIG_PATH)
        return 0 if result.completed else 1
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(f'Configuration or file error: {error}')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

"""Time a configured battle per log mode and list profiler hot spots.

Usage: python scripts/benchmark_battle.py [--config configs/battle/run.json] [--runs 3] [--top 30]
"""
import argparse
import cProfile
import io
import pstats
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from gi_simulator import simulate_battle  # noqa: E402
from gi_simulator.battle.config import _compile, _read_run  # noqa: E402


def timed(callable_, runs):
    samples = []
    for _ in range(runs):
        start = time.perf_counter()
        result = callable_()
        samples.append(time.perf_counter() - start)
    return result, samples


def profile(callable_, top):
    profiler = cProfile.Profile()
    profiler.enable()
    callable_()
    profiler.disable()
    output = io.StringIO()
    stats = pstats.Stats(profiler, stream=output).strip_dirs()
    for key in ('tottime', 'cumulative'):
        output.write(f'\n---- sorted by {key} ----\n')
        stats.sort_stats(key).print_stats(top)
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default=str(ROOT / 'configs' / 'battle' / 'run.json'))
    parser.add_argument('--runs', type=int, default=3)
    parser.add_argument('--top', type=int, default=30)
    args = parser.parse_args()

    start = time.perf_counter()
    request = _compile(_read_run(args.config))
    print(f'compile: {time.perf_counter() - start:.3f}s (first call includes data loading)')

    for mode in ('none', 'attacks', 'full'):
        candidate = request.model_copy(update={'log_mode': mode})
        result, samples = timed(lambda: simulate_battle(candidate), args.runs)
        print(f'log_mode={mode:<8} runs={args.runs} best={min(samples):.3f}s mean={sum(samples) / len(samples):.3f}s '
              f'frames={result.duration_frames} damage={result.total_damage:.2f} logs={len(result.logs)}')

    quiet = request.model_copy(update={'log_mode': 'none'})
    print(profile(lambda: simulate_battle(quiet), args.top))


if __name__ == '__main__':
    main()

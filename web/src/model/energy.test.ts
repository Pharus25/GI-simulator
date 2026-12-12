import { describe, expect, it } from 'vitest';
import { summarizeBursts } from './energy';
import type { BurstEnergy } from './types';

const burst = (actor: number, frame: number, missing: number): BurstEnergy =>
  ({ actor, frame, action: 'burst', resource: '元素能量', required: 60, available: 60 - missing, missing });

describe('summarizeBursts', () => {
  it('groups by character and averages only the short bursts', () => {
    const [a, b] = summarizeBursts([burst(1, 0, 0), burst(2, 10, 0.01), burst(1, 900, 10), burst(1, 1800, 20)]);
    expect(a).toMatchObject({ id: 1, short: 2, average: 15, most: 20 });
    expect(a.bursts).toHaveLength(3);
    expect(b).toMatchObject({ id: 2, short: 0, average: 0, most: 0 });
    expect(summarizeBursts([])).toEqual([]);
  });
});

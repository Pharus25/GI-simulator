import { describe, expect, it } from 'vitest';
import { activeAt, dotRadius, elementOf, fitLabel, onFieldSpans } from './timeline';
import type { Timeline } from './types';

const timeline = (swaps: Timeline['swaps']): Timeline =>
  ({ party: [1, 2, 3], initial_active: 1, actions: [], swaps, waits: [] });

describe('onFieldSpans', () => {
  it('splits the battle at each swap', () => {
    const spans = onFieldSpans(timeline([{ frame: 100, from: 1, to: 2 }, { frame: 250, from: 2, to: 1 }]), 400);
    expect(spans).toEqual([{ actor: 1, start: 0, end: 100 }, { actor: 2, start: 100, end: 250 }, { actor: 1, start: 250, end: 400 }]);
    expect(activeAt(spans, 99)).toBe(1);
    expect(activeAt(spans, 100)).toBe(2);
    expect(activeAt(spans, 400)).toBe(1);
  });

  it('keeps the opening member on field without swaps and skips an empty span at frame 0', () => {
    expect(onFieldSpans(timeline([]), 60)).toEqual([{ actor: 1, start: 0, end: 60 }]);
    expect(onFieldSpans(timeline([{ frame: 0, from: 1, to: 3 }]), 60)).toEqual([{ actor: 3, start: 0, end: 60 }]);
  });
});

describe('elementOf / dotRadius', () => {
  it('maps Chinese element labels and treats physical as none', () => {
    expect(elementOf('水')).toBe('hydro');
    expect(elementOf('物理')).toBeNull();
    expect(elementOf(null)).toBeNull();
  });

  it('grows with the square root of the share of the biggest hit', () => {
    expect(dotRadius(100, 100)).toBe(8);
    expect(dotRadius(25, 100)).toBeCloseTo(5.25);
    expect(dotRadius(10, 0)).toBe(2.5);
  });
});

describe('fitLabel', () => {
  it('falls back to the part after · and then to the hit number', () => {
    expect(fitLabel('战技 E', 200)).toBe('战技 E');
    expect(fitLabel('七相一闪·普攻第 1 段', 80)).toBe('普攻第 1 段');
    expect(fitLabel('七相一闪·普攻第 1 段', 20)).toBe('1');
    expect(fitLabel('爆发 Q', 6)).toBeNull();
  });
});

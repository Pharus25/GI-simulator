import { describe, expect, it } from 'vitest';
import {
  ascensionsFor, CHARACTER_MAX_LEVEL, defaultAscension, lockedPassives, validAscension, WEAPON_MAX_LEVEL,
} from './progression';

describe('progression', () => {
  it('lists both ascensions at boundary levels', () => {
    expect(ascensionsFor(20, CHARACTER_MAX_LEVEL)).toEqual([0, 1]);
    expect(ascensionsFor(80, CHARACTER_MAX_LEVEL)).toEqual([5, 6]);
    expect(ascensionsFor(1, CHARACTER_MAX_LEVEL)).toEqual([0]);
    expect(ascensionsFor(55, CHARACTER_MAX_LEVEL)).toEqual([3]);
    expect(ascensionsFor(95, CHARACTER_MAX_LEVEL)).toEqual([6]);
  });

  it('respects the level cap', () => {
    expect(ascensionsFor(100, CHARACTER_MAX_LEVEL)).toEqual([6]);
    expect(ascensionsFor(95, WEAPON_MAX_LEVEL)).toEqual([]);
  });

  it('defaults to the ascended stage and repairs mismatched configs', () => {
    expect(defaultAscension(80, CHARACTER_MAX_LEVEL)).toBe(6);
    expect(defaultAscension(79, CHARACTER_MAX_LEVEL)).toBe(5);
    expect(validAscension(80, 5, CHARACTER_MAX_LEVEL)).toBe(5);
    expect(validAscension(90, 5, CHARACTER_MAX_LEVEL)).toBe(6);
    expect(validAscension(30, undefined, CHARACTER_MAX_LEVEL)).toBe(1);
  });

  it('reports locked passives', () => {
    expect(lockedPassives(0)).toContain('两个');
    expect(lockedPassives(3)).toContain('第二个');
    expect(lockedPassives(4)).toBeNull();
  });
});

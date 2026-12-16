import { describe, expect, it } from 'vitest';
import {
  ascensionsFor, CHARACTER_MAX_LEVEL, defaultAscension, lockedPassives, validAscension, WEAPON_MAX_LEVEL,
  weaponMaxLevel, weaponMaxRefinement,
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

  it('caps one- and two-star weapons at level 70 / ascension 4', () => {
    expect(weaponMaxLevel(2)).toBe(70);
    expect(weaponMaxLevel(3)).toBe(WEAPON_MAX_LEVEL);
    expect(weaponMaxLevel(undefined)).toBe(WEAPON_MAX_LEVEL);
    expect(weaponMaxRefinement(1)).toBe(1);
    expect(weaponMaxRefinement(4)).toBe(5);
    expect(ascensionsFor(70, 70)).toEqual([4]);
    expect(ascensionsFor(60, 70)).toEqual([3, 4]);
    expect(ascensionsFor(75, 70)).toEqual([]);
    expect(defaultAscension(70, 70)).toBe(4);
    expect(validAscension(70, 6, 70)).toBe(4);
    expect(ascensionsFor(90, WEAPON_MAX_LEVEL)).toEqual([6]);
  });

  it('reports locked passives', () => {
    expect(lockedPassives(0)).toContain('两个');
    expect(lockedPassives(3)).toContain('第二个');
    expect(lockedPassives(4)).toBeNull();
  });
});

import { describe, expect, it } from 'vitest';
import { compareRequest, defaultRefinement, estimateWeaponMs, hasRepeatedRotation, rankRows, sequenceActionCount, requestKey, weaponCandidates, withWeapon, type BriefResult, type CompareRow } from './compare';
import type { Catalog, Team } from './types';

const team: Team = {
  party: [
    { character: { id: 'furina' }, weapon: { key: 'favoniussword', level: 80, ascension: 5, refinement: 5 } },
    { character: { id: 'escoffier' } },
  ],
};

const catalog = {
  characters: [{ key: 'furina', id: 10000089, name: '芙宁娜', element: 'hydro', weapon: 'sword', actions: [] }],
  weapons: [
    { key: 'favoniussword', name: '西风剑', rarity: 4, weapon: 'sword', main_stat: 'er' },
    { key: 'splendoroftranquilwaters', name: '静水流涌之辉', rarity: 5, weapon: 'sword', main_stat: 'cd' },
    { key: 'dullblade', name: '无锋剑', rarity: 1, weapon: 'sword', main_stat: '' },
    { key: 'deathmatch', name: '决斗之枪', rarity: 4, weapon: 'polearm', main_stat: 'cr' },
  ],
  artifact_sets: [],
  stats: { substats: [], totals: [], substat_averages: {}, main: { sands: [], goblet: [], circlet: [] } },
} as Catalog;

const brief = (total: number, self: number, completed = true): BriefResult => ({
  completed, error: completed ? null : 'stalled', duration_frames: 600, total_damage: total, dps: total / 10,
  characters: { '10000089': self },
});

describe('weapon candidates', () => {
  it('lists same-type weapons by rarity', () => {
    expect(weaponCandidates(catalog, 'furina').map((w) => w.key)).toEqual(['splendoroftranquilwaters', 'favoniussword', 'dullblade']);
  });

  it('defaults refinement by rarity', () => {
    expect([5, 4, 3].map(defaultRefinement)).toEqual([1, 5, 5]);
  });
});

describe('compare requests', () => {
  it('swaps one weapon and keeps its level', () => {
    const swapped = withWeapon(team, 0, { key: 'splendoroftranquilwaters', refinement: 1 });
    expect(swapped.party[0].weapon).toEqual({ key: 'splendoroftranquilwaters', level: 80, ascension: 5, refinement: 1 });
    expect(swapped.party[1]).toBe(team.party[1]);
    expect(withWeapon(team, 1, { key: 'x', refinement: 2 }).party[1].weapon).toEqual({ key: 'x', level: 90, ascension: 6, refinement: 2 });
    expect(withWeapon(team, 0, { key: 'sacrificialsword', refinement: 5, always_proc: true }).party[0].weapon?.always_proc).toBe(true);
  });

  it('forces expected damage and keeps the key stable for the current weapon', () => {
    const base = { team, sequence: { rotations: [] }, options: { seed: 3, damage_mode: 'expected' as const } };
    expect(requestKey(compareRequest(base, 0, null))).toBe(requestKey(base));
    const sampled = compareRequest({ ...base, options: { seed: 3, damage_mode: 'sampled' } }, 0, null);
    expect(sampled.options.damage_mode).toBe('expected');
  });

  it('runs each rotation once in quick mode and keeps inner repeats', () => {
    const sequence = { rotations: [
      { name: '开场', steps: [{ actor: 'furina', actions: ['skill'] }] },
      { name: '循环', repeat: 3, steps: [{ repeat: 2, steps: [{ actor: 'furina', actions: ['normal'] }] }] },
    ] };
    const base = { team, sequence, options: { seed: 3, damage_mode: 'expected' as const } };
    expect(hasRepeatedRotation(sequence)).toBe(true);
    const quick = compareRequest(base, 0, null, true);
    expect(quick.sequence.rotations.map((r) => r.repeat)).toEqual([1, 1]);
    expect(quick.sequence.rotations[1].steps).toEqual(sequence.rotations[1].steps);
    expect(hasRepeatedRotation(quick.sequence)).toBe(false);
    expect(requestKey(quick)).not.toBe(requestKey(compareRequest(base, 0, null)));
    expect(sequence.rotations[1].repeat).toBe(3);
  });

  it('estimates time per weapon from the main run', () => {
    const sequence = { rotations: [
      { name: '开场', steps: [{ actor: 'furina', actions: ['skill', 'burst'] }, { wait_seconds: 1 }] },
      { name: '循环', repeat: 3, steps: [{ repeat: 2, steps: [{ actor: 'furina', actions: ['normal'] }] }] },
    ] };
    expect(sequenceActionCount(sequence)).toBe(8);
    expect(estimateWeaponMs(800, sequence, false)).toBe(800);
    expect(estimateWeaponMs(800, sequence, true)).toBe(400);
    expect(estimateWeaponMs(null, sequence, false)).toBe(3000);
    expect(estimateWeaponMs(800, { rotations: [{ repeat: 2, steps: [{ wait_seconds: 1 }] }] }, true)).toBe(800);
  });
});

describe('rankRows', () => {
  const rows: CompareRow[] = [
    { key: 'favoniussword', refinement: 5, current: true, result: brief(1000, 200) },
    { key: 'a', refinement: 1, current: false, result: brief(1100, 180) },
    { key: 'b', refinement: 1, current: false, result: brief(1200, 300, false) },
    { key: 'c', refinement: 1, current: false },
    { key: 'd', refinement: 1, current: false, result: brief(900, 260) },
  ];

  it('sorts finished rows by the chosen measure, then stopped, then pending', () => {
    expect(rankRows(rows, 10000089, 'team').map((r) => r.key)).toEqual(['a', 'favoniussword', 'd', 'b', 'c']);
    expect(rankRows(rows, 10000089, 'self').map((r) => r.key)).toEqual(['d', 'favoniussword', 'a', 'b', 'c']);
  });

  it('computes deltas against the current weapon only for finished runs', () => {
    const byKey = Object.fromEntries(rankRows(rows, 10000089, 'team').map((r) => [r.key, r]));
    expect(byKey.a.teamDelta).toBeCloseTo(0.1);
    expect(byKey.a.selfDelta).toBeCloseTo(-0.1);
    expect(byKey.favoniussword.teamDelta).toBe(0);
    expect(byKey.b.teamDelta).toBeNull();
    expect(byKey.c.self).toBeNull();
  });
});

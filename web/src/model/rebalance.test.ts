import { describe, expect, it } from 'vitest';
import { canRebalance, rebalance, type LockSettings } from './rebalance';
import type { StatMap, Team } from './types';

const averages: StatMap = { crit_rate: 3.305, crit_damage: 6.605, energy_recharge: 5.505, hp_percent: 4.955, attack_percent: 4.955 };

/** 副词条用条数写，方便核对。 */
const build = (rolls: StatMap): Team => ({
  party: [{
    character: { id: 'furina' },
    artifacts: {
      mode: 'manual', main_stats: { sands: 'energy_recharge', goblet: 'hp_percent', circlet: 'crit_rate' },
      substats: Object.fromEntries(Object.entries(rolls).map(([k, v]) => [k, v * averages[k]])), sets: {},
    },
  }, { character: { id: 'escoffier' } }],
});
const rollsOf = (team: Team) => {
  const artifacts = team.party[0].artifacts!;
  if (artifacts.mode !== 'manual') throw new Error('mode');
  return Object.fromEntries(Object.entries(artifacts.substats).map(([k, v]) => [k, v / averages[k]]));
};
const total = (rolls: StatMap) => Object.values(rolls).reduce((a, b) => a + b, 0);
/** 面板差 n 条：before 固定，after 按条数偏移。 */
const panels = (offsets: StatMap): [StatMap, StatMap] => {
  const before = { crit_rate: 0.8, energy_recharge: 2 };
  return [before, Object.fromEntries(Object.entries(before).map(([k, v]) => [k, v + ((offsets[k] ?? 0) * averages[k]) / 100]))];
};
const run = (rolls: StatMap, offsets: StatMap, stats: LockSettings['stats'], priority = ['crit_damage']) => {
  const team = build(rolls);
  const result = rebalance(team, 0, ...panels(offsets), averages, { stats, priority });
  return { ...result, before: team, rolls: rollsOf(result.team) };
};

const FURINA = { hp_percent: 6, crit_rate: 8, crit_damage: 8, energy_recharge: 13 };

describe('rebalance', () => {
  it('takes missing crit rate from crit damage', () => {
    const { rolls, adjustment } = run(FURINA, { crit_rate: -5 }, ['crit_rate']);
    expect(rolls.crit_rate).toBeCloseTo(13, 3);
    expect(rolls.crit_damage).toBeCloseTo(3, 3);
    expect(total(rolls)).toBeCloseTo(35, 3);
    expect(adjustment.gaps).toEqual({});
  });

  it('gives surplus rolls back to the priority stat, even one not rolled yet', () => {
    expect(run(FURINA, { crit_rate: 5 }, ['crit_rate']).rolls.crit_damage).toBeCloseTo(13, 3);
    expect(run(FURINA, { crit_rate: 5 }, ['crit_rate'], ['attack_percent']).rolls.attack_percent).toBeCloseTo(5, 3);
  });

  it('settles both locks together before touching other stats', () => {
    const { rolls } = run(FURINA, { crit_rate: 6, energy_recharge: -10 }, ['crit_rate', 'energy_recharge']);
    expect(rolls).toHaveProperty('hp_percent', 6);
    expect(rolls.crit_rate).toBeCloseTo(2, 3);
    expect(rolls.energy_recharge).toBeCloseTo(23, 3);
    expect(rolls.crit_damage).toBeCloseTo(4, 3);
  });

  it('falls back to the other stats in proportion and leaves locked ones alone', () => {
    const { rolls } = run({ crit_damage: 4, hp_percent: 6, attack_percent: 3, crit_rate: 5 }, { energy_recharge: -7 }, ['crit_rate', 'energy_recharge']);
    expect(rolls.crit_damage).toBeCloseTo(0, 3);
    expect(rolls.hp_percent).toBeCloseTo(4, 3);
    expect(rolls.attack_percent).toBeCloseTo(2, 3);
    expect(rolls.crit_rate).toBeCloseTo(5, 3);
  });

  it('splits between several priority stats by the rolls they hold', () => {
    const start = { crit_damage: 8, attack_percent: 4, hp_percent: 6, crit_rate: 5 };
    const both = ['crit_damage', 'attack_percent'];
    const short = run(start, { crit_rate: -3 }, ['crit_rate'], both).rolls;
    expect(short.crit_damage).toBeCloseTo(6, 3);
    expect(short.attack_percent).toBeCloseTo(3, 3);
    expect(short.hp_percent).toBeCloseTo(6, 3);
    const surplus = run(start, { crit_rate: 3 }, ['crit_rate'], both).rolls;
    expect(surplus.crit_damage).toBeCloseTo(10, 3);
    expect(surplus.attack_percent).toBeCloseTo(5, 3);
    const drained = run(start, { crit_rate: -15 }, ['crit_rate'], both).rolls;
    expect(drained.crit_damage).toBeCloseTo(0, 3);
    expect(drained.attack_percent).toBeCloseTo(0, 3);
    expect(drained.hp_percent).toBeCloseTo(3, 3);
    expect(total(drained)).toBeCloseTo(23, 3);
  });

  it('splits a surplus evenly when none of the priority stats has rolls', () => {
    const { rolls } = run({ crit_rate: 5 }, { crit_rate: 3 }, ['crit_rate'], ['crit_damage', 'attack_percent']);
    expect(rolls.crit_damage).toBeCloseTo(1.5, 3);
    expect(rolls.attack_percent).toBeCloseTo(1.5, 3);
  });

  it('reports what could not be matched', () => {
    const short = run({ crit_damage: 2 }, { energy_recharge: -5 }, ['energy_recharge']);
    expect(short.rolls.energy_recharge).toBeCloseTo(2, 3);
    expect(short.adjustment.gaps.energy_recharge).toBeCloseTo(-3 * 5.505, 3);
    const high = run({ crit_rate: 2 }, { crit_rate: 5 }, ['crit_rate']);
    expect(high.rolls.crit_rate).toBeCloseTo(0, 3);
    expect(high.rolls.crit_damage).toBeCloseTo(2, 3);
    expect(high.adjustment.gaps.crit_rate).toBeCloseTo(3 * 3.305, 3);
  });

  it('flags totals five pieces cannot roll, counting the main stat piece out', () => {
    expect(run({ crit_damage: 20, energy_recharge: 13 }, { energy_recharge: -12 }, ['energy_recharge']).adjustment.overflow.energy_recharge.limit).toBe(24);
    expect(run({ crit_damage: 20, energy_recharge: 13 }, { energy_recharge: -10 }, ['energy_recharge']).adjustment.overflow).toEqual({});
  });

  it('returns the same team when nothing has to move', () => {
    const same = run(FURINA, { crit_rate: 0, energy_recharge: 4 }, ['crit_rate']);
    expect(same.team).toBe(same.before);
    expect(same.adjustment.moves).toEqual({});
  });

  it('only supports separately entered substats', () => {
    const team = build(FURINA);
    expect(canRebalance(team, 0)).toBe(true);
    expect(canRebalance(team, 1)).toBe(false);
    expect(canRebalance({ party: [{ character: { id: 'x' }, artifacts: { mode: 'totals', total_stats: {}, sets: {} } }] }, 0)).toBe(false);
  });
});

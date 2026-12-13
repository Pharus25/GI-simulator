/**
 * 换武器对比的「保持面板」：换武器后挪动副词条，让暴击率 / 充能的开场面板和换之前一样。
 * 副词条总条数不变（按五星平均档折算），所以不会凭空多出或少掉属性。
 */
import type { StatMap, Team } from './types';

export type LockStat = 'crit_rate' | 'energy_recharge';

export interface LockSettings {
  stats: LockStat[];
  /** 词条先从这几种里扣、多出的词条也还到这里，按现有条数的比例分；扣光了再按比例扣其余没锁定的副词条。 */
  priority: string[];
}

/** 可以选作「优先调整」的副词条。 */
export const PRIORITY_STATS = ['crit_damage', 'attack_percent', 'hp_percent', 'defense_percent', 'elemental_mastery'];

export interface Adjustment {
  /** 每种副词条变了多少条（正数是加）。 */
  moves: StatMap;
  /** 没能补平的锁定属性：新面板比原来高（正）或低（负）多少个百分点。 */
  gaps: StatMap;
  /** 加完以后超过五件圣遗物上限的副词条：现在一共多少条、上限多少条。 */
  overflow: Record<string, { rolls: number; limit: number }>;
}

const EPSILON = 1e-6;
/** 单件圣遗物上同一种副词条最多 6 条（初始 1 条 + 5 次强化）。 */
const ROLLS_PER_PIECE = 6;

/** 只有分开填主词条和副词条的圣遗物才能挪；总属性填法分不清哪些来自主词条。 */
export function canRebalance(team: Team, index: number): boolean {
  return team.party[index]?.artifacts?.mode === 'manual';
}

/**
 * before / after 是换武器前后的开场面板（引擎口径，百分比为小数）；team 是已经换好武器的队伍。
 * 不需要挪动时原样返回 team。
 */
export function rebalance(team: Team, index: number, before: StatMap, after: StatMap, averages: StatMap, lock: LockSettings): { team: Team; adjustment: Adjustment } {
  const adjustment: Adjustment = { moves: {}, gaps: {}, overflow: {} };
  const artifacts = team.party[index].artifacts;
  if (artifacts?.mode !== 'manual') return { team, adjustment };

  const have = (stat: string) => (artifacts.substats[stat] ?? 0) / averages[stat];
  const moves: StatMap = {};
  const wanted: StatMap = {};
  for (const stat of lock.stats) {
    const rolls = (((before[stat] ?? 0) - (after[stat] ?? 0)) * 100) / averages[stat];
    if (Math.abs(rolls) < EPSILON) continue;
    wanted[stat] = rolls;
    // 面板高了就减词条，最多减到 0。
    if (rolls < 0) moves[stat] = -Math.min(-rolls, have(stat));
  }

  const sum = (values: number[]) => values.reduce((a, b) => a + b, 0);
  const freed = -sum(Object.values(moves));
  const needed = sum(Object.values(wanted).filter((rolls) => rolls > 0));
  const others = Object.keys(artifacts.substats).filter((s) => !lock.priority.includes(s) && !lock.stats.includes(s as LockStat) && averages[s] > 0);
  const pool = (stats: string[]) => sum(stats.map(have));
  const spare = pool(lock.priority) + pool(others);
  // 词条不够时，各个要补的属性按同样的比例少补。
  const supplied = Math.min(needed, freed + spare);
  for (const [stat, rolls] of Object.entries(wanted)) if (rolls > 0) moves[stat] = rolls * (supplied / needed);

  // 按现有条数的比例分；这几种都是 0 条时没有比例可言，平均分。
  const spread = (stats: string[], rolls: number) => {
    const held = pool(stats);
    for (const stat of stats) moves[stat] = rolls * (held > 0 ? have(stat) / held : 1 / stats.length);
  };
  if (freed >= supplied) {
    spread(lock.priority, freed - supplied);
  } else {
    const fromPriority = Math.min(supplied - freed, pool(lock.priority));
    spread(lock.priority, -fromPriority);
    const rest = supplied - freed - fromPriority;
    if (rest > EPSILON) spread(others, -rest);
  }

  const substats = { ...artifacts.substats };
  for (const [stat, rolls] of Object.entries(moves)) {
    if (Math.abs(rolls) < EPSILON) continue;
    adjustment.moves[stat] = rolls;
    substats[stat] = Math.max(0, Math.round((have(stat) + rolls) * averages[stat] * 1e4) / 1e4);
    const limit = ROLLS_PER_PIECE * (5 - Object.values(artifacts.main_stats).filter((main) => main === stat).length);
    if (rolls > 0 && have(stat) + rolls > limit + 0.05) adjustment.overflow[stat] = { rolls: have(stat) + rolls, limit };
  }
  for (const [stat, rolls] of Object.entries(wanted)) {
    const gap = ((moves[stat] ?? 0) - rolls) * averages[stat];
    if (Math.abs(gap) >= 0.05) adjustment.gaps[stat] = gap;
  }
  if (!Object.keys(adjustment.moves).length) return { team, adjustment };
  return {
    team: { ...team, party: team.party.map((m, i) => (i === index ? { ...m, artifacts: { ...artifacts, substats } } : m)) },
    adjustment,
  };
}

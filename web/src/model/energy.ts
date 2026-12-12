/** 「爆发无视能量」打开时，把每次爆发差多少能量按角色汇总。 */
import type { BurstEnergy } from './types';

export interface BurstShortage {
  id: number;
  /** 元素能量，或代替能量的特殊资源（蛇之狡谋、战意）。 */
  resource: string;
  bursts: BurstEnergy[];
  /** 能量不够的次数。 */
  short: number;
  /** 不够的那几次平均、最多差多少；都够时为 0。 */
  average: number;
  most: number;
}

/** 能量按浮点累加，差 0.05 点以内显示出来就是 0.0，当作够了。 */
const EPSILON = 0.05;

export const isShort = (burst: BurstEnergy) => burst.missing >= EPSILON;

export function summarizeBursts(bursts: BurstEnergy[]): BurstShortage[] {
  const groups = new Map<number, BurstEnergy[]>();
  for (const burst of bursts) groups.set(burst.actor, [...(groups.get(burst.actor) ?? []), burst]);
  return [...groups].map(([id, list]) => {
    const missing = list.filter(isShort).map((b) => b.missing);
    return {
      id, resource: list[0].resource, bursts: list, short: missing.length,
      average: missing.length ? missing.reduce((a, b) => a + b, 0) / missing.length : 0,
      most: Math.max(0, ...missing),
    };
  });
}

/**
 * 等级与突破阶段。与后端校验一致（data/upstream.py 的 character_properties、data/weapons.py 的 validate_progression）：
 * 突破 n 阶的等级范围是 MIN_LEVEL[n]..maxLevel[n]；20/40/50/60/70/80 级正好卡在两阶之间，突破前后都合法。
 * 一、二星武器只到 70 级（突破 4 阶）。
 */
const MIN_LEVEL = [1, 20, 40, 50, 60, 70, 80];

export const CHARACTER_MAX_LEVEL = 100;
export const WEAPON_MAX_LEVEL = 90;

/** 武器的等级上限：一、二星 70 级，其余 90 级。 */
export function weaponMaxLevel(rarity: number | undefined): number {
  return rarity !== undefined && rarity <= 2 ? 70 : WEAPON_MAX_LEVEL;
}

/** 一、二星武器不能精炼。 */
export function weaponMaxRefinement(rarity: number | undefined): number {
  return rarity !== undefined && rarity <= 2 ? 1 : 5;
}

/** 等级上限对应的最高突破阶段：70 级是 4 阶，80 级以上是 6 阶。 */
function topAscension(cap: number) {
  return cap >= 90 ? 6 : MIN_LEVEL.indexOf(cap) - 1;
}

function maxLevel(ascension: number, cap: number) {
  return ascension === topAscension(cap) ? cap : MIN_LEVEL[ascension + 1];
}

/** 这个等级能取的突破阶段，从低到高；节点等级有两个，其余只有一个。 */
export function ascensionsFor(level: number, cap: number): number[] {
  const result: number[] = [];
  for (let ascension = 0; ascension <= topAscension(cap); ascension++) {
    if (MIN_LEVEL[ascension] <= level && level <= maxLevel(ascension, cap)) result.push(ascension);
  }
  return result;
}

/** 等级改动后的默认突破：取能到的最高阶（节点等级按「已突破」算）。 */
export function defaultAscension(level: number, cap: number): number {
  const options = ascensionsFor(level, cap);
  return options[options.length - 1] ?? topAscension(cap);
}

/** 配置里的突破阶段和等级不匹配时（旧数据或手写 JSON），改用默认值。 */
export function validAscension(level: number, ascension: number | undefined, cap: number): number {
  return ascension !== undefined && ascensionsFor(level, cap).includes(ascension) ? ascension : defaultAscension(level, cap);
}

/** 突破 1 阶、4 阶分别解锁第一、第二个固有天赋。 */
export function lockedPassives(ascension: number): string | null {
  if (ascension < 1) return '突破 1 阶前，两个固有天赋都不生效。';
  if (ascension < 4) return '突破 4 阶前，第二个固有天赋不生效。';
  return null;
}

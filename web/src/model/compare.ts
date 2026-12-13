/**
 * 换武器对比：同一套队伍和手法，只换一名角色的武器，各跑一次模拟，比较自身伤害和队伍总伤。
 * 统一用期望伤害（结果确定，每把只跑一次即可）。可选「只跑一轮」加快速度。
 */
import type { EngineSequence, EngineStep } from './rotation';
import type { Adjustment } from './rebalance';
import type { BattleSummary, Catalog, CatalogWeapon, RunOptions, Team } from './types';

/** gi_simulator.web.brief 的返回值：只有汇总数字。characters 按角色 id（字符串）记伤害。 */
export interface BriefResult {
  completed: boolean;
  error: string | null;
  duration_frames: number;
  total_damage: number;
  dps: number;
  characters: Record<string, number>;
}

/** 一次模拟的输入：队伍已经过 runTeam 处理，可以直接发给引擎。 */
export interface RunRequest {
  team: Team;
  sequence: EngineSequence;
  options: RunOptions;
}

export interface WeaponChoice {
  key: string;
  refinement: number;
  /** 概率被动必定触发，只能给支持的武器（CatalogWeapon.always_proc）。 */
  always_proc?: boolean;
}

/** 5 星默认精炼 1，4 星及以下默认精炼 5（常见的抽卡与锻造情况）。 */
export function defaultRefinement(rarity: number): number {
  return rarity >= 5 ? 1 : 5;
}

/** 这名角色能拿的武器（同武器类型），按星级从高到低、再按名字排。 */
export function weaponCandidates(catalog: Catalog, characterKey: string): CatalogWeapon[] {
  const type = catalog.characters.find((c) => c.key === characterKey)?.weapon;
  return catalog.weapons
    .filter((w) => w.weapon === type)
    .sort((a, b) => b.rarity - a.rarity || a.name.localeCompare(b.name, 'zh-Hans-CN'));
}

/** 把第 index 名角色的武器换掉，等级和突破沿用原武器（没有就是 90 级满突破）。 */
export function withWeapon(team: Team, index: number, choice: WeaponChoice): Team {
  return {
    ...team,
    party: team.party.map((member, i) => {
      if (i !== index) return member;
      const level = member.weapon?.level ?? 90;
      const ascension = member.weapon?.ascension ?? 6;
      return { ...member, weapon: { key: choice.key, level, ascension, refinement: choice.refinement, ...(choice.always_proc ? { always_proc: true } : {}) } };
    }),
  };
}

/** 手法里有没有整套重复多次的循环；只有这时「只跑一轮」才有区别。 */
export function hasRepeatedRotation(sequence: EngineSequence): boolean {
  return sequence.rotations.some((r) => (r.repeat ?? 1) > 1);
}

/** 每个循环的整套重复次数改成 1；循环内部的重复段是手法本身的一部分，不动。 */
export function singlePass(sequence: EngineSequence): EngineSequence {
  return { ...sequence, rotations: sequence.rotations.map((r) => ({ ...r, repeat: 1 })) };
}

/** 展开所有重复后一共多少个动作；模拟耗时大致与它成正比。 */
export function sequenceActionCount(sequence: EngineSequence): number {
  const count = (steps: EngineStep[]): number =>
    steps.reduce((sum, step) => sum + ('actions' in step ? step.actions.length : 'steps' in step ? count(step.steps) * step.repeat : 0), 0);
  return sequence.rotations.reduce((sum, r) => sum + count(r.steps) * (r.repeat ?? 1), 0);
}

/** 不知道主模拟耗时（例如结果不是这次打开页面后跑的）时，每把武器按这个经验值估。 */
const FALLBACK_MS = 3000;

/**
 * 每把武器大约要几毫秒。以主模拟的耗时为准：对比不记逐段日志，实际会快一些，宁可估长；
 * 只跑一轮时按展开后的动作数折算。
 */
export function estimateWeaponMs(mainMs: number | null, sequence: EngineSequence, quick: boolean): number {
  const full = mainMs ?? FALLBACK_MS;
  if (!quick) return full;
  const total = sequenceActionCount(sequence);
  return total > 0 ? (full * sequenceActionCount(singlePass(sequence))) / total : full;
}

/**
 * 对比用的请求：换武器，并固定为期望伤害。quick 时每个循环只跑一次，速度快，
 * 但开场满能量、叠层从零开始，体现不出充能和叠层类武器的差距。
 */
export function compareRequest(base: RunRequest, index: number, choice: WeaponChoice | null, quick = false): RunRequest {
  return {
    team: choice ? withWeapon(base.team, index, choice) : base.team,
    sequence: quick ? singlePass(base.sequence) : base.sequence,
    options: { ...base.options, damage_mode: 'expected' },
  };
}

export const requestKey = (request: RunRequest) => JSON.stringify([request.team, request.sequence, request.options]);

/** 主模拟的完整结果折成 BriefResult，当作当前武器的对比结果，省掉一次重跑。 */
export function briefFromSummary(summary: BattleSummary): BriefResult {
  return {
    completed: summary.completed,
    error: summary.error,
    duration_frames: summary.duration_frames,
    total_damage: summary.total_damage,
    dps: summary.dps,
    characters: Object.fromEntries(summary.characters.map((c) => [String(c.id), c.damage])),
  };
}

export interface CompareRow {
  key: string;
  refinement: number;
  alwaysProc?: boolean;
  current: boolean;
  /** 还没跑完时为空。 */
  result?: BriefResult;
  /** 引擎拒绝了这套配置（极少见，例如武器数据缺失）。 */
  failure?: string;
  /** 开了「保持面板」时，这把武器挪了哪些副词条。 */
  adjustment?: Adjustment;
}

export interface RankedRow extends CompareRow {
  self: number | null;
  team: number | null;
  /** 相对当前武器的变化比例（0.05 即 +5%）；当前武器没结果或这一行没跑完时为空。 */
  selfDelta: number | null;
  teamDelta: number | null;
}

/**
 * 排序：完整跑完的按所选口径从高到低；中途停下的、出错的放在后面，还没跑的放最后。
 * 中途停下的伤害只统计到停下为止，不和别的比，不给变化比例。
 */
export function rankRows(rows: CompareRow[], characterId: number, by: 'self' | 'team'): RankedRow[] {
  const baseline = rows.find((r) => r.current)?.result;
  const usable = (result?: BriefResult) => !!result && result.completed;
  const selfOf = (result: BriefResult) => result.characters[String(characterId)] ?? 0;
  const delta = (value: number, base: number) => (base > 0 ? value / base - 1 : null);
  const ranked = rows.map((row): RankedRow => {
    const result = row.result;
    if (!result) return { ...row, self: null, team: null, selfDelta: null, teamDelta: null };
    const self = selfOf(result);
    const team = result.total_damage;
    const comparable = usable(result) && usable(baseline);
    return {
      ...row, self, team,
      selfDelta: comparable ? delta(self, selfOf(baseline!)) : null,
      teamDelta: comparable ? delta(team, baseline!.total_damage) : null,
    };
  });
  const tier = (row: RankedRow) => (usable(row.result) ? 0 : row.result || row.failure ? 1 : 2);
  return ranked.sort((a, b) => tier(a) - tier(b) || ((by === 'self' ? b.self : b.team) ?? 0) - ((by === 'self' ? a.self : a.team) ?? 0));
}

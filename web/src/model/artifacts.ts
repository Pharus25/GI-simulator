import type { Artifacts, ArtifactDrafts } from './types';

type Mode = Artifacts['mode'];

/** 副词条条数换算成数值（条数 × 五星平均档），保留 4 位小数，免得浮点误差带出一长串。 */
export function rollsToValue(rolls: number, average: number): number {
  return Math.round(rolls * average * 1e4) / 1e4;
}

/** 副词条数值折合成条数，保留 2 位小数。 */
export function valueToRolls(value: number, average: number): number {
  return Math.round((value / average) * 100) / 100;
}

/**
 * 切换圣遗物填法：当前填法的内容存进草稿，目标填法有草稿就取回，没有就用默认值。
 * 套装总是沿用当前的；主词条在「副词条合计」和「按词条数分配」之间互相沿用。
 */
export function switchArtifactMode(current: Artifacts, drafts: ArtifactDrafts | undefined, mode: Mode): {
  artifacts: Artifacts;
  drafts: ArtifactDrafts;
} {
  const saved: ArtifactDrafts = { ...drafts, [current.mode]: current };
  if (mode === current.mode) return { artifacts: current, drafts: saved };
  const sets = current.sets;
  const draft = saved[mode];
  const mains = 'main_stats' in current ? current.main_stats
    : draft && 'main_stats' in draft ? draft.main_stats
    : { sands: 'attack_percent', goblet: 'attack_percent', circlet: 'crit_rate' };
  let artifacts: Artifacts;
  if (mode === 'manual') {
    artifacts = { mode, main_stats: mains, substats: draft?.mode === 'manual' ? draft.substats : {}, sets };
  } else if (mode === 'rolls') {
    artifacts = draft?.mode === 'rolls'
      ? { ...draft, main_stats: mains, sets }
      : { mode, main_stats: mains, effective_stats: ['crit_rate', 'crit_damage'], total_rolls: 30, sets };
  } else {
    artifacts = { mode, total_stats: draft?.mode === 'totals' ? draft.total_stats : { flat_hp: 4780, flat_attack: 311 }, sets };
  }
  return { artifacts, drafts: saved };
}

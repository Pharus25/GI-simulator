/** 与引擎 JSON 对应的类型（configs/battle/team.json 与 gi_simulator.web 的返回值）。 */

export type Element = 'pyro' | 'hydro' | 'anemo' | 'electro' | 'dendro' | 'cryo' | 'geo';

export interface CatalogCharacter {
  key: string;
  id: number;
  name: string;
  element: Element;
  weapon: string;
  actions: string[];
}

export interface CatalogWeapon {
  key: string;
  name: string;
  rarity: number;
  weapon: string;
  main_stat: string;
}

export interface CatalogSet {
  key: string;
  name: string;
  pieces: number[];
}

export interface Catalog {
  characters: CatalogCharacter[];
  weapons: CatalogWeapon[];
  artifact_sets: CatalogSet[];
  stats: { substats: string[]; totals: string[]; main: Record<'sands' | 'goblet' | 'circlet', string[]> };
}

export type StatMap = Record<string, number>;

export type Artifacts =
  | { mode: 'manual'; main_stats: Record<string, string>; substats: StatMap; sets: Record<string, number> }
  | {
      mode: 'rolls';
      main_stats: Record<string, string>;
      effective_stats: string[];
      total_rolls: number;
      weights?: StatMap;
      sets: Record<string, number>;
    }
  | { mode: 'totals'; total_stats: StatMap; sets: Record<string, number> };

export interface TeamMember {
  character: { id: string; level?: number; ascension?: number };
  constellation?: number;
  weapon?: { key: string; level?: number; ascension?: number; refinement?: number };
  artifacts?: Artifacts;
  talents?: { normal: number; skill: number; burst: number };
  buffs?: unknown[];
  [extra: string]: unknown;
}

export interface Team {
  party: TeamMember[];
  active_index?: number;
  enemy?: { level?: number; resistance?: number | Record<string, number> };
  [extra: string]: unknown;
}

export interface RunOptions {
  seed: number;
  damage_mode: 'expected' | 'sampled';
}

export interface LogEntry {
  frame: number;
  actor: number;
  skill: string;
  hit: number | null;
  amount: number;
  element: string | null;
  reaction: string | null;
  critical: boolean | null;
  buffs: string[];
}

export interface BattleSummary {
  completed: boolean;
  error: string | null;
  error_path: string | null;
  damage_mode: string;
  duration_frames: number;
  total_damage: number;
  dps: number;
  names: Record<string, string>;
  characters: { id: number; name: string; damage: number; share: number }[];
  skills: { name: string; actor: number | null; damage: number; share: number }[];
  rotations: { name: string; index: number; start_frame: number; end_frame: number; total_damage: number; dps: number }[];
  panels: Record<string, StatMap>;
  assumptions: string[];
  logs: LogEntry[];
}

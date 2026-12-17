/** 与引擎 JSON 对应的类型（configs/battle/team.json 与 gi_simulator.web 的返回值）。 */

export type Element = 'pyro' | 'hydro' | 'anemo' | 'electro' | 'dendro' | 'cryo' | 'geo';

export interface CatalogCharacter {
  key: string;
  id: number;
  name: string;
  element: Element;
  weapon: string;
  actions: string[];
  /** 不做成按钮、但引擎接受的动作（每段普攻、角色专属动作）。 */
  more_actions?: string[];
  /** 动作能带的参数名，写法 动作名[参数=整数]。 */
  action_params?: Record<string, string[]>;
  /** 角色专属动作的中文名（同名动作在不同角色身上含义不同，如 ring）。 */
  action_labels?: Record<string, string>;
  /** 天赋相同、动作不同的版本（旅行者的空 / 荧），第一个为默认。 */
  variants?: { key: string; name: string }[];
}

export interface CatalogWeapon {
  key: string;
  name: string;
  rarity: number;
  weapon: string;
  /** 一、二星武器没有副属性。 */
  main_stat: string | null;
  /** 被动靠概率触发，可以设成必定触发（西风、祭礼系列）。 */
  always_proc?: boolean;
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
  stats: {
    substats: string[];
    totals: string[];
    /** 五星单条副词条平均档（引擎口径），按词条数填副词条时换算数值。 */
    substat_averages: StatMap;
    main: Record<'sands' | 'goblet' | 'circlet', string[]>;
  };
}

export type StatMap = Record<string, number>;

export type Artifacts =
  | { mode: 'manual'; main_stats: Record<string, string>; substats: StatMap; sets: Record<string, number> }
  | { mode: 'totals'; total_stats: StatMap; sets: Record<string, number> };

export type SubstatInput = 'value' | 'rolls';

/** 每种填法上次填的内容，切换填法时取回；只存在网页里，不发给引擎。 */
export type ArtifactDrafts = Partial<Record<Artifacts['mode'], Artifacts>>;

export interface TeamMember {
  character: { id: string; level?: number; ascension?: number };
  constellation?: number;
  /** 天赋相同、动作不同的版本（旅行者的空 / 荧）；不写为目录里的第一个。 */
  variant?: string;
  weapon?: { key: string; level?: number; ascension?: number; refinement?: number; always_proc?: boolean };
  artifacts?: Artifacts;
  artifact_drafts?: ArtifactDrafts;
  /** 填副词条合计时按数值还是按词条数输入；只存在网页里，不发给引擎。 */
  substat_input?: SubstatInput;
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
  /** 爆发不检查能量（冷却照旧），并记下每次差多少；旧版存档里没有。 */
  ignore_burst_energy?: boolean;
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
  /**
   * 月曜、星耀等多人贡献的反应，按计入的伤害从高到低：amount 是计入这名角色的伤害，own 是其按自己面板结算的伤害
   * （期望模式为暴击期望），rank 是排名（只有随机模式有）；旧版结果里没有，旧版的贡献者也没有 own / rank。
   */
  contributors?: { id: number; amount: number; own?: number | null; rank?: number | null; buffs: string[] }[];
}

/** 一次能量变化；change 为 null 表示技能自己已经改过能量，只知道变化后的值。 */
export interface EnergyEvent {
  frame: number;
  after: number;
  change: number | null;
  reason: string;
  /** 超出能量上限、没能存下的部分。 */
  wasted?: number;
  /** 拾取微粒时：产出微粒的角色、个数与元素。 */
  source?: number;
  count?: number;
  element?: string;
}

export interface EnergyTrack {
  id: number;
  max: number;
  initial: number;
  events: EnergyEvent[];
}

/** 「爆发无视能量」时，一次爆发开始那一刻需要、已有和差多少能量。 */
export interface BurstEnergy {
  frame: number;
  actor: number;
  action: string;
  resource: string;
  required: number;
  available: number;
  missing: number;
}

/** 一个在场动作：从开始到可以接下一个动作的那一帧。 */
export interface TimelineAction {
  actor: number;
  action: string;
  start: number;
  end: number;
}

/** 在场动作的时间线；后台动作（召唤物、协同攻击等）不在其中，它们的伤害见逐段伤害。 */
export interface Timeline {
  /** 队伍顺序。 */
  party: number[];
  initial_active: number;
  actions: TimelineAction[];
  /** frame 是切入的角色登场的那一帧。 */
  swaps: { frame: number; from: number; to: number }[];
  /** swap_cooldown：等切人冷却结束。 */
  waits: { start: number; frames: number; reason: 'wait' | 'swap_cooldown' }[];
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
  /** 按队伍顺序；旧版引擎的结果里没有。 */
  energy?: EnergyTrack[];
  /** 只有打开「爆发无视能量」时才有内容。 */
  burst_energy?: BurstEnergy[];
  /** 旧版引擎的结果里没有。 */
  timeline?: Timeline;
}

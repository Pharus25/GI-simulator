import skirkTeam from '../../../configs/battle/team.json';
import skirkSequence from '../../../configs/battle/sequence.json';
import skirkRun from '../../../configs/battle/run.json';
import { planFromEngine, type EngineSequence, type Plan } from './rotation';
import type { Catalog, CatalogCharacter, RunOptions, Team, TeamMember } from './types';

export interface Preset {
  id: string;
  team: Team;
  sequence: EngineSequence;
  options: RunOptions;
}

const runOptions = (run: { seed?: number; damage_mode?: string }): RunOptions => ({
  seed: run.seed ?? 0,
  damage_mode: run.damage_mode === 'sampled' ? 'sampled' : 'expected',
});

/** 仓库里 configs/battle 的示例配置，打包时直接带进网页。 */
export const PRESETS: Preset[] = [
  { id: 'skirk', team: skirkTeam as unknown as Team, sequence: skirkSequence as EngineSequence, options: runOptions(skirkRun) },
];

export const DEFAULT_OPTIONS: RunOptions = { seed: 0, damage_mode: 'expected' };

export interface Workspace {
  team: Team;
  plan: Plan;
  options: RunOptions;
}

export function workspaceFromPreset(preset: Preset): Workspace {
  return { team: structuredClone(preset.team), plan: planFromEngine(preset.sequence), options: { ...preset.options } };
}

/** 新加入的角色带一套通用配装：同类型的第一把五星武器、攻击沙 / 本元素杯 / 暴击冠。 */
export function defaultMember(character: CatalogCharacter, catalog: Catalog): TeamMember {
  const weapons = catalog.weapons.filter((w) => w.weapon === character.weapon);
  const weapon = weapons.find((w) => w.rarity === 5) ?? weapons[0];
  return {
    character: { id: character.key, level: 90, ascension: 6 },
    constellation: 0,
    ...(weapon ? { weapon: { key: weapon.key, level: 90, ascension: 6, refinement: 1 } } : {}),
    artifacts: {
      mode: 'manual',
      main_stats: { sands: 'attack_percent', goblet: `${character.element}_damage_bonus`, circlet: 'crit_rate' },
      substats: { crit_rate: 20, crit_damage: 40, attack_percent: 15 },
      sets: {},
    },
    talents: { normal: 10, skill: 10, burst: 10 },
    buffs: [],
  };
}

const STORAGE_KEY = 'escoffier-kitchen.v1';

/** 改过名的动作：旧草稿、分享链接和配队里的旧写法换成新写法。 */
const RENAMED_ACTIONS: Record<string, string> = { skill_hold_c4: 'skill_hold[hold_c4=1]' };

function renameActions(plan: Plan): Plan {
  return JSON.parse(JSON.stringify(plan), (key, value) =>
    (key === 'name' && typeof value === 'string' && Object.hasOwn(RENAMED_ACTIONS, value) ? RENAMED_ACTIONS[value] : value));
}

/** 检查草稿、分享链接或配队列表里读出的数据；缺队伍或手法时返回 null，旧版缺的设置用默认值补上。 */
export function parseWorkspace(data: unknown): Workspace | null {
  const ws = data as Partial<Workspace> | null | undefined;
  if (!Array.isArray(ws?.team?.party) || !Array.isArray(ws.plan?.rotations)) return null;
  return { team: ws.team, plan: renameActions(ws.plan), options: { ...DEFAULT_OPTIONS, ...ws.options } };
}

/** 自动保存的草稿；savedId 是它对应「我的配队」里的哪一条，没有对应时为 null。 */
export interface Draft {
  workspace: Workspace;
  savedId: string | null;
}

export function loadDraft(): Draft | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const data = JSON.parse(raw);
    const workspace = parseWorkspace(data);
    return workspace && { workspace, savedId: typeof data.savedId === 'string' ? data.savedId : null };
  } catch {
    return null;
  }
}

export function saveDraft({ workspace, savedId }: Draft) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ ...workspace, savedId }));
  } catch {
    // 隐私模式或存储已满时不保存，不影响使用。
  }
}

// ---- 分享链接：把队伍、手法和设置压缩进地址的 # 后面，不经过任何服务器 ----

function toBase64Url(bytes: Uint8Array): string {
  let binary = '';
  bytes.forEach((b) => (binary += String.fromCharCode(b)));
  return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function fromBase64Url(text: string): Uint8Array {
  const binary = atob(text.replace(/-/g, '+').replace(/_/g, '/'));
  return Uint8Array.from(binary, (c) => c.charCodeAt(0));
}

async function transform(bytes: Uint8Array, stream: CompressionStream | DecompressionStream): Promise<Uint8Array> {
  const output = new Blob([bytes as BlobPart]).stream().pipeThrough(stream);
  return new Uint8Array(await new Response(output).arrayBuffer());
}

export async function encodeShare(workspace: Workspace): Promise<string> {
  const json = new TextEncoder().encode(JSON.stringify(workspace));
  return 's=' + toBase64Url(await transform(json, new CompressionStream('deflate-raw')));
}

export async function decodeShare(hash: string): Promise<Workspace | null> {
  const match = /^#?s=([A-Za-z0-9_-]+)$/.exec(hash);
  if (!match) return null;
  try {
    const bytes = await transform(fromBase64Url(match[1]), new DecompressionStream('deflate-raw'));
    return parseWorkspace(JSON.parse(new TextDecoder().decode(bytes)));
  } catch {
    return null;
  }
}

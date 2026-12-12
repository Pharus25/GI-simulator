/**
 * 「我的配队」：用户主动保存的队伍、手法和模拟设置，存在浏览器的 localStorage 里。
 *
 * 与自动保存的草稿（presets.ts）分开存。每次改动都先重新读取再写回，免得开着两个标签页时互相覆盖；
 * 写不进去时抛 LibraryError，由界面提示，不能像草稿那样悄悄忽略。
 */
import { parseWorkspace, type Workspace } from './presets';
import { runTeam } from './team';

export interface SavedTeam {
  id: string;
  name: string;
  /** 最近一次保存内容的时间（毫秒）；改名和记录 DPS 不算。 */
  savedAt: number;
  /** 这份内容上次模拟的 DPS；保存后还没模拟过时为 null。 */
  dps: number | null;
  workspace: Workspace;
}

export class LibraryError extends Error {}

export const LIBRARY_KEY = 'escoffier-kitchen.library';
const VERSION = 1;

/** 键按字母排序、去掉值为 false 的开关的 JSON，免得字段先后不同、开关打开又关上被当成改动。 */
function stableStringify(value: unknown): string {
  return JSON.stringify(value, (_key, v) =>
    v && typeof v === 'object' && !Array.isArray(v)
      ? Object.fromEntries(Object.entries(v).filter(([, x]) => x !== false).sort(([a], [b]) => (a < b ? -1 : 1)))
      : v);
}

/** 用来判断两份配队内容是否相同；不看只在网页里用的字段（如另一种圣遗物填法的草稿）。 */
export function contentKey({ team, plan, options }: Workspace): string {
  return stableStringify([runTeam(team, plan), plan, options]);
}

function parseLibrary(raw: string | null): SavedTeam[] {
  if (!raw) return [];
  let data: { version?: unknown; teams?: unknown } | null;
  try {
    data = JSON.parse(raw);
  } catch {
    throw new LibraryError('「我的配队」的数据已损坏，读不出来。');
  }
  if (data?.version !== VERSION || !Array.isArray(data.teams)) {
    throw new LibraryError('「我的配队」是用另一个版本的网页保存的，请刷新页面再试。');
  }
  return data.teams.flatMap((entry) => {
    const workspace = parseWorkspace(entry?.workspace);
    if (!workspace || typeof entry.id !== 'string') return [];
    return [{
      id: entry.id,
      name: String(entry.name ?? ''),
      savedAt: Number(entry.savedAt) || 0,
      dps: typeof entry.dps === 'number' ? entry.dps : null,
      workspace,
    }];
  });
}

/** 读取列表，读不出来时抛 LibraryError。 */
export function readLibrary(): SavedTeam[] {
  let raw: string | null;
  try {
    raw = localStorage.getItem(LIBRARY_KEY);
  } catch {
    throw new LibraryError('浏览器不允许这个网页保存数据，可能是隐私模式。');
  }
  return parseLibrary(raw);
}

/** 读取列表，读不出来时当作空列表（原数据留着，保存时会提示原因）。 */
export function loadLibrary(): SavedTeam[] {
  try {
    return readLibrary();
  } catch {
    return [];
  }
}

/** 在最新的列表上改动并写回，返回新列表；change 原样返回列表时不写。 */
export function updateLibrary(change: (teams: SavedTeam[]) => SavedTeam[]): SavedTeam[] {
  const before = readLibrary();
  const teams = change(before);
  if (teams === before) return before;
  try {
    localStorage.setItem(LIBRARY_KEY, JSON.stringify({ version: VERSION, teams }));
  } catch {
    throw new LibraryError('没有保存成功：浏览器的存储空间已满，或不允许这个网页保存数据。');
  }
  return teams;
}

export function newTeamId(): string {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
}

/** 保存一份内容：已有这个 id 时更新它，没有时新增（例如在另一个标签页里被删掉了）。新保存的排最前。 */
export function putTeam(team: SavedTeam) {
  return (teams: SavedTeam[]): SavedTeam[] => [team, ...teams.filter((t) => t.id !== team.id)];
}

export function renameTeam(id: string, name: string) {
  return (teams: SavedTeam[]): SavedTeam[] => teams.map((t) => (t.id === id ? { ...t, name } : t));
}

export function removeTeam(id: string) {
  return (teams: SavedTeam[]): SavedTeam[] => teams.filter((t) => t.id !== id);
}

/** 模拟完成后，给内容相同的配队记下 DPS。 */
export function recordDps(workspace: Workspace, dps: number) {
  const key = contentKey(workspace);
  return (teams: SavedTeam[]): SavedTeam[] => {
    const matches = (t: SavedTeam) => t.dps !== dps && contentKey(t.workspace) === key;
    return teams.some(matches) ? teams.map((t) => (matches(t) ? { ...t, dps } : t)) : teams;
  };
}

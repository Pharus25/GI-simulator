import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  contentKey, LIBRARY_KEY, LibraryError, loadLibrary, putTeam, recordDps, removeTeam, renameTeam, updateLibrary, type SavedTeam,
} from './library';
import { decodeShare, encodeShare, loadDraft, PRESETS, saveDraft, workspaceFromPreset } from './presets';

const skirk = () => workspaceFromPreset(PRESETS[0]);
/** 与 skirk 内容不同的另一套配队。 */
const other = () => {
  const ws = skirk();
  ws.team.party.reverse();
  ws.plan.rotations[0].steps.push({ kind: 'repeat', times: 2, steps: [{ kind: 'wait', seconds: 1.5 }] });
  ws.options = { seed: 7, damage_mode: 'sampled' };
  return ws;
};
const saved = (id: string, patch: Partial<SavedTeam> = {}): SavedTeam =>
  ({ id, name: id, savedAt: 1, dps: null, workspace: skirk(), ...patch });

let store: Map<string, string>;
let full: boolean;
beforeEach(() => {
  store = new Map();
  full = false;
  vi.stubGlobal('localStorage', {
    getItem: (key: string) => store.get(key) ?? null,
    setItem: (key: string, value: string) => {
      if (full) throw new Error('QuotaExceededError');
      store.set(key, value);
    },
  });
});

describe('renamed actions', () => {
  it('updates old drafts, share links and saved teams', async () => {
    const withAction = (name: string) => {
      const ws = skirk();
      ws.plan.rotations[0].steps.push({ kind: 'actor', actor: 'bennett', items: [{ kind: 'group', times: 2, items: [{ kind: 'action', name, count: 1 }] }] });
      return ws;
    };
    const updated = withAction('skill_hold[hold_c4=1]');
    expect(await decodeShare(await encodeShare(withAction('skill_hold_c4')))).toEqual(updated);
    expect(await decodeShare(await encodeShare(updated))).toEqual(updated);
  });
});

describe('library', () => {
  it('adds, updates, renames and removes teams', () => {
    updateLibrary(putTeam(saved('a')));
    updateLibrary(putTeam(saved('b')));
    expect(loadLibrary().map((t) => t.id)).toEqual(['b', 'a']);
    updateLibrary(putTeam(saved('a', { workspace: other(), savedAt: 2 })));
    expect(loadLibrary().map((t) => [t.id, t.savedAt])).toEqual([['a', 2], ['b', 1]]);
    expect(loadLibrary()[0].workspace).toEqual(other());
    updateLibrary(renameTeam('b', '新名字'));
    expect(loadLibrary()[1].name).toBe('新名字');
    updateLibrary(removeTeam('a'));
    expect(loadLibrary().map((t) => t.id)).toEqual(['b']);
  });

  it('reports a failed write and keeps the old list', () => {
    updateLibrary(putTeam(saved('a')));
    full = true;
    expect(() => updateLibrary(putTeam(saved('b')))).toThrow(LibraryError);
    expect(loadLibrary().map((t) => t.id)).toEqual(['a']);
  });

  it.each(['{broken', '{"version":99,"teams":[]}'])('never overwrites data it cannot read: %s', (raw) => {
    store.set(LIBRARY_KEY, raw);
    expect(loadLibrary()).toEqual([]);
    expect(() => updateLibrary(putTeam(saved('a')))).toThrow(LibraryError);
    expect(store.get(LIBRARY_KEY)).toBe(raw);
  });

  it('records DPS only on teams with the same content', () => {
    updateLibrary(putTeam(saved('a')));
    updateLibrary(putTeam(saved('b', { workspace: other() })));
    updateLibrary(recordDps(skirk(), 12345));
    expect(loadLibrary().map((t) => t.dps)).toEqual([null, 12345]);
  });
});

describe('contentKey', () => {
  it('ignores key order and web-only fields', () => {
    const ws = skirk();
    const [first, ...rest] = ws.team.party;
    const reordered = Object.fromEntries(Object.entries(first).reverse()) as typeof first;
    const same = {
      ...ws,
      team: { ...ws.team, party: [{ ...reordered, substat_input: 'rolls' as const, artifact_drafts: {} }, ...rest] },
      options: { ...ws.options, ignore_burst_energy: false },
    };
    expect(contentKey(same)).toBe(contentKey(ws));
  });

  it('changes with gear, rotation and options', () => {
    const base = contentKey(skirk());
    const gear = skirk();
    gear.team.party[0].constellation = 5;
    const plan = skirk();
    plan.plan.rotations[0].repeat += 1;
    const options = skirk();
    options.options.seed += 1;
    for (const ws of [gear, plan, options]) expect(contentKey(ws)).not.toBe(base);
  });
});

describe('draft', () => {
  it('keeps the link to the saved team and reads drafts without one', () => {
    saveDraft({ workspace: skirk(), savedId: 'a' });
    expect(loadDraft()).toEqual({ workspace: skirk(), savedId: 'a' });
    store.set('escoffier-kitchen.v1', JSON.stringify(skirk()));
    expect(loadDraft()).toEqual({ workspace: skirk(), savedId: null });
  });

  it('round-trips a share link', async () => {
    expect(await decodeShare('#' + (await encodeShare(other())))).toEqual(other());
  });
});

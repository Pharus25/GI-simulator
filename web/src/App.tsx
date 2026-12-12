import { useEffect, useMemo, useRef, useState } from 'react';
import { engine, EngineInputError, useEngineStatus } from './engine/client';
import { leadIndex, runTeam } from './model/team';
import { formatNumber } from './model/labels';
import {
  decodeShare, defaultMember, encodeShare, loadDraft, PRESETS, saveDraft, workspaceFromPreset, type Workspace,
} from './model/presets';
import {
  contentKey, LIBRARY_KEY, loadLibrary, newTeamId, putTeam, readLibrary, recordDps, removeTeam, renameTeam, updateLibrary, type SavedTeam,
} from './model/library';
import { locateEnginePath, planToEngine, renameActor, validatePlan, type PlanLocation } from './model/rotation';
import type { RunRequest } from './model/compare';
import type { BattleSummary, Catalog, CatalogCharacter, StatMap, TeamMember } from './model/types';
import { CharacterDrawer } from './components/CharacterDrawer';
import { CharacterPicker } from './components/CharacterPicker';
import { Report } from './components/Report';
import { RotationSection } from './components/RotationSection';
import { RunPanel } from './components/RunPanel';
import { SaveTeam, TeamLibrary } from './components/TeamLibrary';
import { TeamSection } from './components/TeamSection';
import { Logo, Sticker } from './components/ui';
import { useWelcome, Welcome } from './components/Welcome';

interface RunState {
  result: BattleSummary | null;
  /** 跑出这份结果的引擎输入，换武器对比以它为基准。 */
  request: RunRequest | null;
  /** 跑这次结果时的配置快照，与当前配置不同即为「已过期」。 */
  key: string | null;
  /** 这次主模拟花了几毫秒，换武器对比用它估计每把要多久。 */
  elapsedMs: number | null;
  running: boolean;
  error: string | null;
  errorLocation: PlanLocation | null;
}

const NO_RUN: RunState = { result: null, request: null, key: null, elapsedMs: null, running: false, error: null, errorLocation: null };

const workspaceKey = (ws: Workspace) => JSON.stringify([runTeam(ws.team, ws.plan), planToEngine(ws.plan), ws.options]);

export function App() {
  const status = useEngineStatus();
  const [welcomeOpen, dismissWelcome] = useWelcome();
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [draft] = useState(() => loadDraft() ?? { workspace: workspaceFromPreset(PRESETS[0]), savedId: null });
  const [ws, setWs] = useState<Workspace>(draft.workspace);
  const [teams, setTeams] = useState<SavedTeam[]>(loadLibrary);
  /** 当前草稿是从「我的配队」里哪一条来的。 */
  const [savedId, setSavedId] = useState<string | null>(draft.savedId);
  const [libraryOpen, setLibraryOpen] = useState(false);
  const [view, setView] = useState<'bench' | 'report'>('bench');
  const [editing, setEditing] = useState<{ index: number; snapshot: TeamMember } | null>(null);
  const [picker, setPicker] = useState<{ replace?: number } | null>(null);
  const [panels, setPanels] = useState<Record<string, StatMap>>({});
  const [run, setRun] = useState<RunState>(NO_RUN);
  const [note, setNote] = useState<{ text: string; error?: boolean } | null>(null);
  const noteTimer = useRef(0);
  const notify = (text: string, error = false) => {
    setNote({ text, error });
    clearTimeout(noteTimer.current);
    noteTimer.current = window.setTimeout(() => setNote(null), error ? 10000 : 4000);
  };

  const findSame = (workspace: Workspace) => {
    const key = contentKey(workspace);
    return teams.find((t) => contentKey(t.workspace) === key);
  };
  /** 换成 next 不会丢东西：内容相同，或当前草稿在「我的配队」、示例里已经有一份。 */
  const isSafe = (next: Workspace) => {
    const key = contentKey(ws);
    return key === contentKey(next) || !!findSame(ws) || PRESETS.some((p) => contentKey(workspaceFromPreset(p)) === key);
  };
  /** 用另一套配队换掉当前草稿；有没保存的改动时先确认。 */
  const replaceWorkspace = (next: Workspace, nextId: string | null, what: string): boolean => {
    if (!isSafe(next) && !window.confirm(`当前配队有没保存的改动，${what}会替换掉它，确定吗？`)) return false;
    setWs(next);
    setSavedId(nextId);
    setRun(NO_RUN);
    setEditing(null);
    setPicker(null);
    setView('bench');
    return true;
  };
  /** 改动「我的配队」；写不进去时提示原因并返回 false。 */
  const changeLibrary = (change: (teams: SavedTeam[]) => SavedTeam[]): boolean => {
    try {
      setTeams(updateLibrary(change));
      setNote(null);
      return true;
    } catch (error) {
      notify((error as Error).message, true);
      return false;
    }
  };

  useEffect(() => {
    engine.start();
    fetch('py/catalog.json')
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then(setCatalog)
      .catch(() => engine.catalog().then(setCatalog).catch(() => undefined));
    try {
      readLibrary();
    } catch (error) {
      notify((error as Error).message, true);
    }
    const { hash } = location;
    if (!hash.startsWith('#s=')) return;
    // 先清掉地址里的内容再解码，免得开发模式下重复执行时确认两次。
    history.replaceState(null, '', location.pathname + location.search);
    decodeShare(hash).then((shared) => {
      if (shared) replaceWorkspace(shared, findSame(shared)?.id ?? null, '打开分享的配队');
      else notify('这条分享链接不完整，打不开。', true);
    });
  }, []);

  useEffect(() => saveDraft({ workspace: ws, savedId }), [ws, savedId]);

  // 另一个标签页改了「我的配队」时跟着更新。
  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.key === LIBRARY_KEY || event.key === null) setTeams(loadLibrary());
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, []);

  // 开场面板随配装实时更新（引擎里只算面板，约几十毫秒）。
  useEffect(() => {
    if (status.state !== 'ready') return;
    const timer = setTimeout(() => {
      engine.panels(ws.team).then((r) => setPanels(r.panels)).catch(() => undefined);
    }, 250);
    return () => clearTimeout(timer);
  }, [ws.team, status.state]);

  const partyKeys = useMemo(() => ws.team.party.map((m) => m.character.id), [ws.team]);
  const issues = useMemo(() => validatePlan(ws.plan, partyKeys), [ws.plan, partyKeys]);
  const currentKey = useMemo(() => workspaceKey(ws), [ws]);
  const stale = run.result !== null && run.key !== currentKey;
  const saved = teams.find((t) => t.id === savedId);
  const dirty = useMemo(() => !!saved && contentKey(saved.workspace) !== contentKey(ws), [saved, ws]);
  const errorLocation = stale ? null : run.errorLocation;
  const names = (key: string) => catalog?.characters.find((c) => c.key === key)?.name ?? key;
  const title = [ws.team.party.map((m) => names(m.character.id)).join('、'), ws.plan.rotations[0]?.name].filter(Boolean).join(' · ');

  const update = (patch: Partial<Workspace>) => setWs((current) => ({ ...current, ...patch }));
  const setMember = (index: number, member: TeamMember) =>
    setWs((current) => ({ ...current, team: { ...current.team, party: current.team.party.map((m, i) => (i === index ? member : m)) } }));

  const simulate = async () => {
    if (issues.length) {
      setRun((r) => ({ ...r, error: `手法里有 ${issues.length} 处需要先改好，已用红色标出。`, errorLocation: null }));
      return;
    }
    const key = currentKey;
    const request: RunRequest = { team: runTeam(ws.team, ws.plan), sequence: planToEngine(ws.plan), options: ws.options };
    setRun((r) => ({ ...r, running: true, error: null }));
    try {
      const began = performance.now();
      const result = await engine.simulate(request.team, request.sequence, request.options);
      if (result.completed) {
        try {
          setTeams(updateLibrary(recordDps(ws, result.dps)));
        } catch {
          // 只是附带记一下 DPS，写不进去不打扰用户。
        }
      }
      setRun({ result, request, key, elapsedMs: performance.now() - began, running: false, error: null, errorLocation: result.completed ? null : locateEnginePath(ws.plan, result.error_path) });
    } catch (error) {
      const message = (error as Error).message;
      const location = locateEnginePath(ws.plan, message.split(':')[0]);
      const text = error instanceof EngineInputError
        ? `配置没有通过检查：${location ? message.slice(message.indexOf(':') + 1).trim() : message}`
        : `引擎出错了：${message}`;
      setRun((r) => ({ ...r, running: false, error: text, errorLocation: location, key: location ? key : r.key }));
    }
  };

  const loadPreset = (id: string) => {
    const preset = PRESETS.find((p) => p.id === id);
    if (preset) replaceWorkspace(workspaceFromPreset(preset), null, '载入示例');
  };

  /** 保存当前草稿：给了名称就存成新的一条，否则更新当前对应的那条。 */
  const saveTeam = (name?: string) => {
    const id = name === undefined && saved ? saved.id : newTeamId();
    const label = name ?? saved?.name ?? title;
    const dps = run.result?.completed && !stale ? run.result.dps : null;
    if (!changeLibrary(putTeam({ id, name: label, savedAt: Date.now(), dps, workspace: ws }))) return;
    setSavedId(id);
    notify(`已保存「${label}」。`);
  };

  const loadTeam = (team: SavedTeam) => {
    if (replaceWorkspace(team.workspace, team.id, team.id === savedId ? '恢复成保存的样子' : `载入「${team.name}」`)) setLibraryOpen(false);
  };

  const deleteTeam = (team: SavedTeam) => {
    if (window.confirm(`删除「${team.name}」？删掉后找不回来。`)) changeLibrary(removeTeam(team.id));
  };

  const share = async (workspace: Workspace) => {
    try {
      const url = `${location.origin}${location.pathname}#${await encodeShare(workspace)}`;
      await navigator.clipboard.writeText(url);
      notify('链接已复制，打开它就能看到同样的队伍和手法。');
    } catch {
      notify('复制失败，浏览器可能不允许访问剪贴板。', true);
    }
  };

  const pick = (character: CatalogCharacter) => {
    if (!catalog) return;
    const member = defaultMember(character, catalog);
    const replace = picker?.replace;
    setPicker(null);
    setWs((current) => {
      const party = [...current.team.party];
      let plan = current.plan;
      if (replace !== undefined) {
        plan = renameActor(plan, party[replace].character.id, character.key);
        party[replace] = member;
      } else {
        party.push(member);
      }
      return { ...current, plan, team: { ...current.team, party } };
    });
    const index = replace ?? ws.team.party.length;
    setEditing({ index, snapshot: member });
  };

  /** 角色卡上的移出按钮：确认后移出，手法里这个角色的步骤留着标红。 */
  const removeMember = (index: number) => {
    if (!window.confirm(`把${names(ws.team.party[index].character.id)}移出队伍？手法里这个角色的步骤会标红，需要手动删掉或换人。`)) return;
    setEditing(null);
    setWs((current) => ({ ...current, team: { ...current.team, party: current.team.party.filter((_, i) => i !== index) } }));
  };

  const editingMember = editing ? ws.team.party[editing.index] : undefined;
  const editingInfo = editingMember ? catalog?.characters.find((c) => c.key === editingMember.character.id) : undefined;

  return (
    <>
      <header className="topbar">
        <div className="wrap">
          <div className="brand">
            <Logo />
            <div className="brand-name">爱可菲的实验厨房</div>
          </div>
          {saved && (
            <div className="current-team" title={saved.name}>
              <span>{saved.name}</span>
              {dirty && <span className="badge badge-stale">未保存</span>}
            </div>
          )}
          <SaveTeam current={saved} dirty={dirty} defaultName={title} onUpdate={() => saveTeam()} onCreate={saveTeam} />
          <button type="button" className="btn" onClick={() => setLibraryOpen(true)}>我的配队{teams.length ? ` · ${teams.length}` : ''}</button>
          <select className="select" style={{ width: 'auto', minWidth: 170 }} aria-label="载入示例队伍" value="" onChange={(e) => loadPreset(e.target.value)}>
            <option value="">载入示例队伍…</option>
            {PRESETS.map((p) => (
              <option key={p.id} value={p.id}>{p.team.party.map((m) => names(m.character.id)).join('、')}</option>
            ))}
          </select>
          <button type="button" className="btn" disabled title="需要额外的代理服务，后续版本提供">UID 导入 · 即将推出</button>
          <button type="button" className="btn" onClick={() => share(ws)}>分享链接</button>
        </div>
        {note && <div className="wrap small" role="status" style={{ paddingBottom: 10, color: note.error ? 'var(--danger)' : 'var(--ice-ink)' }}>{note.text}</div>}
      </header>

      {view === 'report' && run.result ? (
        <Report result={run.result} request={run.request} elapsedMs={run.elapsedMs} stale={stale} title={title} team={ws.team} options={ws.options} catalog={catalog} onBack={() => setView('bench')} />
      ) : (
        <main className="wrap workbench">
          {welcomeOpen && <Welcome onClose={dismissWelcome} />}
          <div className="col-main">
            <TeamSection team={ws.team} lead={leadIndex(ws.team, ws.plan)} catalog={catalog} panels={panels} onEdit={(index) => setEditing({ index, snapshot: ws.team.party[index] })} onAdd={() => setPicker({})} onReplace={(index) => setPicker({ replace: index })} onRemove={removeMember} />
            <div className="divider" aria-hidden="true">
              <svg width="14" height="14" viewBox="0 0 14 14"><path d="M7 1v12M1.8 4l10.4 6M1.8 10l10.4-6" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round" /></svg>
            </div>
            <RotationSection plan={ws.plan} team={ws.team} catalog={catalog} issues={issues} errorLocation={errorLocation} onChange={(plan) => update({ plan })} />
          </div>
          <aside className="col-side" aria-label="模拟">
            <RunPanel
              team={ws.team}
              options={ws.options}
              catalog={catalog}
              status={status}
              running={run.running}
              result={run.result}
              stale={stale}
              runError={run.error}
              onRun={simulate}
              onTeam={(team) => update({ team })}
              onOptions={(options) => update({ options })}
              onReport={() => { setView('report'); window.scrollTo(0, 0); }}
            />
            <div className="card note">
              <Sticker mood="notice" size={52} className="note-sticker" />
              <div>
                正在编辑的队伍和手法会自动留在这台设备的浏览器里；想留下多套，点顶栏的「保存配队」，之后在「我的配队」里切换。改了配装或手法后，结果会标成「已过期」，再点一次开始模拟即可。某个动作放不出来（比如能量不够、还在冷却）时，会直接在那个动作上标红。
              </div>
            </div>
          </aside>
          <div className="mobile-runbar">
            <div style={{ flex: '0 0 auto', minWidth: 90 }}>
              <div className="small muted">DPS</div>
              <div className="serif" style={{ fontWeight: 700, fontSize: 18 }}>{run.result ? formatNumber(run.result.dps) : '—'}</div>
            </div>
            <button type="button" className="btn-primary" onClick={simulate} disabled={run.running || status.state !== 'ready'}>
              {run.running ? '模拟中…' : status.state === 'loading' ? '引擎加载中…' : '开始模拟'}
            </button>
          </div>
        </main>
      )}
      <footer className="wrap site-footer">
        非官方工具。页面中的《原神》图片与素材 © miHoYo
      </footer>

      {editing && editingMember && catalog && (
        <CharacterDrawer
          key={editing.index}
          member={editingMember}
          index={editing.index}
          catalog={catalog}
          panel={editingInfo ? panels[String(editingInfo.id)] : undefined}
          onChange={(member) => setMember(editing.index, member)}
          onCancel={() => { setMember(editing.index, editing.snapshot); setEditing(null); }}
          onDone={() => setEditing(null)}
        />
      )}
      {libraryOpen && (
        <TeamLibrary
          teams={teams}
          currentId={savedId}
          dirty={dirty}
          catalog={catalog}
          note={note}
          onLoad={loadTeam}
          onRename={(team, name) => changeLibrary(renameTeam(team.id, name))}
          onShare={(team) => share(team.workspace)}
          onRemove={deleteTeam}
          onClose={() => setLibraryOpen(false)}
        />
      )}
      {picker && catalog && (
        <CharacterPicker
          catalog={catalog}
          taken={partyKeys}
          title={picker.replace !== undefined ? `替换${names(partyKeys[picker.replace])}` : `队伍第 ${ws.team.party.length + 1} 位`}
          onPick={pick}
          onClose={() => setPicker(null)}
        />
      )}
    </>
  );
}

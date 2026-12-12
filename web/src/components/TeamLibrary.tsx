import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { formatNumber } from '../model/labels';
import type { SavedTeam } from '../model/library';
import type { Catalog } from '../model/types';
import { Avatar, Icon, Popover, Sticker } from './ui';

const NAME_MAX = 60;

function formatTime(time: number): string {
  return new Date(time).toLocaleString('zh-CN', { year: 'numeric', month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

function NameForm({ initial, submitLabel, onSubmit }: { initial: string; submitLabel: string; onSubmit: (name: string) => void }) {
  const [name, setName] = useState(initial);
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (name.trim()) onSubmit(name.trim());
  };
  return (
    <form className="name-form" onSubmit={submit}>
      <input className="input" aria-label="配队名称" maxLength={NAME_MAX} value={name} onChange={(e) => setName(e.target.value)} onFocus={(e) => e.target.select()} autoFocus />
      <button type="submit" className="btn" disabled={!name.trim()}>{submitLabel}</button>
    </form>
  );
}

interface SaveProps {
  /** 当前草稿对应的已保存配队。 */
  current: SavedTeam | undefined;
  dirty: boolean;
  defaultName: string;
  /** 更新当前这一条。 */
  onUpdate: () => void;
  /** 存成新的一条。 */
  onCreate: (name: string) => void;
}

/** 顶栏的保存按钮：没保存过时先填名称；保存过的直接更新，也可以另存为新的一条。 */
export function SaveTeam({ current, dirty, defaultName, onUpdate, onCreate }: SaveProps) {
  const [naming, setNaming] = useState(false);
  const close = useCallback(() => setNaming(false), []);
  return (
    <>
      {current && <button type="button" className="btn" disabled={!dirty} onClick={onUpdate}>{dirty ? '保存' : '已保存'}</button>}
      {(!current || dirty) && (
        <span className="save-anchor">
          <button type="button" className="btn" aria-expanded={naming} onClick={() => setNaming(!naming)}>{current ? '另存为…' : '保存配队'}</button>
          {naming && (
            <Popover label="保存配队" className="popover-wide" onClose={close}>
              <div className="popover-title">给这套配队起个名字</div>
              <NameForm initial={defaultName.slice(0, NAME_MAX)} submitLabel="保存" onSubmit={(name) => { close(); onCreate(name); }} />
            </Popover>
          )}
        </span>
      )}
    </>
  );
}

interface LibraryProps {
  teams: SavedTeam[];
  currentId: string | null;
  dirty: boolean;
  catalog: Catalog | null;
  /** 上一次操作的结果；弹窗会挡住顶栏，所以在这里也显示。 */
  note: { text: string; error?: boolean } | null;
  onLoad: (team: SavedTeam) => void;
  onRename: (team: SavedTeam, name: string) => void;
  onShare: (team: SavedTeam) => void;
  onRemove: (team: SavedTeam) => void;
  onClose: () => void;
}

/** 「我的配队」弹窗。 */
export function TeamLibrary({ teams, currentId, dirty, catalog, note, onLoad, onRename, onShare, onRemove, onClose }: LibraryProps) {
  const [renaming, setRenaming] = useState<string | null>(null);
  const modalRef = useRef<HTMLDivElement>(null);
  const focusModal = () => modalRef.current?.focus();
  useEffect(focusModal, []);

  return (
    <>
      <div className="overlay" onClick={onClose} />
      <div
        ref={modalRef}
        className="modal library"
        role="dialog"
        aria-modal="true"
        aria-labelledby="library-title"
        tabIndex={-1}
        onKeyDown={(e) => {
          if (e.key !== 'Escape' || e.nativeEvent.isComposing) return;
          // 改名时按 Esc 只取消改名。
          if (renaming) {
            setRenaming(null);
            focusModal();
          } else {
            onClose();
          }
        }}
      >
        <div className="modal-head">
          <div style={{ flex: 1 }}>
            <div className="over">CARNET · 菜谱本</div>
            <h2 id="library-title" className="section-title">我的配队</h2>
          </div>
          <button type="button" className="icon-btn" aria-label="关闭" onClick={onClose}>
            <Icon name="close" />
          </button>
        </div>
        <div className="library-list">
          {teams.map((saved) => {
            const { team, plan, options } = saved.workspace;
            const isCurrent = saved.id === currentId;
            const rotation = plan.rotations[0]?.name;
            return (
              <div key={saved.id} className="card library-row">
                <div className="library-avatars">
                  {team.party.map((member, index) => {
                    const info = catalog?.characters.find((c) => c.key === member.character.id);
                    return <Avatar key={index} name={info?.name ?? member.character.id} characterKey={member.character.id} element={info?.element} size={40} />;
                  })}
                </div>
                <div className="library-info">
                  {renaming === saved.id ? (
                    <NameForm initial={saved.name} submitLabel="改名" onSubmit={(name) => { setRenaming(null); focusModal(); onRename(saved, name); }} />
                  ) : (
                    <div className="library-name">
                      <span>{saved.name}</span>
                      {isCurrent && <span className="badge badge-stale">{dirty ? '当前 · 有改动未保存' : '当前'}</span>}
                    </div>
                  )}
                  <div className="small muted">
                    {rotation && `${rotation} · `}
                    {saved.dps === null ? '还没模拟过' : `上次模拟 DPS ${formatNumber(saved.dps)}${options.damage_mode === 'sampled' ? '（随机）' : ''}`}
                    {` · ${formatTime(saved.savedAt)}`}
                  </div>
                </div>
                <div className="library-tools">
                  <button type="button" className="btn" disabled={isCurrent && !dirty} onClick={() => onLoad(saved)}>{isCurrent && dirty ? '恢复' : '载入'}</button>
                  <button type="button" className="icon-btn tip" data-tip="改名" aria-label={`给${saved.name}改名`} onClick={() => setRenaming(renaming === saved.id ? null : saved.id)}><Icon name="edit" size={16} /></button>
                  <button type="button" className="icon-btn tip" data-tip="复制分享链接" aria-label={`复制${saved.name}的分享链接`} onClick={() => onShare(saved)}><Icon name="copy" size={16} /></button>
                  <button type="button" className="icon-btn icon-btn-danger tip" data-tip="删除" aria-label={`删除${saved.name}`} onClick={() => onRemove(saved)}><Icon name="trash" size={16} /></button>
                </div>
              </div>
            );
          })}
          {!teams.length && (
            <div className="not-found">
              <Sticker mood="thinking" size={72} />
              <span>还没有保存的配队。配好队伍和手法后，点顶栏的「保存配队」。</span>
            </div>
          )}
        </div>
        <div className="modal-foot" role="status" style={note ? { color: note.error ? 'var(--danger)' : 'var(--ice-ink)' } : undefined}>
          {note?.text ?? '配队只存在这台设备的这个浏览器里，清除网站数据会一起删掉；重要的配队可以复制分享链接留一份。'}
        </div>
      </div>
    </>
  );
}

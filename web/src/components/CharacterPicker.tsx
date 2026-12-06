import { useMemo, useState } from 'react';
import { ELEMENT_COLORS, ELEMENT_NAMES } from '../model/labels';
import type { Catalog, CatalogCharacter, Element } from '../model/types';
import { Avatar, Icon, Sticker } from './ui';

interface Props {
  catalog: Catalog;
  taken: string[];
  title: string;
  onPick: (character: CatalogCharacter) => void;
  onClose: () => void;
}

const ELEMENT_ORDER = Object.keys(ELEMENT_NAMES) as Element[];

export function CharacterPicker({ catalog, taken, title, onPick, onClose }: Props) {
  const [query, setQuery] = useState('');
  const [element, setElement] = useState<Element | 'all'>('all');
  const list = useMemo(() => {
    const q = query.trim().toLowerCase();
    return catalog.characters.filter(
      (c) => (element === 'all' || c.element === element) && (!q || c.name.includes(q) || c.key.includes(q)),
    );
  }, [catalog, query, element]);

  return (
    <>
      <div className="overlay" onClick={onClose} />
      <div className="modal" role="dialog" aria-modal="true" aria-labelledby="picker-title" onKeyDown={(e) => e.key === 'Escape' && onClose()}>
        <div className="modal-head">
          <div style={{ flex: '1 1 200px' }}>
            <div className="over">CHOISIR · {title}</div>
            <h2 id="picker-title" className="section-title">选择角色</h2>
          </div>
          <label style={{ position: 'relative', flex: '1 1 240px', maxWidth: 320 }}>
            <span className="visually-hidden">搜索角色</span>
            <span style={{ position: 'absolute', left: 12, top: 11, color: 'var(--muted)' }}>
              <Icon name="search" size={17} />
            </span>
            <input className="input" style={{ paddingLeft: 38 }} placeholder="搜索名字或英文，如 skirk" value={query} onChange={(e) => setQuery(e.target.value)} autoFocus />
          </label>
          <button type="button" className="icon-btn" aria-label="关闭" onClick={onClose}>
            <Icon name="close" />
          </button>
        </div>
        <div className="filters" role="group" aria-label="按元素筛选">
          <button type="button" className="filter" aria-pressed={element === 'all'} onClick={() => setElement('all')}>
            <span className="dot" style={{ background: 'var(--gold)' }} />全部
          </button>
          {ELEMENT_ORDER.map((e) => (
            <button key={e} type="button" className="filter" aria-pressed={element === e} onClick={() => setElement(e)}>
              <span className="dot" style={{ background: ELEMENT_COLORS[e].solid }} />
              {ELEMENT_NAMES[e]}
            </button>
          ))}
        </div>
        <div className="roster">
          {list.map((c) => {
            const inTeam = taken.includes(c.key);
            return (
              <button key={c.key} type="button" disabled={inTeam} onClick={() => onPick(c)}>
                <Avatar name={c.name} characterKey={c.key} element={c.element} size={56} />
                <span style={{ fontSize: 14, fontWeight: 700 }}>{c.name}</span>
                <span className="small muted">{inTeam ? '已在队伍' : `${ELEMENT_NAMES[c.element]}元素`}</span>
              </button>
            );
          })}
          {!list.length && <div className="not-found"><Sticker mood="thinking" size={72} /><span>没有找到「{query}」。</span></div>}
        </div>
        <div className="modal-foot">只列出模拟器已经支持的 {catalog.characters.length} 名角色。选中后会带上一套通用配装，记得改成你自己的。</div>
      </div>
    </>
  );
}

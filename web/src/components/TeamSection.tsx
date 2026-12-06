import { formatNumber, formatPercent } from '../model/labels';
import type { Catalog, StatMap, Team, TeamMember } from '../model/types';
import { Avatar, GameIcon, Icon } from './ui';

export function setLabel(member: TeamMember, catalog: Catalog | null): string {
  const sets = Object.entries(member.artifacts?.sets ?? {});
  if (!sets.length) return '未选套装';
  const name = (key: string) => catalog?.artifact_sets.find((s) => s.key === key)?.name ?? key;
  return sets.map(([key, count]) => `${name(key)} · ${count} 件`).join(' + ');
}

export function weaponLabel(member: TeamMember, catalog: Catalog | null): string {
  if (!member.weapon) return '未装备武器';
  const name = catalog?.weapons.find((w) => w.key === member.weapon!.key)?.name ?? member.weapon.key;
  return `${name} · 精炼 ${member.weapon.refinement ?? 1}`;
}

function keyStats(panel: StatMap | undefined): string {
  if (!panel) return '面板计算中…';
  const parts = [`攻击 ${formatNumber(panel.attack)}`, `暴击 ${formatPercent(panel.crit_rate)}`, `暴伤 ${formatPercent(panel.crit_damage)}`];
  if (panel.hp > 30000) parts[0] = `生命 ${formatNumber(panel.hp)}`;
  return parts.join(' · ');
}

interface Props {
  team: Team;
  /** 开场在前台的角色下标（手法里第一个出手的角色）。 */
  lead: number;
  catalog: Catalog | null;
  panels: Record<string, StatMap>;
  onEdit: (index: number) => void;
  onAdd: () => void;
}

export function TeamSection({ team, lead, catalog, panels, onEdit, onAdd }: Props) {
  return (
    <section aria-labelledby="team-title">
      <div className="section-head">
        <div className="grow">
          <div className="over">ÉQUIPE · 第一步</div>
          <h2 id="team-title" className="section-title">队伍</h2>
        </div>
        <div className="small muted">点角色卡修改配装</div>
      </div>
      <div className="team-grid">
        {team.party.map((member, index) => {
          const info = catalog?.characters.find((c) => c.key === member.character.id);
          const talents = member.talents ?? { normal: 10, skill: 10, burst: 10 };
          return (
            <button key={`${member.character.id}-${index}`} type="button" className="card member" onClick={() => onEdit(index)}>
              <div className="member-head">
                <Avatar name={info?.name ?? member.character.id} characterKey={member.character.id} element={info?.element} />
                <div style={{ minWidth: 0 }}>
                  <div className="member-name">{info?.name ?? member.character.id}</div>
                  <div className="small muted">
                    {member.constellation ?? 0} 命 · {member.character.level ?? 90} 级 · 天赋 {talents.normal}/{talents.skill}/{talents.burst}
                  </div>
                </div>
              </div>
              <div className="member-gear">
                <div className="gear-line">
                  <span className="gear-icons">
                    <GameIcon kind="weapon" itemKey={member.weapon?.key} rarity={catalog?.weapons.find((w) => w.key === member.weapon?.key)?.rarity} size={22} />
                  </span>
                  <span>{weaponLabel(member, catalog)}</span>
                </div>
                <div className="gear-line">
                  <span className="gear-icons">
                    {Object.keys(member.artifacts?.sets ?? {}).map((key) => <GameIcon key={key} kind="set" itemKey={key} size={22} />)}
                  </span>
                  <span>{setLabel(member, catalog)}</span>
                </div>
              </div>
              <div className="member-stats">{keyStats(info ? panels[String(info.id)] : undefined)}</div>
              {lead === index && <div className="lead-badge">开场在前台</div>}
            </button>
          );
        })}
        {team.party.length < 4 && (
          <button type="button" className="add-member" onClick={onAdd} disabled={!catalog}>
            <Icon name="plus" size={22} />
            添加角色
          </button>
        )}
      </div>
    </section>
  );
}

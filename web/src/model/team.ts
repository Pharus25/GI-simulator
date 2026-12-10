import { firstActor, type Plan } from './rotation';
import type { Team } from './types';

/** 发给 Python 引擎的队伍：去掉只在网页里用的字段（引擎的配置校验不接受多余字段）。 */
export function engineTeam(team: Team): Team {
  return {
    ...team,
    party: team.party.map((member) => {
      if (!('artifact_drafts' in member) && !('substat_input' in member)) return member;
      const { artifact_drafts: _drafts, substat_input: _input, ...rest } = member;
      return rest;
    }),
  };
}

/** 开场在前台的角色：手法里第一个出手的角色，免得开场先切人白白浪费时间。手法里没有角色步骤时用第 1 位。 */
export function leadIndex(team: Team, plan: Plan): number {
  const actor = firstActor(plan);
  const index = actor === undefined ? -1 : team.party.findIndex((m) => m.character.id === actor);
  return index >= 0 ? index : 0;
}

/** 提交模拟的队伍：去掉网页专用字段，开场前台跟随手法里第一个出手的角色。 */
export function runTeam(team: Team, plan: Plan): Team {
  return { ...engineTeam(team), active_index: leadIndex(team, plan) };
}

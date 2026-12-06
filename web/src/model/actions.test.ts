import { describe, expect, it } from 'vitest';
import { acceptedParams, acceptsCollision, actionParam, pickableActions, withActionParam } from './actions';
import { actionLabel } from './labels';
import type { CatalogCharacter } from './types';

const yoimiya: CatalogCharacter = {
  key: 'yoimiya', id: 10000049, name: '宵宫', element: 'pyro', weapon: 'bow',
  actions: ['skill', 'burst', 'normal', 'charged_attack', 'dash', 'jump'],
  more_actions: ['aimed_shot'],
  action_params: { normal: ['travel'], normal_attack_1: ['travel'], charged_attack: ['hold', 'travel'], aimed_shot: ['travel'] },
  action_labels: { aimed_shot: '瞄准射击', aurous_blaze: '琉金火光·爆炸' },
};

describe('pickableActions', () => {
  it('offers the common actions and the character\'s other actions as blocks', () => {
    expect(pickableActions(yoimiya)).toEqual(['skill', 'burst', 'normal', 'charged_attack', 'dash', 'jump', 'aimed_shot']);
    expect(pickableActions(undefined)).toEqual([]);
  });

  it('lists the parameters a block accepts', () => {
    expect(acceptedParams('charged_attack[hold=1]', yoimiya)).toEqual(['hold', 'travel']);
    expect(acceptedParams('skill', yoimiya)).toEqual([]);
  });
});

describe('plunge collision toggle', () => {
  const sucrose: CatalogCharacter = { ...yoimiya, key: 'sucrose', actions: [...yoimiya.actions, 'low_plunge', 'high_plunge'],
    action_params: { low_plunge: ['collision'], high_plunge: ['collision'] } };

  it('reads, sets and clears one parameter, keeping the others', () => {
    expect(actionParam('low_plunge[collision=1]', 'collision')).toBe(1);
    expect(actionParam('low_plunge', 'collision')).toBeUndefined();
    expect(withActionParam('low_plunge', 'collision', 1)).toBe('low_plunge[collision=1]');
    expect(withActionParam('low_plunge[short=1]', 'collision', 1)).toBe('low_plunge[short=1,collision=1]');
    expect(withActionParam('low_plunge[short=1,collision=1]', 'collision', undefined)).toBe('low_plunge[short=1]');
    expect(withActionParam('low_plunge[collision=1]', 'collision', undefined)).toBe('low_plunge');
  });

  it('is offered only on plunges that declare it', () => {
    expect(acceptsCollision('high_plunge[collision=1]', sucrose)).toBe(true);
    expect(acceptsCollision('normal', sucrose)).toBe(false);
    expect(acceptsCollision('low_plunge', yoimiya)).toBe(false);
  });

  it('labels the block instead of showing the raw parameter', () => {
    expect(actionLabel('low_plunge[collision=1]')).toEqual({ label: '低空下落', tone: 'plain', detail: '·撞敌' });
    expect(actionLabel('low_plunge[short=1,collision=1]').detail).toBe('·撞敌[short=1]');
    expect(actionLabel('low_plunge[short=1]').detail).toBe('[short=1]');
  });
});

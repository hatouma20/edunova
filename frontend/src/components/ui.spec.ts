import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { subjectStyle } from '../lib/subjects'
import UserAvatar from './UserAvatar.vue'
import ProgressBar from './ProgressBar.vue'

describe('ProgressBar', () => {
  const bar = (value: number, max: number) => mount(ProgressBar, { props: { value, max, label: 'Cours' } })

  it('expose la progression aux lecteurs d\'écran', () => {
    const attrs = bar(1, 4).get('[role="progressbar"]').attributes()
    expect(attrs['aria-valuenow']).toBe('1')
    expect(attrs['aria-valuemax']).toBe('4')
    expect(attrs['aria-label']).toBe('Cours')
  })

  it('remplit la barre au prorata, plafonnée à 100 %', () => {
    expect(bar(1, 4).get('[role="progressbar"] > div').attributes('style')).toContain('width: 25%')
    expect(bar(9, 4).get('[role="progressbar"] > div').attributes('style')).toContain('width: 100%')
  })

  it('reste vide quand il n\'y a rien à faire', () => {
    expect(bar(0, 0).get('[role="progressbar"] > div').attributes('style')).toContain('width: 0%')
  })

  it('passe au vert quand tout est terminé', () => {
    expect(bar(4, 4).get('[role="progressbar"] > div').classes()).toContain('bg-emerald-500')
    expect(bar(3, 4).get('[role="progressbar"] > div').classes()).toContain('bg-brand-600')
  })
})

describe('UserAvatar', () => {
  it('affiche les initiales sans photo', () => {
    expect(mount(UserAvatar, { props: { name: 'sami ben ali' } }).text()).toBe('SB')
  })

  it('garde la même couleur pour le même nom', () => {
    const color = (name: string) => mount(UserAvatar, { props: { name } }).classes().join(' ')
    expect(color('Sami Ben Ali')).toBe(color('Sami Ben Ali'))
  })

  it('affiche la photo quand elle existe', () => {
    const wrapper = mount(UserAvatar, { props: { name: 'Sami', src: '/photo.jpg' } })
    expect(wrapper.get('img').attributes('src')).toBe('/photo.jpg')
  })

  it('gère les noms arabes', () => {
    expect(mount(UserAvatar, { props: { name: 'محمد علي' } }).text()).toHaveLength(2)
  })
})

describe('subjectStyle', () => {
  it('donne une couleur et une icône à chaque matière du référentiel', () => {
    const codes = ['arabic', 'french', 'english', 'math', 'physics', 'life_sciences', 'computer_science', 'technology', 'history_geography', 'islamic_education', 'civic_education', 'philosophy', 'economics', 'management', 'german', 'italian', 'spanish', 'science_awakening']
    for (const code of codes) expect(subjectStyle(code).icon, code).not.toBe('book')
  })

  it('retombe sur un style neutre pour une matière inconnue', () => {
    expect(subjectStyle('inconnue').icon).toBe('book')
  })
})

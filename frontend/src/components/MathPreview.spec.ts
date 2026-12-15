import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createAppI18n } from '../i18n'
import MathPreview from './MathPreview.vue'

const show = (text: string) =>
  mount(MathPreview, { props: { text }, global: { plugins: [createAppI18n('fr')] } })

describe('MathPreview', () => {
  it('isole un calcul pour qu\'il se lise de gauche à droite', () => {
    const wrapper = show('احسب 4 - 1')
    expect(wrapper.text()).toContain('⁦4 - 1⁩')
    expect(wrapper.text()).toContain('Aperçu')
  })

  it('accepte un autre libellé', () => {
    const wrapper = mount(MathPreview, {
      props: { text: 'احسب 4 - 1', label: 'Votre réponse' },
      global: { plugins: [createAppI18n('fr')] },
    })
    expect(wrapper.text()).toContain('Votre réponse')
    expect(wrapper.text()).not.toContain('Aperçu')
  })

  it('n\'affiche rien sans calcul', () => {
    expect(show('نص بلا حساب').find('p').exists()).toBe(false)
    expect(show('').find('p').exists()).toBe(false)
  })
})

import { mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it } from 'vitest'
import { createAppI18n } from '../i18n'
import LanguageSwitcher from './LanguageSwitcher.vue'

describe('LanguageSwitcher', () => {
  beforeEach(() => localStorage.clear())

  it('switches the language, updates the document and remembers the choice', async () => {
    const i18n = createAppI18n('fr')
    const wrapper = mount(LanguageSwitcher, { global: { plugins: [i18n] } })

    await wrapper.get('button[lang="en"]').trigger('click')

    expect(i18n.global.locale.value).toBe('en')
    expect(document.documentElement.lang).toBe('en')
    expect(localStorage.getItem('edunova.locale')).toBe('en')
    expect(wrapper.get('button[lang="en"]').attributes('aria-pressed')).toBe('true')
  })
})

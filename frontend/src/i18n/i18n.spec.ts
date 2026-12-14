import { describe, expect, it } from 'vitest'
import ar from './ar.json'
import en from './en.json'
import fr from './fr.json'
import { applyLocale, detectLocale } from './index'

function keys(tree: object, prefix = ''): string[] {
  return Object.entries(tree).flatMap(([key, value]) =>
    typeof value === 'object' ? keys(value, `${prefix}${key}.`) : [`${prefix}${key}`],
  )
}

describe('translations', () => {
  it.each([
    ['English', en],
    ['Arabic', ar],
  ])('defines in %s exactly the same keys as in French', (_, messages) => {
    expect(keys(messages).sort()).toEqual(keys(fr).sort())
  })
})

describe('detectLocale', () => {
  it('prefers the saved choice over the browser language', () => {
    expect(detectLocale('en', 'fr-FR')).toBe('en')
  })

  it('recognises a Tunisian Arabic browser', () => {
    expect(detectLocale(null, 'ar-TN')).toBe('ar')
  })

  it('falls back to French for unsupported values', () => {
    expect(detectLocale('de', 'es-ES')).toBe('fr')
  })
})

describe('applyLocale', () => {
  it('writes Arabic right to left and the others left to right', () => {
    applyLocale('ar')
    expect([document.documentElement.lang, document.documentElement.dir]).toEqual(['ar', 'rtl'])

    applyLocale('fr')
    expect([document.documentElement.lang, document.documentElement.dir]).toEqual(['fr', 'ltr'])
  })
})

import { describe, expect, it } from 'vitest'
import en from './en.json'
import fr from './fr.json'
import { detectLocale } from './index'

function keys(tree: object, prefix = ''): string[] {
  return Object.entries(tree).flatMap(([key, value]) =>
    typeof value === 'object' ? keys(value, `${prefix}${key}.`) : [`${prefix}${key}`],
  )
}

describe('translations', () => {
  it('defines exactly the same keys in French and English', () => {
    expect(keys(en).sort()).toEqual(keys(fr).sort())
  })
})

describe('detectLocale', () => {
  it('prefers the saved choice over the browser language', () => {
    expect(detectLocale('en', 'fr-FR')).toBe('en')
  })

  it('uses the browser language when nothing is saved', () => {
    expect(detectLocale(null, 'en-GB')).toBe('en')
  })

  it('falls back to French for unsupported values', () => {
    expect(detectLocale('de', 'es-ES')).toBe('fr')
  })
})

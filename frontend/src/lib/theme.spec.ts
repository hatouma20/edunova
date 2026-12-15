import { beforeEach, describe, expect, it } from 'vitest'
import { applyTheme, detectTheme, initTheme, useTheme } from './theme'

describe('theme', () => {
  beforeEach(() => {
    localStorage.clear()
    document.documentElement.classList.remove('dark')
  })

  it('prefers the saved choice, then the system preference', () => {
    expect(detectTheme('dark', false)).toBe('dark')
    expect(detectTheme('light', true)).toBe('light')
    expect(detectTheme(null, true)).toBe('dark')
    expect(detectTheme('blue', false)).toBe('light')
  })

  it('writes the dark class on the page', () => {
    applyTheme('dark')
    expect(document.documentElement.classList.contains('dark')).toBe(true)
    applyTheme('light')
    expect(document.documentElement.classList.contains('dark')).toBe(false)
  })

  it('remembers the choice made with the switch', () => {
    initTheme()
    const { theme, toggle } = useTheme()
    expect(theme.value).toBe('light')

    toggle()

    expect(theme.value).toBe('dark')
    expect(localStorage.getItem('edunova-theme')).toBe('dark')
    expect(document.documentElement.classList.contains('dark')).toBe(true)
  })
})

import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fakeApi, session, settle, visit } from '../test-utils'
import { makeDeck, makeQuestion, solve, type Level } from './games/games'

/** Suite pseudo-aléatoire reproductible. */
function seeded(seed: number) {
  return () => {
    seed = (seed * 16807) % 2147483647
    return seed / 2147483647
  }
}

beforeEach(() => localStorage.clear())

describe('game content', () => {
  it.each<Level>(['easy', 'medium', 'hard'])('asks %s questions with whole, positive answers', (level) => {
    const random = seeded(7)
    for (let i = 0; i < 300; i++) {
      const question = makeQuestion(level, random)
      expect(question.answer).toBe(solve(question.text))
      expect(Number.isInteger(question.answer) && question.answer >= 0).toBe(true)
    }
  })

  it('deals six calculations, each with its own result', () => {
    for (let seed = 1; seed < 50; seed++) {
      const deck = makeDeck(seeded(seed))
      const results = deck.filter((card) => card.kind === 'result').map((card) => card.value)
      expect(deck).toHaveLength(12)
      expect(new Set(results).size).toBe(6)
      for (const card of deck.filter((c) => c.kind === 'calculation')) {
        expect(solve(card.text)).toBe(card.value)
      }
    }
  })
})

async function openGames() {
  fakeApi({ 'GET /auth/me': session('student') })
  return (await visit('/games')).wrapper
}

describe('games page', () => {
  it('scores ten mental calculations and keeps the best result', async () => {
    const wrapper = await openGames()
    await wrapper.get('[data-test="start-easy"]').trigger('click')
    // En arabe, « 1 / 10 » sans isolation s'afficherait « 10 / 1 ».
    expect(wrapper.get('[data-test="round"]').attributes('dir')).toBe('ltr')
    expect(wrapper.get('[data-test="answer-form"] button').text()).toBe('Check')

    for (let i = 0; i < 10; i++) {
      const text = wrapper.get('[data-test="question"]').text()
      // Une erreur au premier calcul, les neuf autres justes.
      await wrapper.get('input[name="answer"]').setValue(String(solve(text) + (i === 0 ? 1 : 0)))
      await wrapper.get('[data-test="answer-form"]').trigger('submit')
    }
    await settle()

    expect(wrapper.text()).toContain('9 out of 10')
    expect(localStorage.getItem('edunova.best.easy')).toBe('9')
    expect(wrapper.text()).toContain('Best: 9/10')
  })

  it('keeps the cursor in the answer field from one calculation to the next', async () => {
    const wrapper = await openGames()
    const focus = vi.spyOn(HTMLInputElement.prototype, 'focus')
    await wrapper.get('[data-test="start-easy"]').trigger('click')
    await settle()
    expect(focus).toHaveBeenCalledTimes(1)

    await wrapper.get('input[name="answer"]').setValue('1')
    await wrapper.get('[data-test="answer-form"]').trigger('submit')
    await settle()
    expect(focus).toHaveBeenCalledTimes(2)
    focus.mockRestore()
  })

  it('keeps matching pairs face up until the board is complete', async () => {
    const wrapper = await openGames()
    await wrapper.get('[data-test="start-pairs"]').trigger('click')
    const card = (i: number) => wrapper.findAll('[data-test="card"]')[i]
    const faces: string[] = []
    for (let i = 0; i < 12; i++) {
      await card(i).trigger('click') // retourner la suivante cache la paire ratée précédente
      faces[i] = card(i).text()
    }
    expect(faces).not.toContain('?')
    expect(wrapper.findAll('[data-test="card"]').filter((c) => c.text() === '?').length).toBeGreaterThan(0)

    for (let i = 0; i < 12; i++) {
      if (!/[+−×÷]/.test(faces[i])) continue
      await card(i).trigger('click')
      await card(faces.indexOf(String(solve(faces[i])))).trigger('click')
    }

    expect(wrapper.findAll('[data-test="card"]').map((c) => c.text())).toEqual(faces)
    expect(wrapper.get('[role="status"]').text()).toMatch(/Board completed in \d+ moves/)
  })
})

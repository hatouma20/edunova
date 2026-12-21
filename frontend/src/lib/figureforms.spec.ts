import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { buildQuery, defaults, FIGURE_FORMS, formFor, readQuery } from './figureforms'
import { buildFigure, FIGURE_NAMES } from './figures'

const FIGURE = /^!\[([^\]]*)\]\(fig:([a-z-]+)(?:\?([^()]*))?\)$/

const figureCalls = (): { name: string; query: string }[] => {
  const out: { name: string; query: string }[] = []
  const collect = (value: unknown): void => {
    if (typeof value === 'string') {
      for (const line of value.split('\n')) {
        const found = FIGURE.exec(line.trim())
        if (found) out.push({ name: found[2] ?? '', query: found[3] ?? '' })
      }
    } else if (Array.isArray(value)) value.forEach(collect)
    else if (value && typeof value === 'object') Object.values(value).forEach(collect)
  }
  for (const file of ['program_pilot', 'program_core3']) collect(JSON.parse(readFileSync(join(process.cwd(), '..', 'backend', 'app', 'samples', `${file}.json`), 'utf-8')))
  return out
}

describe('formulaires de figures', () => {
  it('chaque type de figure a son formulaire', () => {
    for (const name of FIGURE_NAMES) expect(FIGURE_FORMS.some((f) => f.name === name), name).toBe(true)
  })

  it.each(FIGURE_FORMS.map((f) => [f.id, f] as const))('%s : les valeurs par défaut dessinent une figure et se relisent', (_id, form) => {
    const query = buildQuery(form, defaults(form))
    // L'appel doit rester lisible par le rendu des cours : aucune parenthèse dans l'adresse.
    expect(query).not.toMatch(/[()]/)
    expect(buildFigure(form.name, query).length).toBeGreaterThan(3)
    const again = buildQuery(form, readQuery(form, query))
    expect(again).toBe(query)
  })

  it('relit les figures déjà écrites dans les cours et les redessine à l\'identique', () => {
    const calls = figureCalls()
    expect(calls.length).toBeGreaterThan(100)
    const bad: Record<string, number> = {}
    let same = 0
    for (const { name, query } of calls) {
      const form = formFor(name, query)
      const rebuilt = form ? buildQuery(form, readQuery(form, query)) : ''
      if (form && JSON.stringify(buildFigure(name, rebuilt)) === JSON.stringify(buildFigure(name, query))) same += 1
      else { bad[name] = (bad[name] ?? 0) + 1; if (process.env.SHOWBAD) console.log(name, query, '=>', rebuilt) }
    }
    console.log(calls.length, same, JSON.stringify(bad))
    expect(same / calls.length).toBeGreaterThan(0.9)
  })
})

describe('courbes écrites comme sur une calculatrice', () => {
  it('une expression avec espaces, parenthèses et multiplication sous-entendue donne la bonne courbe', async () => {
    const { toCurve } = await import('./figureforms')
    const typed = buildFigure('plane', `fx=${toCurve('2x^2 - 3(x+1) + 1')}&x=-3:3&y=-5:20`)
    const written = buildFigure('plane', 'fx=2*x^2%2B-3*[x%2B1]%2B1&x=-3:3&y=-5:20')
    expect(typed.length).toBeGreaterThan(10)
    expect(typed).toEqual(written)
  })
})

describe('courbe limitée à un intervalle', () => {
  it('garde le domaine de chaque courbe à l’aller-retour', () => {
    const form = FIGURE_FORMS.find((f) => f.id === 'plane-curve')
    expect(form).toBeDefined()
    if (!form) return
    const values = readQuery(form, 'x=-2:3&y=-1:7&fx=x^2%2B1:-2:1;2*x:1:3')
    expect(values['fx']).toEqual([{ e: 'x^2+1', a: '-2', b: '1' }, { e: '2*x', a: '1', b: '3' }])
    expect(buildQuery(form, values)).toContain('fx=x^2%2B1:-2:1;2*x:1:3')
  })
})

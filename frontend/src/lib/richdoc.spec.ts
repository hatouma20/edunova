import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { fromRuns, parseBlocks, serializeBlocks, toRuns } from './richdoc'
import { parseInline, parseRich } from './richtext'

const strings = (): string[] => {
  const out: string[] = []
  const collect = (value: unknown): void => {
    if (typeof value === 'string') out.push(value)
    else if (Array.isArray(value)) value.forEach(collect)
    else if (value && typeof value === 'object') Object.values(value).forEach(collect)
  }
  for (const file of ['program_pilot', 'program_core3']) collect(JSON.parse(readFileSync(join(process.cwd(), '..', 'backend', 'app', 'samples', `${file}.json`), 'utf-8')))
  return out
}

describe('document de l\'éditeur visuel', () => {
  it('lit et réécrit un cours sans rien changer à son affichage', () => {
    const all = strings().filter((text) => text.trim() !== '' && text.trim() !== '>')
    expect(all.length).toBeGreaterThan(1000)
    for (const text of all) expect(parseRich(serializeBlocks(parseBlocks(text)))).toEqual(parseRich(text))
  }, 60_000)

  it('les tronçons de texte se réécrivent à l\'identique à l\'écran', () => {
    let lines = 0
    for (const text of strings()) {
      for (const line of text.split('\n')) {
        lines += 1
        expect(parseInline(fromRuns(toRuns(line)))).toEqual(parseInline(line))
      }
    }
    expect(lines).toBeGreaterThan(5000)
  }, 60_000)

  it('range les éléments : titres, listes, tableau, encadré, formule, figure', () => {
    const blocks = parseBlocks('## Titre\n\nUn **mot** et $x^2$.\n\n- a\n- b\n\n1. un\n2. deux\n\n| x | y |\n| 1 | 2 |\n\n> **Théorème** : ...\n\n$$a^2+b^2=c^2$$\n\n![Triangle](fig:triangle?p=A,B,C)')
    expect(blocks.map((b) => b.kind)).toEqual(['h', 'p', 'ul', 'ol', 'table', 'callout', 'equation', 'fig'])
    expect(serializeBlocks(blocks)).toContain('![Triangle](fig:triangle?p=A,B,C)')
  })

  it('met en gras sans que les espaces de bord cassent le balisage', () => {
    expect(fromRuns([{ text: 'a ' }, { text: ' mot ', bold: true }, { text: 'b' }])).toBe('a  **mot** b')
    expect(fromRuns([{ text: '3*4' }])).toBe('3\\*4')
    expect(fromRuns([{ text: 'x^2', math: true }, { text: ' ok' }])).toBe('$x^2$ ok')
  })
})

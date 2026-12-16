import { describe, expect, it } from 'vitest'
import { buildFigure, FIGURE_NAMES, isFigure } from './figures'
import { parseRich } from './richtext'

const labels = (name: string, query = ''): string[] =>
  buildFigure(name, query).flatMap((shape) => (shape.t === 'text' ? [shape.text] : []))

describe('figures de géométrie', () => {
  it('dessine chaque figure connue, sans valeur absurde', () => {
    for (const name of FIGURE_NAMES) {
      const query = name === 'barchart' ? 'v=3,5,2&l=a,b,c' : ''
      const shapes = buildFigure(name, query)
      expect(shapes.length, name).toBeGreaterThan(0)
      for (const shape of shapes) {
        const numbers = shape.t === 'line' ? [...shape.a, ...shape.b] : shape.t === 'circle' ? [...shape.c, shape.r] : shape.t === 'text' ? shape.at : shape.t === 'poly' ? shape.pts.flat() : []
        expect(numbers.every(Number.isFinite), name).toBe(true)
      }
    }
  })

  it('place les noms de sommets et les longueurs demandés', () => {
    const found = labels('triangle', 'p=E,F,G&ab=5 cm&bc=7 cm')
    expect(found).toEqual(expect.arrayContaining(['E', 'F', 'G', '5 cm', '7 cm']))
    expect(labels('thales', 'p=A,B,C,M,N&am=2&mb=3&mn=4&bc=10')).toEqual(expect.arrayContaining(['M', 'N', '2', '3', '4', '10']))
    expect(labels('angle', 'deg=65')).toContain('65°')
  })

  it('met en évidence les angles demandés et les points de la droite graduée', () => {
    expect(buildFigure('parallels', 'hl=3,6').filter((s) => s.t === 'text' && s.bold)).toHaveLength(2)
    expect(labels('numberline', 'from=-4&to=4&pts=-3:A,2:B')).toEqual(expect.arrayContaining(['A', 'B', '−4', '0', '4']))
  })

  it('ignore un nom inconnu et un diagramme sans valeur', () => {
    expect(isFigure('triangle')).toBe(true)
    expect(buildFigure('inconnue', '')).toEqual([])
    expect(buildFigure('barchart', 'v=')).toEqual([])
  })

  it("reconnaît l'appel d'une figure dans une leçon, et laisse un nom inconnu en texte", () => {
    const [fig, text] = parseRich('![Triangle ABC](fig:triangle?p=A,B,C&ab=5)\n\n![x](fig:nimporte)')
    expect(fig).toEqual({ kind: 'fig', name: 'triangle', query: 'p=A,B,C&ab=5', alt: 'Triangle ABC' })
    expect(text?.kind).toBe('p')
  })
})

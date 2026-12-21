import { describe, expect, it } from 'vitest'
import { buildFigure, FIGURE_NAMES, isFigure } from './figures'
import { parseRich } from './richtext'

const labels = (name: string, query = ''): string[] =>
  buildFigure(name, query).flatMap((shape) => (shape.t === 'text' ? [shape.text] : []))

describe('figures de géométrie', () => {
  it('dessine chaque figure connue, sans valeur absurde', () => {
    for (const name of FIGURE_NAMES) {
      const queries: Record<string, string> = {
        barchart: 'v=3,5,2&l=a,b,c', tree: 'a=R:2/5,N:3/5&b=R:1/3,N:2/3|R:4/9,N:5/9', histogram: 'e=0,10,20,40&v=3,5,2', boxplot: 'v=2,4,5,8,10',
        pie: 'v=3,1&l=a,b', plane: 'pts=A:1:2,B:3:1&seg=A-B&vec=A>B&f=quad:1:0:-2&line=1:1',
      }
      const query = queries[name] ?? ''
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

  it('colore les intervalles de la droite graduée avec des bornes ouvertes ou fermées', () => {
    const wide = (query: string) => buildFigure('numberline', query).filter((s) => s.t === 'line' && s.w === 6)
    expect(wide('from=-3&to=7&iv=-inf:4:oc')).toHaveLength(1)
    const dots = (query: string) => buildFigure('numberline', query).filter((s) => s.t === 'circle')
    expect(dots('from=-3&to=7&iv=-inf:3:oo').map((s) => s.t === 'circle' && s.fill)).toEqual(['#fff'])
    expect(dots('from=-3&to=7&iv=-1:4:co').map((s) => s.t === 'circle' && s.fill)).toEqual(['#c2410c', '#fff'])
    expect(wide('from=-3&to=7&iv=8:9:cc')).toHaveLength(0)
    expect(wide('from=-3&to=7&iv=5:2:cc')).toHaveLength(0)
  })

  it('trace une courbe par morceaux, un escalier et des points pleins ou vides', () => {
    const paths = (query: string) => buildFigure('plane', query).filter((s) => s.t === 'path')
    expect(paths('x=-2:3&y=-1:7&fx=x^2%2B1:-2:1;2*x:1:3')).toHaveLength(2)
    expect(paths('x=-2:3&y=-1:7&fx=x^2:5:9')).toHaveLength(0)
    const lines = buildFigure('plane', 'x=0:4&y=0:4&path=1:0;1:2;2:2').filter((s) => s.t === 'line' && s.w === 1.6)
    expect(lines).toHaveLength(2)
    const bold = buildFigure('plane', 'x=0:4&y=0:4&hl=1:0;3:0').filter((s) => s.t === 'line' && s.w === 5)
    expect(bold).toHaveLength(1)
    const dots = buildFigure('plane', 'x=0:4&y=0:4&dot=1:1&open=2:2').filter((s) => s.t === 'circle')
    expect(dots.map((s) => s.t === 'circle' && s.fill)).toEqual(['#334155', '#fff'])
  })

  it('trace les axes de symétrie par-dessus le polygone coloré', () => {
    const shapes = buildFigure('plane', 'bare=1&eq=1&x=-1:5&y=-1:5&pts=A:0:0,B:4:0,C:4:4,D:0:4&poly=A-B-C-D&asym=v:2,h:2')
    const polygon = shapes.findIndex((s) => s.t === 'poly')
    const dashed = shapes.map((s, i) => (s.t === 'line' && s.dash ? i : -1)).filter((i) => i >= 0)
    expect(dashed).toHaveLength(2)
    expect(dashed.every((i) => i > polygon)).toBe(true)
  })

  it('trace le repère avec ses points, ses vecteurs et ses courbes', () => {
    const found = labels('plane', 'x=-2:6&y=-2:5&pts=A:1:2,B:4:3&seg=A-B&vec=A>B&axes=Re,Im')
    expect(found).toEqual(expect.arrayContaining(['A', 'B', 'Re', 'Im', 'O']))
    const shapes = buildFigure('plane', 'f=quad:1:0:-2&x=-3:3&y=-3:6')
    expect(shapes.some((shape) => shape.t === 'path')).toBe(true)
    expect(buildFigure('plane', 'f=alert:1').some((shape) => shape.t === 'path')).toBe(false)
  })

  it('trace une expression saisie sans jamais exécuter de code', () => {
    const paths = (query: string) => buildFigure('plane', query).filter((shape) => shape.t === 'path')
    expect(paths('x=-2:4&y=-2:8&fx=x^2/[x+3]+exp[-x]')).toHaveLength(1)
    expect(paths('x=-2:4&y=-2:8&fx=alert[1]')).toHaveLength(0)
    // Une construction « bare » n'a ni grille, ni axes, ni graduations.
    expect(labels('plane', 'bare=1&x=0:4&y=0:4&pts=A:1:1')).toEqual(['A'])
    // -x^2 est l'opposé de x^2 : la parabole est tournée vers le bas.
    const down = buildFigure('plane', 'x=-2:2&y=-5:1&fx=-x^2').find((shape) => shape.t === 'path')
    expect(down && down.t === 'path' && down.d.startsWith('M')).toBe(true)
    expect(paths('x=-3:3&y=-1:5&fx=x^2&dom=-1:1')).toHaveLength(1)
    // Sans restriction, la courbe est tracée des deux côtés de l'axe des ordonnées.
    const both = paths('x=-3:3&y=-1:10&fx=x^2')[0]
    expect(both && both.t === 'path' && /M 4\d\.\d/.test(both.d)).toBe(true)
    expect(paths('x=-2:4&y=-2:8&fx=constructor.constructor')).toHaveLength(0)
    expect(paths('x=-2:4&y=-2:8&fx=2*[x+1')).toHaveLength(0)
    const shapes = buildFigure('plane', 'x=0:4&y=0:4&asym=v:2,h:1,s:1:0&fill=0:0;2:0;2:2')
    expect(shapes.filter((shape) => shape.t === 'line' && shape.dash)).toHaveLength(3)
    expect(shapes.some((shape) => shape.t === 'poly' && shape.fill?.startsWith('rgba'))).toBe(true)
  })

  it("construit l'arbre de probabilités avec ses branches et ses issues", () => {
    expect(labels('tree', 'a=R:2/5,N:3/5&b=R:1/3,N:2/3|R:4/9,N:5/9&res=2/15,4/15,12/45,1/3')).toEqual(
      expect.arrayContaining(['2/5', '3/5', '1/3', '4/9', 'RR : 2/15', 'NN : 1/3']),
    )
    expect(buildFigure('tree', '')).toEqual([])
  })

  it("dessine l'histogramme, la boîte à moustaches, le diagramme de Venn et le secteur", () => {
    expect(labels('histogram', 'e=400,600,800,1000,1400&v=10,20,15,5&mean=770')).toEqual(expect.arrayContaining(['10', '20', '15', '5', 'x̄ = 770', '1400']))
    expect(labels('histogram', 'e=0,10,30&v=4,6')).toContain('effectif ÷ amplitude')
    expect(buildFigure('histogram', 'e=0,10&v=1,2')).toEqual([])
    expect(labels('boxplot', 'v=2,4,5,8,10')).toEqual(expect.arrayContaining(['min = 2', 'Me = 5', 'max = 10']))
    expect(buildFigure('boxplot', 'v=5,4,3,2,1')).toEqual([])
    expect(labels('venn', 'a=F&b=G&na=8&nab=5&nb=7&nout=10')).toEqual(expect.arrayContaining(['F', 'G', '8', '5', '7', '10']))
    expect(labels('pie', 'v=1,1&l=a,b')).toEqual(expect.arrayContaining(['50 %', 'a', 'b']))
    expect(buildFigure('pie', 'v=3,2&l=a,b&col=red,gray').some((shape) => shape.t === 'path' && shape.fill === '#cbd5e1')).toBe(true)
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

describe('solides', () => {
  it('dessine chaque solide avec ses mesures et ses arêtes cachées en pointillés', () => {
    const kinds: Record<string, string> = {
      cylinder: 'k=cylinder&r=5 m&h=12 m', cone: 'k=cone&r=3 m&h=4 m&l=5 m', sphere: 'k=sphere&r=6 cm',
      cuboid: 'k=cuboid&a=6&b=4&c=3', cube: 'k=cube&a=5', pyramid: 'k=pyramid&a=6&h=4&l=5',
    }
    for (const [kind, query] of Object.entries(kinds)) {
      const shapes = buildFigure('solid', query)
      expect(shapes.length, kind).toBeGreaterThan(3)
      expect(shapes.some((s) => (s.t === 'path' || s.t === 'line') && s.dash), kind).toBe(true)
    }
    expect(labels('solid', kinds['cylinder'])).toEqual(expect.arrayContaining(['5 m', '12 m']))
    expect(labels('solid', kinds['cone'])).toEqual(expect.arrayContaining(['3 m', '4 m', '5 m']))
    expect(labels('solid', 'k=cube&a=5')).toEqual(['5', '5', '5'])
  })
})

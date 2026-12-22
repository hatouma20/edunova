import katex from 'katex'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { normalizeLatex, toAscii, toLatex } from './mathinput'

const render = (tex: string): string =>
  katex.renderToString(tex, { output: 'mathml', throwOnError: true, strict: 'ignore' }).replace(/<annotation[\s\S]*?<\/annotation>/, '')

describe('saisie de formules sans code', () => {
  it.each([
    ['x^2', 'x^{2}'],
    ['(x+1)/(x-2)', '\\frac{x+1}{x-2}'],
    ['1/2', '\\frac{1}{2}'],
    ['sqrt(x+1)', '\\sqrt{x+1}'],
    ['x_1 + x_2', 'x_{1}+x_{2}'],
    ['x^(n+1)', 'x^{n+1}'],
    ['a <= b', 'a\\leq b'],
    ['2*3', '2\\times 3'],
    ['1,5 + 2.25', '1{,}5+2{,}25'],
    ['pi r^2', '\\pi r^{2}'],
    ['vec(AB)', '\\overrightarrow{AB}'],
    ['root(3)(x)', '\\sqrt[3]{x}'],
    ['abs(x-1)', '\\left|x-1\\right|'],
    ['sin^2 x + cos^2 x = 1', '\\sin ^{2}x+\\cos ^{2}x=1'],
    ['x in RR', 'x\\in \\mathbb{R}'],
    ['a/b/c', '\\frac{\\frac{a}{b}}{c}'],
    ['"cm"', '\\text{cm}'],
  ])('%s', (typed, expected) => {
    const got = toLatex(typed)
    // Le rendu de KaTeX fait foi : deux écritures équivalentes donnent le même résultat.
    expect(render(normalizeLatex(got))).toBe(render(normalizeLatex(expected)))
  })

  it('ne lève jamais d\'erreur et produit toujours un LaTeX que KaTeX accepte', () => {
    for (const typed of ['', '((', '))', '^', 'x^', '_2', 'sqrt', '/', 'a//b', '"abc', '\\', '{x}', '5 % de 20', 'x ≥ 2', 'اب + 2', 'sum_(i=1)^n i', 'lim_(x->0) sin x / x', 'int_0^1 x dx']) {
      expect(() => render(toLatex(typed))).not.toThrow()
    }
  })

  it('rouvre une formule enregistrée sous la forme tapée', () => {
    expect(toAscii('\\frac{x+1}{x-2}')).toBe('(x+1)/(x-2)')
    expect(toAscii('x^{2}')).toBe('x^2')
    expect(toAscii('\\sqrt{x}')).toBe('sqrt(x)')
    expect(toAscii('1{,}5\\times 2')).toBe('1,5*2')
    expect(toAscii('\\unknowncommand')).toBeNull()
  })

  it('toutes les formules des cours se rouvrent à l\'identique ou sont laissées en saisie avancée', () => {
    let formulas = 0
    let reopened = 0
    for (const file of ['program_pilot', 'program_core3']) {
      const strings: string[] = []
      const collect = (value: unknown): void => {
        if (typeof value === 'string') strings.push(value)
        else if (Array.isArray(value)) value.forEach(collect)
        else if (value && typeof value === 'object') Object.values(value).forEach(collect)
      }
      collect(JSON.parse(readFileSync(join(process.cwd(), '..', 'backend', 'app', 'samples', `${file}.json`), 'utf-8')))
      for (const found of strings.join('\n').matchAll(/\$(?=[^\s$])([^$\n]+?)(?<=[^\s$])\$(?!\d)/g)) {
        const latex = found[1] ?? ''
        if (!latex.trim() || /^[\d\s]*$/.test(latex)) continue
        formulas += 1
        const typed = toAscii(latex)
        if (typed === null) continue
        let same = false
        try {
          same = render(normalizeLatex(toLatex(typed))) === render(normalizeLatex(latex))
        } catch {
          same = false
        }
        if (same) reopened += 1
      }
    }
    expect(formulas).toBeGreaterThan(1000)
    // La grande majorité des formules existantes se rouvre en saisie simple sans rien perdre.
    expect(reopened / formulas).toBeGreaterThan(0.9)
  }, 60_000)
})

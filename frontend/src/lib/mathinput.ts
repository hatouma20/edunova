/**
 * Saisie d'une formule « comme sur une calculatrice » : l'enseignant tape `(x+1)/(x-2)`, `x^2`, `sqrt(x)`,
 * `<=` ou `pi`, et la formule est traduite en LaTeX pour KaTeX. Aucune barre oblique inverse, aucun dollar
 * n'apparaît à l'écran. `toAscii` fait le chemin inverse pour rouvrir une formule déjà enregistrée.
 */

type Tok = { k: 'num' | 'word' | 'op' | 'text' | 'sp'; v: string }

const GREEK = ['alpha', 'beta', 'gamma', 'delta', 'epsilon', 'varepsilon', 'zeta', 'eta', 'theta', 'iota', 'kappa', 'lambda', 'mu', 'nu', 'xi', 'rho', 'sigma', 'tau', 'phi', 'varphi', 'chi', 'psi', 'omega', 'Gamma', 'Delta', 'Theta', 'Lambda', 'Xi', 'Sigma', 'Phi', 'Psi', 'Omega']
const FUNCTIONS = ['sin', 'cos', 'tan', 'cot', 'arcsin', 'arccos', 'arctan', 'sinh', 'cosh', 'tanh', 'ln', 'log', 'exp', 'lim', 'max', 'min', 'sup', 'det', 'dim', 'ker', 'pgcd', 'ppcm', 'card', 'Card', 'cov', 'var', 'ch', 'sh', 'th', 'PGCD', 'PPCM']
const OPERATORNAME = ['pgcd', 'ppcm', 'card', 'Card', 'cov', 'var', 'Cov', 'PGCD', 'PPCM']
const ALIAS: Record<string, string> = { ch: 'cosh', sh: 'sinh', th: 'tanh' }
const SYMBOLS: Record<string, string> = {
  pi: '\\pi', oo: '\\infty', infty: '\\infty', inf: '\\infty', infini: '\\infty', RR: '\\mathbb{R}', NN: '\\mathbb{N}', ZZ: '\\mathbb{Z}', QQ: '\\mathbb{Q}', CC: '\\mathbb{C}',
  in: '\\in', notin: '\\notin', subset: '\\subset', cup: '\\cup', cap: '\\cap', emptyset: '\\emptyset', vide: '\\emptyset', forall: '\\forall', exists: '\\exists',
  angle: '\\angle', perp: '\\perp', times: '\\times', cdot: '\\cdot', div: '\\div', pm: '\\pm', mp: '\\mp', deg: '^{\\circ}', dots: '\\dots', cdots: '\\cdots',
  sum: '\\sum', prod: '\\prod', int: '\\int', partial: '\\partial', nabla: '\\nabla', approx: '\\approx', neq: '\\neq', leq: '\\leq', geq: '\\geq', to: '\\to', implies: '\\Rightarrow', iff: '\\iff',
  triangle: '\\triangle', parallel: '\\parallel', equiv: '\\equiv', ell: '\\ell', mid: '\\mid', neg: '\\neg', wedge: '\\wedge', vee: '\\vee', pmod: '\\pmod',
}
for (const name of GREEK) SYMBOLS[name] = `\\${name}`
/** Les opérateurs de plusieurs caractères, du plus long au plus court. */
const OPERATORS: [string, string][] = [
  ['<=>', '\\iff '], ['<=', '\\leq '], ['>=', '\\geq '], ['!=', '\\neq '], ['+-', '\\pm '], ['-+', '\\mp '], ['->', '\\to '], ['=>', '\\Rightarrow '],
  ['~=', '\\approx '], ['~~', '\\approx '], ['||', '\\parallel '], ['_|_', '\\perp '], ['...', '\\dots '], ['<', '<'], ['>', '>'], ['=', '='],
  ['×', '\\times '], ['·', '\\cdot '], ['÷', '\\div '], ['−', '-'], ['≤', '\\leq '], ['≥', '\\geq '], ['≠', '\\neq '], ['≈', '\\approx '], ['±', '\\pm '], ['∞', '\\infty '],
  ['π', '\\pi '], ['∈', '\\in '], ['∉', '\\notin '], ['⊂', '\\subset '], ['∪', '\\cup '], ['∩', '\\cap '], ['∅', '\\emptyset '], ['→', '\\to '], ['⇒', '\\Rightarrow '], ['⇔', '\\iff '],
  ['∥', '\\parallel '], ['⊥', '\\perp '], ['∠', '\\angle '], ['△', '\\triangle '], ['∑', '\\sum '], ['∫', '\\int '], ['∀', '\\forall '], ['∃', '\\exists '], ['√', '\\sqrt '], ['°', '^{\\circ}'],
  ['α', '\\alpha '], ['β', '\\beta '], ['γ', '\\gamma '], ['δ', '\\delta '], ['θ', '\\theta '], ['λ', '\\lambda '], ['μ', '\\mu '], ['σ', '\\sigma '], ['φ', '\\varphi '], ['ω', '\\omega '], ['Δ', '\\Delta '], ['Ω', '\\Omega '], ['ε', '\\varepsilon '], ['ρ', '\\rho '], ['τ', '\\tau '], ['η', '\\eta '], ['ψ', '\\psi '], ['χ', '\\chi '], ['ξ', '\\xi '], ['κ', '\\kappa '], ['ν', '\\nu '], ['ζ', '\\zeta '], ['Σ', '\\Sigma '], ['Φ', '\\Phi '], ['Γ', '\\Gamma '], ['Θ', '\\Theta '], ['Λ', '\\Lambda '], ['Ψ', '\\Psi '], ['ℝ', '\\mathbb{R}'], ['ℕ', '\\mathbb{N}'], ['ℤ', '\\mathbb{Z}'], ['ℚ', '\\mathbb{Q}'],
]

const isDigit = (c: string): boolean => c >= '0' && c <= '9'
const isLatin = (c: string): boolean => /[A-Za-z]/.test(c)

function tokenize(src: string): Tok[] {
  const out: Tok[] = []
  let i = 0
  while (i < src.length) {
    const c = src[i] ?? ''
    if (/\s/.test(c)) {
      while (i < src.length && /\s/.test(src[i] ?? '')) i += 1
      out.push({ k: 'sp', v: ' ' })
    } else if (isDigit(c)) {
      let j = i
      while (isDigit(src[j] ?? '')) j += 1
      // Un séparateur décimal (point ou virgule) entre deux chiffres : « 1,5 » s'écrit à la française.
      if ((src[j] === '.' || src[j] === ',') && isDigit(src[j + 1] ?? '')) {
        const dec = j + 1
        j = dec
        while (isDigit(src[j] ?? '')) j += 1
        out.push({ k: 'num', v: `${src.slice(i, dec - 1)}{,}${src.slice(dec, j)}` })
      } else out.push({ k: 'num', v: src.slice(i, j) })
      i = j
    } else if (isLatin(c)) {
      let j = i
      while (isLatin(src[j] ?? '')) j += 1
      const word = src.slice(i, j)
      // Un mot reconnu (sqrt, pi, alpha…) devient une commande ; sinon chaque lettre est une variable.
      out.push({ k: 'word', v: word })
      i = j
    } else if (c === '"') {
      const end = src.indexOf('"', i + 1)
      const stop = end < 0 ? src.length : end
      out.push({ k: 'text', v: src.slice(i + 1, stop) })
      i = stop + 1
    } else if (/[\u0600-\u06FF]/.test(c) || /[À-ÿ]/.test(c)) {
      // Du texte (arabe, lettres accentuées) : il est écrit tel quel, hors des italiques mathématiques.
      let j = i
      while (j < src.length && /[\u0600-\u06FF\u064B-\u065F À-ÿ]/.test(src[j] ?? '') && !(src[j] === ' ' && !/[\u0600-\u06FFÀ-ÿ]/.test(src[j + 1] ?? ''))) j += 1
      out.push({ k: 'text', v: src.slice(i, j).trim() })
      i = j
    } else {
      const found = OPERATORS.find(([from]) => src.startsWith(from, i))
      if (found) {
        out.push({ k: 'op', v: found[0] })
        i += found[0].length
      } else {
        out.push({ k: 'op', v: c })
        i += 1
      }
    }
  }
  return out
}

interface Node { tex: string; group?: string }

class Parser {
  private i = 0
  private depth = 0
  constructor(private readonly toks: Tok[]) {}

  /** Le prochain jeton qui n'est pas une espace, sans avancer. */
  private peek(): Tok | undefined {
    let j = this.i
    while (this.toks[j]?.k === 'sp') j += 1
    return this.toks[j]
  }
  private take(): Tok | undefined {
    while (this.toks[this.i]?.k === 'sp') this.i += 1
    const t = this.toks[this.i]
    if (t) this.i += 1
    return t
  }
  private isOp(v: string): boolean {
    const t = this.peek()
    return t?.k === 'op' && t.v === v
  }

  /** Suite de termes jusqu'à une parenthèse fermante (ou la fin). */
  sequence(stop?: string): string {
    let out = ''
    for (;;) {
      const t = this.peek()
      if (!t) break
      if (t.k === 'op' && stop !== undefined && t.v === stop) break
      const before = this.i
      const piece = this.term()
      out += piece
      if (this.i === before) this.take()
    }
    return out
  }

  /** Facteurs collés (sans espace) : « 2x », « f(x) », « (a+b)(a-b) », « sin(x) ». */
  private run(): Node {
    let nodes: Node[] = [this.factor()]
    const kinds: string[] = []
    for (;;) {
      const next = this.toks[this.i]
      if (!next || next.k === 'sp') break
      // Après « lim », « sin », « ∫ »… l'argument commence un nouveau groupe.
      const before = this.toks[this.i - 1]
      if (before?.k === 'word' && (FUNCTIONS.includes(before.v) || ['int', 'sum', 'prod', 'lim'].includes(before.v))) break
      const glued = next.k === 'num' || next.k === 'word' || next.k === 'text' || (next.k === 'op' && next.v === '(')
      if (!glued) break
      // Un nombre ne se colle pas à un nombre qui le suit ; une parenthèse ouvre toujours un nouveau facteur.
      nodes = [...nodes, this.factor()]
      kinds.push(next.k)
    }
    if (nodes.length === 1) return nodes[0] ?? { tex: '' }
    return { tex: nodes.map((n) => n.tex).join('') }
  }

  /** `a/b/c` : la division relie deux suites de facteurs collés. */
  term(): string {
    const first = this.peek()
    // Un signe ou un opérateur seul n'est pas le début d'une fraction.
    if (first?.k === 'op' && first.v !== '(') return this.factor().tex
    let left = this.run()
    while (this.isOp('/')) {
      this.take()
      const right = this.run()
      // Une fraction de premier niveau est dessinée en grand ; dans un exposant, en petit.
      const command = this.depth === 0 ? 'dfrac' : 'frac'
      left = { tex: `\\${command}{${left.group ?? left.tex}}{${right.group ?? right.tex}}` }
    }
    return left.tex
  }

  private script(base: Node): Node {
    let tex = base.tex
    let seen = false
    for (;;) {
      const t = this.peek()
      if (t?.k !== 'op' || (t.v !== '^' && t.v !== '_')) break
      this.take()
      const mark = t.v
      this.depth += 1
      let arg: Node
      if (this.isOp('-') || this.isOp('+')) {
        const sign = this.take()?.v ?? '-'
        const next = this.atom()
        arg = { tex: `${sign}${next.group ?? next.tex}` }
      } else arg = this.atom()
      this.depth -= 1
      tex += `${mark}{${arg.group ?? arg.tex}}`
      seen = true
    }
    return seen ? { tex } : base
  }

  factor(): Node {
    const base = this.atom()
    // L'apostrophe qui suit une lettre est une dérivée : f', u''.
    let tex = base.tex
    while (this.toks[this.i]?.k === 'op' && this.toks[this.i]?.v === "'") {
      this.i += 1
      tex += "'"
    }
    return this.script(tex === base.tex ? base : { tex })
  }

  private args(): Node {
    return this.atom()
  }

  atom(): Node {
    const t = this.take()
    if (!t) return { tex: '' }
    if (t.k === 'num') return { tex: t.v }
    if (t.k === 'text') {
      // « 2 "cm" » : une espace avant le texte est conservée entre le nombre et l'unité.
      const spaced = this.toks[this.i - 2]?.k === 'sp' && this.i - 2 > 0 && this.toks[this.i - 3]?.k !== 'op'
      return { tex: `${spaced ? '\\ ' : ''}\\text{${t.v}}` }
    }
    if (t.k === 'sp') return { tex: ' ' }
    if (t.k === 'word') return this.word(t.v)
    // Opérateur ou ponctuation.
    switch (t.v) {
      case '(': {
        const inner = this.sequence(')')
        if (this.isOp(')')) this.take()
        // Les parenthèses grandissent autour d'une fraction, d'une somme ou d'une intégrale.
        const tall = /\\(?:d?frac|sum|int|binom|prod)/.test(inner)
        return { tex: tall ? `\\left(${inner}\\right)` : `(${inner})`, group: inner }
      }
      case '[': return { tex: '[' }
      case ']': return { tex: ']' }
      case '{': return { tex: '\\{' }
      case '}': return { tex: '\\}' }
      case '*': return { tex: this.depth > 0 ? '*' : '\\times ' }
      case '%': return { tex: '\\%' }
      case '#': return { tex: '\\#' }
      case '&': return { tex: '\\&' }
      case '$': return { tex: '\\mathdollar ' }
      case '\\': return { tex: '' }
      case '!': return { tex: '!' }
      case "'": return { tex: "'" }
      case ';': return { tex: ';' }
      case ',': return { tex: ',' }
      case '|': return { tex: '|' }
      case '~': return { tex: '\\sim ' }
      case '/': return { tex: '/' }
      case '^': return { tex: '' }
      case '_': return { tex: '' }
      default: {
        const found = OPERATORS.find(([from]) => from === t.v)
        return { tex: found ? found[1] : t.v }
      }
    }
  }

  private word(word: string): Node {
    const direct = (name: string): Node | null => {
      switch (name) {
        case 'sqrt': {
          const arg = this.args()
          return { tex: `\\sqrt{${arg.group ?? arg.tex}}` }
        }
        case 'root': {
          const index = this.args()
          const arg = this.args()
          return { tex: `\\sqrt[${index.group ?? index.tex}]{${arg.group ?? arg.tex}}` }
        }
        case 'abs': {
          const arg = this.args()
          return { tex: `\\left|${arg.group ?? arg.tex}\\right|` }
        }
        case 'norm': {
          const arg = this.args()
          return { tex: `\\left\\|${arg.group ?? arg.tex}\\right\\|` }
        }
        case 'vec': {
          const arg = this.args()
          const body = arg.group ?? arg.tex
          return { tex: body.length === 1 ? `\\vec{${body}}` : `\\overrightarrow{${body}}` }
        }
        case 'bar': {
          const arg = this.args()
          const body = arg.group ?? arg.tex
          return { tex: `\\overline{${body}}` }
        }
        case 'hat': {
          const arg = this.args()
          return { tex: `\\widehat{${arg.group ?? arg.tex}}` }
        }
        case 'pmod': {
          const arg = this.args()
          return { tex: `\\pmod{${arg.group ?? arg.tex}}` }
        }
        case 'binom': {
          const n = this.args()
          const k = this.args()
          return { tex: `\\binom{${n.group ?? n.tex}}{${k.group ?? k.tex}}` }
        }
        default: return null
      }
    }
    // Le mot entier d'abord ; sinon le plus long préfixe connu, puis les lettres une à une.
    const whole = direct(word)
    if (whole) return whole
    if (FUNCTIONS.includes(word)) {
      if (OPERATORNAME.includes(word)) return { tex: `\\operatorname{${word}} ` }
      return { tex: `\\${ALIAS[word] ?? word} ` }
    }
    const symbol = SYMBOLS[word]
    if (symbol) return { tex: `${symbol} ` }
    // Plusieurs lettres collées : « xy », « AB » ; un préfixe reconnu (« pix ») est coupé.
    if (word.length > 1) {
      for (let cut = word.length - 1; cut >= 2; cut -= 1) {
        const head = word.slice(0, cut)
        if (FUNCTIONS.includes(head) || SYMBOLS[head] || ['sqrt', 'abs', 'vec', 'bar', 'hat', 'root', 'pmod', 'binom', 'norm'].includes(head)) {
          // Rend la fin du mot au flux d'entrée.
          this.toks.splice(this.i, 0, { k: 'word', v: word.slice(cut) })
          return this.word(head)
        }
      }
      // Un mot connu au milieu (« isqrt », « itheta ») : les lettres d'avant sont des variables.
      const known = (x: string): boolean => FUNCTIONS.includes(x) || (!!SYMBOLS[x] && !['int', 'neg', 'deg', 'div', 'mid', 'vee', 'ell'].includes(x)) || ['sqrt', 'abs', 'vec', 'bar', 'hat', 'root', 'pmod', 'binom', 'norm'].includes(x)
      for (let at = 1; at < word.length - 2; at += 1) {
        for (let end = word.length; end >= at + 3; end -= 1) {
          if (known(word.slice(at, end))) {
            this.toks.splice(this.i, 0, { k: 'word', v: word.slice(1) })
            return { tex: word.slice(0, 1) }
          }
        }
      }
      // Lettres isolées : seule la première est prise ici, le reste est remis dans le flux.
      this.toks.splice(this.i, 0, { k: 'word', v: word.slice(1) })
      return { tex: word.slice(0, 1) }
    }
    return { tex: word }
  }
}

/** Traduit la saisie « calculatrice » en LaTeX. Ne lève jamais d'erreur. */
export function toLatex(source: string): string {
  const parser = new Parser(tokenize(source.trim()))
  return parser.sequence().replace(/\s+/g, ' ').replace(/ ([_^])/g, '$1').trim()
}

/* ---------- Chemin inverse : LaTeX enregistré → saisie lisible ---------- */

const REVERSE: Record<string, string> = {
  '\\pi': ' pi ', '\\infty': ' oo ', '\\in': ' in ', '\\notin': ' notin ', '\\subset': ' subset ', '\\cup': ' cup ', '\\cap': ' cap ', '\\emptyset': 'emptyset', '\\forall': 'forall', '\\exists': 'exists',
  '\\angle': 'angle ', '\\perp': ' perp ', '\\times': '*', '\\cdot': ' cdot ', '\\div': ' div ', '\\pm': '+-', '\\mp': '-+', '\\circ': 'deg', '\\dots': '...', '\\cdots': 'cdots', '\\sum': 'sum', '\\equiv': ' equiv ', '\\ell': 'ell', '\\mid': ' mid ', '\\neg': 'neg ', '\\wedge': ' wedge ', '\\vee': ' vee ', '\\iff': '<=>', '\\implies': '=>', '\\displaystyle': '', '\\lvert': '', '\\rvert': '', '\\prod': 'prod', '\\int': 'int',
  '\\approx': '~=', '\\neq': '!=', '\\ne': '!=', '\\leq': '<=', '\\le': '<=', '\\geq': '>=', '\\ge': '>=', '\\to': '->', '\\rightarrow': '->', '\\Rightarrow': '=>', '\\Leftrightarrow': '<=>', '\\triangle': 'triangle ', '\\parallel': '||',
  '\\,': ' ', '\\;': ' ', '\\ ': ' ', '\\!': '', '\\quad': ' ', '\\qquad': ' ', '\\%': '%', '\\{': '{', '\\}': '}', '\\sim': '~',
}
for (const name of GREEK) REVERSE[`\\${name}`] = ` ${name} `
for (const name of FUNCTIONS) if (!ALIAS[name] && !OPERATORNAME.includes(name)) REVERSE[`\\${name}`] = `${name} `
const BLACKBOARD: Record<string, string> = { R: 'RR', N: 'NN', Z: 'ZZ', Q: 'QQ', C: 'CC' }

/** Lit un groupe `{...}` ou un seul caractère/commande à partir de `at`. */
function readArg(s: string, at: number): [string, number] | null {
  let i = at
  while (s[i] === ' ') i += 1
  if (s[i] === '{') {
    let depth = 0
    for (let j = i; j < s.length; j += 1) {
      if (s[j] === '{') depth += 1
      else if (s[j] === '}') {
        depth -= 1
        if (depth === 0) return [s.slice(i + 1, j), j + 1]
      }
    }
    return null
  }
  const m = /^(\\[A-Za-z]+|\\.|.)/.exec(s.slice(i))
  return m ? [m[0], i + m[0].length] : null
}

/** La saisie lisible d'un LaTeX, ou `null` si la formule sort de ce que la saisie sait écrire. */
export function toAscii(latex: string): string | null {
  const walk = (s: string): string | null => {
    let out = ''
    let i = 0
    const simple = (x: string): string => (/^(?:[\w,]+(?:[\^_]-?[\w,]+)*(?:\([^()]*\))*|\([^()]*\))+$/.test(x) ? x : `(${x})`)
    while (i < s.length) {
      const c = s[i] ?? ''
      if (c === '\\') {
        const m = /^\\([A-Za-z]+)/.exec(s.slice(i))
        const name = m ? `\\${m[1]}` : s.slice(i, i + 2)
        const after = i + name.length
        if (name === '\\lvert') {
          const end = s.indexOf('\\rvert', after)
          if (end < 0) return null
          const body = walk(s.slice(after, end))
          if (body === null) return null
          out += `abs(${body})`
          i = end + '\\rvert'.length
        } else if (name === '\\frac' || name === '\\dfrac') {
          const a = readArg(s, after)
          const b = a ? readArg(s, a[1]) : null
          if (!a || !b) return null
          const [x, y] = [walk(a[0]), walk(b[0])]
          if (x === null || y === null) return null
          out += `${/[\w)}]$/.test(out) ? ' ' : ''}${simple(x)}/${simple(y)}${/[A-Za-z0-9\\(]/.test(s[b[1]] ?? '') ? ' ' : ''}`
          i = b[1]
        } else if (name === '\\sqrt') {
          let index: string | null = null
          let at = after
          if (s[at] === '[') {
            const end = s.indexOf(']', at)
            if (end < 0) return null
            index = s.slice(at + 1, end)
            at = end + 1
          }
          const a = readArg(s, at)
          if (!a) return null
          const body = walk(a[0])
          const idx = index === null ? '' : walk(index)
          if (body === null || idx === null) return null
          out += index === null ? `sqrt(${body})` : `root(${idx})(${body})`
          i = a[1]
        } else if (['\\overrightarrow', '\\overline', '\\bar', '\\vec', '\\widehat', '\\text', '\\mathrm', '\\mathbb', '\\binom', '\\dbinom', '\\pmod', '\\operatorname'].includes(name)) {
          const a = readArg(s, after)
          if (!a) return null
          if (name === '\\binom' || name === '\\dbinom') {
            const b = readArg(s, a[1])
            if (!b) return null
            const [x, y] = [walk(a[0]), walk(b[0])]
            if (x === null || y === null) return null
            out += `binom(${x})(${y})`
            i = b[1]
            continue
          }
          if (name === '\\text' || name === '\\mathrm') out += `"${a[0]}"`
          else if (name === '\\operatorname') out += `${a[0]} `
          else if (name === '\\pmod') {
            const body = walk(a[0])
            if (body === null) return null
            out += `pmod(${body})`
          }
          else if (name === '\\mathbb') {
            const sym = BLACKBOARD[a[0]]
            if (!sym) return null
            out += sym
          } else {
            const body = walk(a[0])
            if (body === null) return null
            out += `${name === '\\overrightarrow' || name === '\\vec' ? 'vec' : name === '\\overline' || name === '\\bar' ? 'bar' : 'hat'}(${body})`
          }
          i = a[1]
        } else if (name === '\\left' || name === '\\right') {
          const next = s.slice(after, after + 2)
          if (name === '\\left' && s[after] === '|') {
            const end = s.indexOf('\\right|', after)
            if (end < 0) return null
            const body = walk(s.slice(after + 1, end))
            if (body === null) return null
            out += `abs(${body})`
            i = end + '\\right|'.length
          } else if (next.startsWith('\\|')) return null
          else if ('()[]'.includes(s[after] ?? '#')) {
            out += s[after]
            i = after + 1
          } else return null
        } else if (REVERSE[name] !== undefined) {
          out += REVERSE[name]
          i = after
        } else return null
      } else if (c === '^' || c === '_') {
        const a = readArg(s, i + 1)
        if (!a) return null
        if (c === '^' && a[0].trim() === '\\circ') {
          out += 'deg'
          i = a[1]
          continue
        }
        const body = walk(a[0])
        if (body === null) return null
        const follow = s[a[1]] ?? ''
        out += `${c}${/^-?(?:\d+(?:,\d+)?|[A-Za-z])$/.test(body) && !/[A-Za-z0-9\\]/.test(follow) ? body : `(${body})`}`
        i = a[1]
      } else if (c === '{') {
        // `{,}` est la virgule décimale ; un autre groupe n'est que du rangement.
        if (s.startsWith('{,}', i)) {
          out += ','
          i += 3
        } else {
          const a = readArg(s, i)
          if (!a) return null
          const body = walk(a[0])
          if (body === null) return null
          out += body
          i = a[1]
        }
      } else if (c === '}' || c === '/') return null
      else if (c === ',') {
        out += ', '
        i += 1
      } else if (/[A-Za-z]/.test(c)) {
        // Une suite de lettres qui ressemblerait à un mot réservé (« in », « int ») est écrite lettre par lettre.
        let end = i
        while (/[A-Za-z]/.test(s[end] ?? '')) end += 1
        const run = s.slice(i, end)
        const clash = run.length > 1 && (!!SYMBOLS[run] || FUNCTIONS.includes(run) || ['sqrt', 'abs', 'vec', 'bar', 'hat', 'root', 'pmod', 'binom', 'norm'].includes(run))
        out += clash ? run.split('').join(' ') : run
        i = end
      } else {
        out += c
        i += 1
      }
    }
    return out
  }
  const text = walk(latex)
  return text === null ? null : text.replace(/\s+/g, ' ').replace(/ ?([*]) ?/g, '$1').replace(/\( /g, '(').replace(/ \)/g, ')').replace(/\^\( ?/g, '^(').trim()
}

/** Écriture canonique pour comparer deux formules : sans ce qui n'est que de la mise en forme. */
export function normalizeLatex(latex: string): string {
  return latex
    .replace(/\\(?:left|right)(?=\s*[()[\].|]|\\[{}|])/g, '')
    .replace(/\\dfrac/g, '\\frac')
    .replace(/\\dbinom/g, '\\binom')
    .replace(/\\displaystyle/g, '')
    .replace(/\\[,;! ]|\\quad|\\qquad/g, '')
    .replace(/\^\{?\\circ\}?/g, '^{\\circ}')
    .replace(/\\operatorname\{([A-Za-z]+)\}/g, '$1')
    .replace(/\\ne(?![a-z])/g, '\\neq')
    .replace(/\\le(?![a-z])/g, '\\leq')
    .replace(/\\ge(?![a-z])/g, '\\geq')
    .replace(/\\lvert/g, '|')
    .replace(/\\rvert/g, '|')
    .replace(/\\bar ?\{?([A-Za-z])\}?/g, '\\overline{$1}')
    .replace(/\\overline ([A-Za-z])/g, '\\overline{$1}')
    .replace(/\s*([(){}=+\-<>,])\s*/g, '$1')
    .replace(/\s+/g, ' ')
    .trim()
}

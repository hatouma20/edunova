/**
 * Mise en forme d'une leçon : un balisage simple, lu sans jamais produire de HTML.
 * Titres `## `, listes `- ` et `1. `, tableaux `| a | b |`, `**gras**`, `*italique*`, images
 * `![texte](img:<identifiant>)`, figures de géométrie `![texte](fig:triangle?p=A,B,C)`, formules `$x^2$` et `$$...$$` (LaTeX, dessinées par KaTeX) ; un texte sans balisage s'affiche comme avant, ligne par ligne.
 */
import { isFigure } from './figures'
import { isolateMath } from './format'

export interface Piece { kind: 'text' | 'bold' | 'italic' | 'math'; text: string }
export type RichBlock =
  | { kind: 'p'; lines: Piece[][] }
  | { kind: 'h'; level: 2 | 3; pieces: Piece[] }
  | { kind: 'list'; ordered: boolean; items: Piece[][] }
  | { kind: 'table'; rows: Piece[][][] }
  | { kind: 'img'; id: string; alt: string }
  | { kind: 'fig'; name: string; query: string; alt: string }
  | { kind: 'equation'; latex: string }
  | { kind: 'quote'; text: string }

const IMAGE = /^!\[([^\]]*)\]\(img:([0-9a-fA-F-]{36})\)$/
const FIGURE = /^!\[([^\]]*)\]\(fig:([a-z-]+)(?:\?([^()]*))?\)$/
const EQUATION = /^\$\$(.+)\$\$$/
const QUOTE = /^> ?(.*)$/
const HEADING = /^(#{1,3}) +(\S.*)$/
const BULLET = /^- +(\S.*)$/
const NUMBERED = /^\d{1,3}\. +(\S.*)$/
// Un astérisque échappé, du gras, de l'italique ; l'italique ne commence pas au milieu d'un mot,
// pour que « 3*4 et 5*6 » reste un calcul.
// Une formule `$...$` : ni espace après le premier `$`, ni chiffre après le second (« 5$ et 6$ »).
const INLINE = /\\\*|\$(?=[^\s$])([^$\n]+?)(?<=[^\s$])\$(?!\d)|\*\*(?=\S)(.+?)(?<=\S)\*\*|(?<![\w*\\])\*(?=[^\s*])([^*\n]+?)(?<=[^\s*])\*(?![\w*])/g

/** Le texte contient-il du balisage (donc un aperçu utile) ? */
export const hasMarkup = (text: string): boolean => /^(#{1,3} |- |\d+\. |> |\||!\[)|\*\S|\$[^\s$]/m.test(text)

/** Les morceaux d'une ligne, tels qu'écrits (sans l'isolation des calculs en texte arabe). */
export function splitInline(source: string): Piece[] {
  const pieces: Piece[] = []
  const push = (kind: Piece['kind'], text: string) => {
    const previous = pieces[pieces.length - 1]
    if (!text) return
    if (kind === 'text' && previous?.kind === 'text') previous.text += text
    else pieces.push({ kind, text })
  }
  let last = 0
  for (const found of source.matchAll(INLINE)) {
    push('text', source.slice(last, found.index))
    if (found[0] === '\\*') push('text', '*')
    else if (found[1] !== undefined) pieces.push({ kind: 'math', text: found[1] })
    else if (found[2] !== undefined) push('bold', found[2].replaceAll('\\*', '*'))
    else push('italic', (found[3] ?? '').replaceAll('\\*', '*'))
    last = (found.index ?? 0) + found[0].length
  }
  push('text', source.slice(last))
  return pieces
}

export function parseInline(source: string): Piece[] {
  // Les calculs se lisent de gauche à droite même dans un texte arabe.
  return splitInline(source).map((piece) => (piece.kind === 'text' ? { ...piece, text: isolateMath(piece.text) } : piece))
}

function cells(row: string): string[] {
  const inner = row.trim().replace(/^\|/, '').replace(/\|$/, '')
  return inner.split('|').map((cell) => cell.trim())
}

export function parseRich(text: string): RichBlock[] {
  const blocks: RichBlock[] = []
  const lines = text.replace(/\r\n?/g, '\n').split('\n')
  let paragraph: string[] = []
  const flush = () => {
    if (paragraph.length) blocks.push({ kind: 'p', lines: paragraph.map(parseInline) })
    paragraph = []
  }
  for (const raw of lines) {
    const line = raw.trimEnd()
    const image = IMAGE.exec(line.trim())
    const figure = FIGURE.exec(line.trim())
    const equation = EQUATION.exec(line.trim())
    const quote = QUOTE.exec(line)
    const heading = HEADING.exec(line)
    const bullet = BULLET.exec(line)
    const numbered = NUMBERED.exec(line)
    if (!line.trim()) flush()
    else if (image) {
      flush()
      blocks.push({ kind: 'img', id: image[2] ?? '', alt: image[1] ?? '' })
    } else if (figure && isFigure(figure[2] ?? '')) {
      flush()
      blocks.push({ kind: 'fig', name: figure[2] ?? '', query: figure[3] ?? '', alt: figure[1] ?? '' })
    } else if (equation) {
      flush()
      blocks.push({ kind: 'equation', latex: equation[1] ?? '' })
    } else if (quote) {
      flush()
      const last = blocks[blocks.length - 1]
      if (last?.kind === 'quote') last.text += `\n${quote[1] ?? ''}`
      else blocks.push({ kind: 'quote', text: quote[1] ?? '' })
    } else if (heading) {
      flush()
      blocks.push({ kind: 'h', level: (heading[1]?.length ?? 2) === 3 ? 3 : 2, pieces: parseInline(heading[2] ?? '') })
    } else if (bullet || numbered) {
      const ordered = !bullet
      const item = parseInline((bullet ?? numbered)?.[1] ?? '')
      flush()
      const last = blocks[blocks.length - 1]
      if (last?.kind === 'list' && last.ordered === ordered) last.items.push(item)
      else blocks.push({ kind: 'list', ordered, items: [item] })
    } else if (line.trim().startsWith('|') && line.trim().endsWith('|') && line.trim().length > 1) {
      flush()
      const row = cells(line).map(parseInline)
      const last = blocks[blocks.length - 1]
      if (last?.kind === 'table') last.rows.push(row)
      else blocks.push({ kind: 'table', rows: [row] })
    } else paragraph.push(line)
  }
  flush()
  return blocks
}

/**
 * Le document de l'éditeur visuel : une suite de blocs (titre, paragraphe, liste, tableau, encadré,
 * formule, figure, image). L'enseignant manipule des blocs ; l'enregistrement reste le balisage
 * lu par `RichText` (voir `richtext.ts`), si bien que rien ne change pour les élèves ni pour le serveur.
 */
import { isFigure } from './figures'
import { splitInline } from './richtext'

export type Block =
  | { id: number; kind: 'p'; text: string }
  | { id: number; kind: 'h'; level: 2 | 3; text: string }
  | { id: number; kind: 'ul' | 'ol'; items: string[] }
  | { id: number; kind: 'table'; rows: string[][] }
  | { id: number; kind: 'callout'; text: string }
  | { id: number; kind: 'equation'; latex: string }
  | { id: number; kind: 'fig'; name: string; query: string; alt: string }
  | { id: number; kind: 'img'; imageId: string; alt: string }

export type BlockKind = Block['kind']

let counter = 0
/** Identifiant stable d'un bloc, pour que Vue ne recrée pas un champ en cours de saisie. */
export const nextId = (): number => (counter += 1)

const IMAGE = /^!\[([^\]]*)\]\(img:([0-9a-fA-F-]{36})\)$/
const FIGURE = /^!\[([^\]]*)\]\(fig:([a-z-]+)(?:\?([^()]*))?\)$/
const EQUATION = /^\$\$(.+)\$\$$/
const QUOTE = /^> ?(.*)$/
const HEADING = /^(#{1,3}) +(\S.*)$/
const BULLET = /^- +(\S.*)$/
const NUMBERED = /^\d{1,3}\. +(\S.*)$/

function cells(row: string): string[] {
  return row.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((cell) => cell.trim())
}

/** Le balisage enregistré, lu en blocs (même lecture que l'affichage, mais le texte reste tel qu'écrit). */
export function parseBlocks(text: string): Block[] {
  const blocks: Block[] = []
  let paragraph: string[] = []
  const flush = () => {
    if (paragraph.length) blocks.push({ id: nextId(), kind: 'p', text: paragraph.join('\n') })
    paragraph = []
  }
  for (const raw of text.replace(/\r\n?/g, '\n').split('\n')) {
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
      blocks.push({ id: nextId(), kind: 'img', imageId: image[2] ?? '', alt: image[1] ?? '' })
    } else if (figure && isFigure(figure[2] ?? '')) {
      flush()
      blocks.push({ id: nextId(), kind: 'fig', name: figure[2] ?? '', query: figure[3] ?? '', alt: figure[1] ?? '' })
    } else if (equation) {
      flush()
      blocks.push({ id: nextId(), kind: 'equation', latex: equation[1] ?? '' })
    } else if (quote) {
      flush()
      const last = blocks[blocks.length - 1]
      if (last?.kind === 'callout') last.text += `\n${quote[1] ?? ''}`
      else blocks.push({ id: nextId(), kind: 'callout', text: quote[1] ?? '' })
    } else if (heading) {
      flush()
      blocks.push({ id: nextId(), kind: 'h', level: (heading[1]?.length ?? 2) === 3 ? 3 : 2, text: heading[2] ?? '' })
    } else if (bullet || numbered) {
      flush()
      const kind = bullet ? 'ul' : 'ol'
      const item = (bullet ?? numbered)?.[1] ?? ''
      const last = blocks[blocks.length - 1]
      if (last?.kind === kind) last.items.push(item)
      else blocks.push({ id: nextId(), kind, items: [item] })
    } else if (line.trim().startsWith('|') && line.trim().endsWith('|') && line.trim().length > 1) {
      flush()
      const row = cells(line)
      const last = blocks[blocks.length - 1]
      if (last?.kind === 'table') last.rows.push(row)
      else blocks.push({ id: nextId(), kind: 'table', rows: [row] })
    } else paragraph.push(line)
  }
  flush()
  return blocks
}

const oneLine = (value: string): string => value.replace(/\s*\n\s*/g, ' ').trim()

/** Les blocs, écrits dans le balisage enregistré. */
export function serializeBlocks(blocks: Block[]): string {
  const out: string[] = []
  for (const block of blocks) {
    switch (block.kind) {
      case 'p':
        if (block.text.trim()) out.push(block.text.split('\n').map((l) => l.trimEnd()).join('\n').trim())
        break
      case 'h':
        if (block.text.trim()) out.push(`${block.level === 3 ? '###' : '##'} ${oneLine(block.text)}`)
        break
      case 'ul':
      case 'ol': {
        const items = block.items.map(oneLine).filter(Boolean)
        if (items.length) out.push(items.map((item, i) => (block.kind === 'ul' ? `- ${item}` : `${i + 1}. ${item}`)).join('\n'))
        break
      }
      case 'table': {
        const rows = block.rows.filter((row) => row.some((cell) => cell.trim()))
        if (rows.length) out.push(rows.map((row) => `| ${row.map((cell) => oneLine(cell).replaceAll('|', '/')).join(' | ')} |`).join('\n'))
        break
      }
      case 'callout':
        if (block.text.trim()) out.push(block.text.split('\n').map((l) => (l.trim() ? `> ${l.trimEnd()}` : '>')).join('\n'))
        break
      case 'equation':
        if (block.latex.trim()) out.push(`$$${oneLine(block.latex)}$$`)
        break
      case 'fig':
        out.push(`![${block.alt.replace(/[\]\n]/g, ' ')}](fig:${block.name}${block.query ? `?${block.query}` : ''})`)
        break
      case 'img':
        out.push(`![${block.alt.replace(/[\]\n]/g, ' ')}](img:${block.imageId})`)
        break
    }
  }
  return out.join('\n\n')
}

/* ---------- Texte courant : du balisage ligne à ligne à des « tronçons » modifiables ---------- */

/** Un tronçon de texte courant : du texte, éventuellement en gras ou en italique, ou une formule. */
export interface Run { text: string; bold?: boolean; italic?: boolean; math?: boolean }

export function toRuns(markup: string): Run[] {
  return splitInline(markup).map((piece) =>
    piece.kind === 'math' ? { text: piece.text, math: true } : piece.kind === 'bold' ? { text: piece.text, bold: true } : piece.kind === 'italic' ? { text: piece.text, italic: true } : { text: piece.text },
  )
}

const escapeText = (value: string): string => value.replaceAll('*', '\\*')

/** Les tronçons, écrits en balisage. Les espaces de bord sortent du gras et de l'italique, qui sinon ne seraient pas lus. */
export function fromRuns(runs: Run[]): string {
  // Fusionne les tronçons voisins de même mise en forme.
  const merged: Run[] = []
  for (const run of runs) {
    if (!run.text) continue
    const last = merged[merged.length - 1]
    if (last && !last.math && !run.math && !!last.bold === !!run.bold && !!last.italic === !!run.italic) last.text += run.text
    else merged.push({ ...run })
  }
  let out = ''
  for (const run of merged) {
    if (run.math) {
      out += `$${run.text}$`
      continue
    }
    const body = run.text
    const mark = run.bold ? '**' : run.italic ? '*' : ''
    if (!mark) {
      out += escapeText(body)
      continue
    }
    const lead = /^\s*/.exec(body)?.[0] ?? ''
    const trail = /\s*$/.exec(body.slice(lead.length))?.[0] ?? ''
    const core = body.slice(lead.length, body.length - trail.length)
    out += core ? `${lead}${mark}${escapeText(core)}${mark}${trail}` : body
  }
  return out
}

/**
 * Figures de géométrie dessinées par le code, appelées depuis une leçon par
 * `![texte](fig:triangle?p=A,B,C&ab=5&bc=7)`. Aucune image n'est envoyée et aucun HTML n'est lu :
 * chaque figure est une liste de formes simples (traits, polygones, textes) affichées par Vue.
 */
export type Pt = [number, number]
export type Shape =
  | { t: 'poly'; pts: Pt[]; fill?: string }
  | { t: 'line'; a: Pt; b: Pt; dash?: boolean; color?: string; w?: number }
  | { t: 'path'; d: string; color?: string }
  | { t: 'circle'; c: Pt; r: number; fill?: string }
  | { t: 'text'; at: Pt; text: string; anchor?: 'start' | 'middle' | 'end'; color?: string; size?: number; bold?: boolean }

export const FIGURE_WIDTH = 320
export const FIGURE_HEIGHT = 220
export const FIGURE_NAMES = [
  'triangle', 'right-triangle', 'trig', 'rectangle', 'square', 'parallelogram', 'circle', 'angle',
  'parallels', 'thales', 'numberline', 'graph', 'barchart', 'symmetry',
] as const

const INK = '#334155'
const ACCENT = '#c2410c'
const SOFT = '#eff6ff'
const rad = (deg: number): number => (deg * Math.PI) / 180
const mid = (a: Pt, b: Pt): Pt => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
const centroid = (pts: Pt[]): Pt => [
  pts.reduce((sum, p) => sum + p[0], 0) / pts.length,
  pts.reduce((sum, p) => sum + p[1], 0) / pts.length,
]
const away = (p: Pt, from: Pt, d: number): Pt => {
  const dx = p[0] - from[0]
  const dy = p[1] - from[1]
  const n = Math.hypot(dx, dy) || 1
  return [p[0] + (dx / n) * d, p[1] + (dy / n) * d]
}
const text = (at: Pt, value: string, extra: Partial<Extract<Shape, { t: 'text' }>> = {}): Shape => ({
  t: 'text', at: [at[0], at[1] + 4], text: value, anchor: 'middle', ...extra,
})
const vertex = (p: Pt, center: Pt, name: string): Shape => text(away(p, center, 15), name, { bold: true })
const side = (a: Pt, b: Pt, center: Pt, value: string | undefined): Shape[] =>
  value ? [text(away(mid(a, b), center, 12 + value.length * 3.6), value, { color: ACCENT })] : []
const rightMark = (v: Pt, d1: Pt, d2: Pt, s = 13): Shape => ({
  t: 'poly', fill: 'none',
  pts: [[v[0] + d1[0] * s, v[1] + d1[1] * s], [v[0] + (d1[0] + d2[0]) * s, v[1] + (d1[1] + d2[1]) * s], [v[0] + d2[0] * s, v[1] + d2[1] * s]],
})
/** Arc de cercle, angles en degrés dans le sens habituel (le haut de l'écran est positif). */
const arc = (c: Pt, r: number, from: number, to: number): Shape => {
  const at = (deg: number) => `${c[0] + r * Math.cos(rad(deg))} ${c[1] - r * Math.sin(rad(deg))}`
  return { t: 'path', d: `M ${at(from)} A ${r} ${r} 0 ${to - from > 180 ? 1 : 0} 0 ${at(to)}` }
}
const names = (value: string | null, fallback: string[]): string[] => {
  const given = (value ?? '').split(',').map((s) => s.trim()).filter(Boolean)
  return fallback.map((name, i) => given[i] ?? name)
}
const num = (value: string | null, fallback: number): number => {
  const parsed = Number(value)
  return value !== null && value !== '' && Number.isFinite(parsed) ? parsed : fallback
}
const list = (value: string | null): string[] => (value ?? '').split(',').map((s) => s.trim()).filter(Boolean)

type Params = URLSearchParams

function polygon(pts: Pt[], labels: string[], marks: Shape[] = []): Shape[] {
  const center = centroid(pts)
  return [{ t: 'poly', pts, fill: SOFT }, ...marks, ...pts.map((p, i) => vertex(p, center, labels[i] ?? ''))]
}

function triangle(q: Params): Shape[] {
  const [A, B, C]: Pt[] = [[160, 32], [40, 188], [290, 188]]
  const [a, b, c] = names(q.get('p'), ['A', 'B', 'C'])
  const center = centroid([A, B, C])
  const height: Shape[] = q.get('h')
    ? [{ t: 'line', a: A, b: [160, 188], dash: true, color: ACCENT }, rightMark([160, 188], [-1, 0], [0, -1], 11)]
    : []
  return [
    ...polygon([A, B, C], [a ?? 'A', b ?? 'B', c ?? 'C'], height),
    ...side(A, B, center, q.get('ab') ?? undefined), ...side(B, C, center, q.get('bc') ?? undefined),
    ...side(C, A, center, q.get('ac') ?? undefined),
  ]
}

function rightTriangle(q: Params): Shape[] {
  const [A, B, C]: Pt[] = [[50, 180], [270, 180], [50, 40]]
  const [a, b, c] = names(q.get('p'), ['A', 'B', 'C'])
  const center = centroid([A, B, C])
  return [
    ...polygon([A, B, C], [a ?? 'A', b ?? 'B', c ?? 'C'], [rightMark(A, [1, 0], [0, -1])]),
    ...side(A, B, center, q.get('ab') ?? undefined), ...side(A, C, center, q.get('ac') ?? undefined),
    ...side(B, C, center, q.get('bc') ?? undefined),
  ]
}

function trig(q: Params): Shape[] {
  const [A, B, C]: Pt[] = [[40, 180], [270, 180], [270, 40]]
  const [a, b, c] = names(q.get('p'), ['A', 'B', 'C'])
  const center = centroid([A, B, C])
  const slope = (Math.atan2(140, 230) * 180) / Math.PI
  return [
    ...polygon([A, B, C], [a ?? 'A', b ?? 'B', c ?? 'C'], [rightMark(B, [-1, 0], [0, -1]), arc(A, 42, 0, slope)]),
    text([A[0] + 66, A[1] - 14], q.get('angle') ?? 'α', { color: ACCENT }),
    ...side(A, C, center, q.get('hyp') ?? undefined), ...side(B, C, center, q.get('opp') ?? undefined),
    ...side(A, B, center, q.get('adj') ?? undefined),
  ]
}

function rectangle(q: Params): Shape[] {
  const [A, B, C, D]: Pt[] = [[50, 55], [270, 55], [270, 170], [50, 170]]
  const [a, b, c, d] = names(q.get('p'), ['A', 'B', 'C', 'D'])
  const center = centroid([A, B, C, D])
  const diagonal: Shape[] = q.get('diag') ? [{ t: 'line', a: A, b: C, dash: true }] : []
  return [
    ...polygon([A, B, C, D], [a ?? 'A', b ?? 'B', c ?? 'C', d ?? 'D'], [rightMark(A, [1, 0], [0, 1]), ...diagonal]),
    ...side(A, B, center, q.get('ab') ?? undefined), ...side(B, C, center, q.get('bc') ?? undefined),
  ]
}

function square(q: Params): Shape[] {
  const [A, B, C, D]: Pt[] = [[85, 35], [235, 35], [235, 185], [85, 185]]
  const [a, b, c, d] = names(q.get('p'), ['A', 'B', 'C', 'D'])
  const center = centroid([A, B, C, D])
  const ticks: Shape[] = [[A, B], [B, C], [C, D], [D, A]].map(([p, r]) => {
    const m = mid(p as Pt, r as Pt)
    const inward = away(m, center, -6)
    const outward = away(m, center, 6)
    return { t: 'line', a: inward, b: outward, w: 2 } as Shape
  })
  const diagonal: Shape[] = q.get('diag') ? [{ t: 'line', a: A, b: C, dash: true }] : []
  return [
    ...polygon([A, B, C, D], [a ?? 'A', b ?? 'B', c ?? 'C', d ?? 'D'], [rightMark(A, [1, 0], [0, 1]), ...ticks, ...diagonal]),
    ...side(A, B, center, q.get('ab') ?? undefined),
  ]
}

function parallelogram(q: Params): Shape[] {
  const [A, B, C, D]: Pt[] = [[90, 50], [290, 50], [230, 180], [30, 180]]
  const [a, b, c, d] = names(q.get('p'), ['A', 'B', 'C', 'D'])
  const center = centroid([A, B, C, D])
  const height: Shape[] = q.get('h')
    ? [{ t: 'line', a: A, b: [90, 180], dash: true, color: ACCENT }, rightMark([90, 180], [1, 0], [0, -1], 11), text([100, 118], q.get('h') ?? '', { anchor: 'start', color: ACCENT })]
    : []
  return [
    ...polygon([A, B, C, D], [a ?? 'A', b ?? 'B', c ?? 'C', d ?? 'D'], height),
    ...side(A, B, center, q.get('ab') ?? undefined), ...side(A, D, center, q.get('ad') ?? undefined),
  ]
}

function circle(q: Params): Shape[] {
  const O: Pt = [160, 110]
  const R = 85
  const [o, a, b] = names(q.get('p'), ['O', 'A', 'B'])
  const shapes: Shape[] = [{ t: 'circle', c: O, r: R, fill: SOFT }, { t: 'circle', c: O, r: 2.5, fill: INK }]
  shapes.push(text([O[0] - 12, O[1] + 14], o ?? 'O', { bold: true }))
  const diameter = q.get('d')
  const chord = q.get('chord')
  if (diameter !== null) {
    const [left, right]: Pt[] = [[O[0] - R, O[1]], [O[0] + R, O[1]]]
    shapes.push({ t: 'line', a: left, b: right }, text([left[0] - 12, left[1]], a ?? 'A', { bold: true }), text([right[0] + 12, right[1]], b ?? 'B', { bold: true }))
    if (diameter) shapes.push(text([O[0], O[1] - 10], diameter, { color: ACCENT }))
  } else if (chord !== null) {
    const [left, right]: Pt[] = [[O[0] - 70, O[1] + 48], [O[0] + 70, O[1] + 48]]
    shapes.push({ t: 'line', a: left, b: right }, text([left[0] - 10, left[1] + 12], a ?? 'A', { bold: true }), text([right[0] + 10, right[1] + 12], b ?? 'B', { bold: true }))
    if (chord) shapes.push(text([O[0], O[1] + 66], chord, { color: ACCENT }))
  } else {
    const end: Pt = [O[0] + R * Math.cos(rad(30)), O[1] - R * Math.sin(rad(30))]
    shapes.push({ t: 'line', a: O, b: end }, text(away(end, O, 13), a ?? 'A', { bold: true }))
    const radius = q.get('r')
    if (radius) shapes.push(text([O[0] + 38, O[1] - 30], radius, { color: ACCENT }))
  }
  return shapes
}

function angle(q: Params): Shape[] {
  const deg = Math.min(170, Math.max(10, num(q.get('deg'), 40)))
  const wide = deg > 90
  const O: Pt = [wide ? 200 : 60, 175]
  const first: Pt = [O[0] + (wide ? 105 : 215), O[1]]
  const second: Pt = [O[0] + (wide ? 150 : 200) * Math.cos(rad(deg)), O[1] - (wide ? 150 : 200) * Math.sin(rad(deg))]
  const [a, o, b] = names(q.get('p'), ['A', 'O', 'B'])
  const label = q.get('label') ?? `${deg}°`
  return [
    { t: 'line', a: O, b: first }, { t: 'line', a: O, b: second }, arc(O, 44, 0, deg),
    text([O[0] + 70 * Math.cos(rad(deg / 2)), O[1] - 70 * Math.sin(rad(deg / 2))], label, { color: ACCENT }),
    text([first[0] + 12, first[1] + 4], a ?? 'A', { bold: true }), text([O[0] - 4, O[1] + 18], o ?? 'O', { bold: true }),
    text(away(second, O, 14), b ?? 'B', { bold: true }),
  ]
}

function parallels(q: Params): Shape[] {
  const upper: Pt = [136.8, 75]
  const lower: Pt = [173.2, 150]
  const highlight = new Set(list(q.get('hl')))
  const around: Pt[] = [[-24, -16], [22, -22], [26, 16], [-22, 22]]
  const shapes: Shape[] = [
    { t: 'line', a: [20, 75], b: [300, 75] }, { t: 'line', a: [20, 150], b: [300, 150] },
    { t: 'line', a: [110, 20], b: [200, 205] },
    text([32, 62], '(d₁)', { anchor: 'start' }), text([32, 137], '(d₂)', { anchor: 'start' }), text([104, 16], '(Δ)', { anchor: 'end' }),
  ]
  ;[upper, lower].forEach((origin, row) => {
    around.forEach(([dx, dy], i) => {
      const label = String(row * 4 + i + 1)
      const hot = highlight.has(label)
      shapes.push(text([origin[0] + (dx ?? 0), origin[1] + (dy ?? 0)], label, hot ? { color: ACCENT, bold: true, size: 15 } : { color: INK }))
    })
  })
  return shapes
}

function thales(q: Params): Shape[] {
  const [A, B, C]: Pt[] = [[160, 30], [40, 190], [290, 190]]
  const t = Math.min(0.9, Math.max(0.1, num(q.get('t'), 0.4)))
  const M: Pt = [A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t]
  const N: Pt = [A[0] + (C[0] - A[0]) * t, A[1] + (C[1] - A[1]) * t]
  const [a, b, c, m, n] = names(q.get('p'), ['A', 'B', 'C', 'M', 'N'])
  const center = centroid([A, B, C])
  return [
    { t: 'poly', pts: [A, B, C], fill: SOFT }, { t: 'line', a: M, b: N, color: ACCENT, w: 2.5 },
    { t: 'circle', c: M, r: 3, fill: INK }, { t: 'circle', c: N, r: 3, fill: INK },
    vertex(A, center, a ?? 'A'), vertex(B, center, b ?? 'B'), vertex(C, center, c ?? 'C'),
    text(away(M, center, 15), m ?? 'M', { bold: true }), text(away(N, center, 15), n ?? 'N', { bold: true }),
    ...side(A, M, [center[0] + 30, center[1]], q.get('am') ?? undefined), ...side(M, B, [center[0] + 30, center[1]], q.get('mb') ?? undefined),
    ...side(A, N, [center[0] - 30, center[1]], q.get('an') ?? undefined), ...side(N, C, [center[0] - 30, center[1]], q.get('nc') ?? undefined),
    ...side(M, N, [center[0], center[1] + 90], q.get('mn') ?? undefined), ...side(B, C, [center[0], center[1] - 90], q.get('bc') ?? undefined),
  ]
}

function numberline(q: Params): Shape[] {
  const from = Math.round(num(q.get('from'), -5))
  const to = Math.max(from + 2, Math.round(num(q.get('to'), 5)))
  const step = to - from > 12 ? 5 : 1
  const x = (value: number): number => 30 + ((value - from) / (to - from)) * 260
  const y = 115
  const shapes: Shape[] = [
    { t: 'line', a: [14, y], b: [306, y] },
    { t: 'poly', pts: [[306, y], [297, y - 5], [297, y + 5]], fill: INK },
    { t: 'poly', pts: [[14, y], [23, y - 5], [23, y + 5]], fill: INK },
  ]
  for (let v = from; v <= to; v += 1) {
    shapes.push({ t: 'line', a: [x(v), y - 6], b: [x(v), y + 6] })
    if (v % step === 0) shapes.push(text([x(v), y + 24], String(v).replace('-', '−'), { size: 12, bold: v === 0 }))
  }
  for (const item of list(q.get('pts'))) {
    const [value, label] = item.split(':')
    const v = Number(value)
    if (!Number.isFinite(v) || v < from || v > to) continue
    shapes.push({ t: 'circle', c: [x(v), y], r: 5, fill: ACCENT }, text([x(v), y - 18], label ?? '', { bold: true, color: ACCENT }))
  }
  return shapes
}

function graph(q: Params): Shape[] {
  const s = 20
  const O: Pt = [160, 110]
  const px = (v: number): number => O[0] + v * s
  const py = (v: number): number => O[1] - v * s
  const shapes: Shape[] = []
  for (let v = -7; v <= 7; v += 1) shapes.push({ t: 'line', a: [px(v), 8], b: [px(v), 212], color: '#e2e8f0', w: 1 })
  for (let v = -5; v <= 5; v += 1) shapes.push({ t: 'line', a: [10, py(v)], b: [310, py(v)], color: '#e2e8f0', w: 1 })
  shapes.push({ t: 'line', a: [10, O[1]], b: [310, O[1]] }, { t: 'line', a: [O[0], 8], b: [O[0], 212] })
  for (let v = -7; v <= 7; v += 1) if (v) shapes.push(text([px(v), O[1] + 13], String(v).replace('-', '−'), { size: 9 }))
  for (let v = -5; v <= 5; v += 1) if (v) shapes.push(text([O[0] - 9, py(v)], String(v).replace('-', '−'), { size: 9, anchor: 'end' }))
  const a = num(q.get('a'), 1)
  const b = num(q.get('b'), 0)
  const lo = a === 0 ? -7 : Math.max(-7, Math.min((-5.4 - b) / a, (5.4 - b) / a))
  const hi = a === 0 ? 7 : Math.min(7, Math.max((-5.4 - b) / a, (5.4 - b) / a))
  shapes.push({ t: 'line', a: [px(lo), py(a * lo + b)], b: [px(hi), py(a * hi + b)], color: ACCENT, w: 2.5 })
  const formula = q.get('f')
  if (formula) shapes.push(text([18, 22], formula, { anchor: 'start', color: ACCENT, bold: true }))
  for (const item of list(q.get('pts'))) {
    const [vx, vy, label] = item.split(':')
    const [X, Y] = [Number(vx), Number(vy)]
    if (!Number.isFinite(X) || !Number.isFinite(Y)) continue
    shapes.push({ t: 'circle', c: [px(X), py(Y)], r: 4, fill: INK })
    if (label) shapes.push(text([px(X) + 12, py(Y) - 10], label, { bold: true }))
  }
  return shapes
}

function barchart(q: Params): Shape[] {
  const values = list(q.get('v')).map(Number).filter((v) => Number.isFinite(v) && v >= 0)
  if (!values.length) return []
  const labels = list(q.get('l'))
  const top = Math.max(...values, 1)
  const width = 260 / values.length
  const shapes: Shape[] = [{ t: 'line', a: [30, 190], b: [310, 190] }, { t: 'line', a: [30, 20], b: [30, 190] }]
  values.forEach((v, i) => {
    const h = (v / top) * 150
    const left = 40 + i * width
    shapes.push(
      { t: 'poly', pts: [[left, 190], [left, 190 - h], [left + width * 0.7, 190 - h], [left + width * 0.7, 190]], fill: '#93c5fd' },
      text([left + width * 0.35, 190 - h - 9], String(v), { size: 12, bold: true }),
      text([left + width * 0.35, 207], labels[i] ?? '', { size: 12 }),
    )
  })
  return shapes
}

function symmetry(q: Params): Shape[] {
  const left: Pt[] = [[105, 40], [45, 150], [130, 180]]
  const right: Pt[] = left.map((p) => [320 - p[0], p[1]] as Pt)
  const [a, b, c] = names(q.get('p'), ['A', 'B', 'C'])
  const center = centroid(left)
  const mirror = centroid(right)
  const labels = [a ?? 'A', b ?? 'B', c ?? 'C']
  return [
    { t: 'line', a: [160, 10], b: [160, 210], dash: true, color: ACCENT },
    text([172, 20], '(d)', { anchor: 'start', color: ACCENT }),
    { t: 'poly', pts: left, fill: SOFT }, { t: 'poly', pts: right, fill: '#ffedd5' },
    ...left.map((p, i): Shape => ({ t: 'line', a: p, b: right[i] ?? p, dash: true, color: '#94a3b8', w: 1 })),
    ...left.map((p, i) => vertex(p, center, labels[i] ?? '')),
    ...right.map((p, i) => vertex(p, mirror, `${labels[i] ?? ''}'`)),
  ]
}

const BUILDERS: Record<(typeof FIGURE_NAMES)[number], (q: Params) => Shape[]> = {
  triangle, 'right-triangle': rightTriangle, trig, rectangle, square, parallelogram, circle, angle,
  parallels, thales, numberline, graph, barchart, symmetry,
}

export const isFigure = (name: string): name is (typeof FIGURE_NAMES)[number] => (FIGURE_NAMES as readonly string[]).includes(name)

/** Les formes d'une figure ; une liste vide si le nom est inconnu. */
export function buildFigure(name: string, query: string): Shape[] {
  return isFigure(name) ? BUILDERS[name](new URLSearchParams(query)) : []
}

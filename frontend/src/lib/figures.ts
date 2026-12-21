/**
 * Figures de géométrie dessinées par le code, appelées depuis une leçon par
 * `![texte](fig:triangle?p=A,B,C&ab=5&bc=7)`. Aucune image n'est envoyée et aucun HTML n'est lu :
 * chaque figure est une liste de formes simples (traits, polygones, textes) affichées par Vue.
 */
export type Pt = [number, number]
export type Shape =
  | { t: 'poly'; pts: Pt[]; fill?: string }
  | { t: 'line'; a: Pt; b: Pt; dash?: boolean; color?: string; w?: number }
  | { t: 'path'; d: string; color?: string; fill?: string; dash?: boolean; w?: number }
  | { t: 'circle'; c: Pt; r: number; fill?: string }
  | { t: 'text'; at: Pt; text: string; anchor?: 'start' | 'middle' | 'end'; color?: string; size?: number; bold?: boolean }

export const FIGURE_WIDTH = 320
export const FIGURE_HEIGHT = 220
export const FIGURE_NAMES = [
  'triangle', 'right-triangle', 'trig', 'rectangle', 'square', 'parallelogram', 'circle', 'angle',
  'parallels', 'thales', 'numberline', 'graph', 'barchart', 'symmetry',
  'plane', 'tree', 'histogram', 'boxplot', 'venn', 'pie', 'pythagoras', 'shadow', 'solid',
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
  const diagonals: Shape[] = q.get('diag') !== null
    ? [{ t: 'line', a: A, b: C, dash: true }, { t: 'line', a: B, b: D, dash: true }, { t: 'circle', c: center, r: 3, fill: INK }, text([center[0] + 4, center[1] - 9], q.get('diag') || 'O', { bold: true })]
    : []
  return [
    ...polygon([A, B, C, D], [a ?? 'A', b ?? 'B', c ?? 'C', d ?? 'D'], [...height, ...diagonals]),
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
  // Intervalles : « bas:haut:ouvertures » (inf = sans borne ; ouvertures = cc, co, oc ou oo).
  for (const item of list(q.get('iv'))) {
    const [lo, hi, kind = 'cc'] = item.split(':')
    const a = lo === '-inf' || lo === '' ? -Infinity : Number(lo)
    const b = hi === 'inf' || hi === '' ? Infinity : Number(hi)
    if (Number.isNaN(a) || Number.isNaN(b) || a > b || b < from || a > to) continue
    const start = Math.max(a, from - 0.5)
    const end = Math.min(b, to + 0.5)
    shapes.push({ t: 'line', a: [x(start), y], b: [x(end), y], color: ACCENT, w: 6 })
    for (const [bound, open] of [[a, kind[0] === 'o'], [b, kind[1] === 'o']] as const) {
      if (Number.isFinite(bound) && bound >= from && bound <= to) {
        shapes.push({ t: 'circle', c: [x(bound), y], r: 6, fill: open ? '#fff' : ACCENT })
      }
    }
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
      text([left + width * 0.35, 190 - h - 9], minus(v), { size: 12, bold: true }),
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


/* ---------- Repère, probabilités et statistiques ---------- */

const PALETTE = ['#93c5fd', '#fdba74', '#86efac', '#fca5a5', '#c4b5fd', '#fde68a']
const COLORS: Record<string, string> = { blue: '#93c5fd', orange: '#fdba74', green: '#86efac', red: '#fca5a5', violet: '#c4b5fd', yellow: '#fde68a', gray: '#cbd5e1' }
const minus = (value: number | string): string => String(value).replace('-', '−').replace(/(\d)\.(\d)/g, '$1,$2')
const arrow = (a: Pt, b: Pt, color = INK): Shape[] => {
  const n = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1
  const u: Pt = [(b[0] - a[0]) / n, (b[1] - a[1]) / n]
  const base: Pt = [b[0] - u[0] * 9, b[1] - u[1] * 9]
  return [
    { t: 'line', a, b: base, color, w: 2.2 },
    { t: 'poly', pts: [b, [base[0] - u[1] * 4.5, base[1] + u[0] * 4.5], [base[0] + u[1] * 4.5, base[1] - u[0] * 4.5]], fill: color },
  ]
}
/** Un pas de graduation lisible : 1, 2, 5, 10… */
const niceStep = (span: number, target: number): number => {
  const raw = span / target
  const power = 10 ** Math.floor(Math.log10(raw))
  const unit = raw / power
  return (unit <= 1 ? 1 : unit <= 2 ? 2 : unit <= 5 ? 5 : 10) * power
}

/** Fonctions nommées pour tracer une courbe sans jamais évaluer du texte saisi. */
function curveOf(spec: string): ((x: number) => number) | null {
  const [kind, ...rest] = spec.split(':')
  const k = rest.map(Number)
  if (k.some((v) => !Number.isFinite(v))) return null
  const [a = 1, b = 0, c = 0] = k
  if (kind === 'quad') return (x) => a * x * x + b * x + c
  if (kind === 'exp') return (x) => a * Math.exp(b * x)
  if (kind === 'ln') return (x) => (x > 0 ? a * Math.log(x) + b : Number.NaN)
  if (kind === 'inv') return (x) => (Math.abs(x) < 1e-9 ? Number.NaN : a / x + b)
  if (kind === 'cubic') return (x) => a * x * x * x + b * x * x + c * x
  return null
}


/**
 * Petite grammaire arithmétique pour tracer une courbe : nombres, x, + - * / ^, [ ] pour grouper et les fonctions
 * exp, ln, sqrt, abs, sin, cos, tan. Rien n'est jamais évalué comme du code : on lit le texte caractère par caractère.
 */
function expression(source: string): ((x: number) => number) | null {
  // Dans une adresse, « + » devient une espace : on le rétablit, et on n'écrit jamais d'espace dans une expression.
  const text = source.replace(/ /g, '+').replace(/\(/g, '[').replace(/\)/g, ']')
  let pos = 0
  type Node = (x: number) => number
  const peek = (): string => text[pos] ?? ''
  const FUNCS: Record<string, (v: number) => number> = { exp: Math.exp, ln: Math.log, sqrt: Math.sqrt, abs: Math.abs, sin: Math.sin, cos: Math.cos, tan: Math.tan }
  function sum(): Node | null {
    let left = product()
    while (left && (peek() === '+' || peek() === '-')) {
      const op = text[pos++]
      const right = product()
      if (!right) return null
      const a = left
      left = op === '+' ? (x) => a(x) + right(x) : (x) => a(x) - right(x)
    }
    return left
  }
  function product(): Node | null {
    let left = unary()
    while (left && (peek() === '*' || peek() === '/')) {
      const op = text[pos++]
      const right = unary()
      if (!right) return null
      const a = left
      left = op === '*' ? (x) => a(x) * right(x) : (x) => a(x) / right(x)
    }
    return left
  }
  // Comme en mathématiques : -x^2 vaut -(x^2), et la puissance se groupe à droite.
  function unary(): Node | null {
    if (peek() === '-') {
      pos += 1
      const inner = unary()
      return inner ? (x) => -inner(x) : null
    }
    return power()
  }
  function power(): Node | null {
    const base = atom()
    if (base && peek() === '^') {
      pos += 1
      const exponent = unary()
      if (!exponent) return null
      return (x) => base(x) ** exponent(x)
    }
    return base
  }
  function atom(): Node | null {
    if (peek() === '[') {
      pos += 1
      const inner = sum()
      if (!inner || peek() !== ']') return null
      pos += 1
      return inner
    }
    const number = /^\d+(\.\d+)?/.exec(text.slice(pos))
    if (number) {
      pos += number[0].length
      const value = Number(number[0])
      return () => value
    }
    const word = /^[a-z]+/.exec(text.slice(pos))
    if (!word) return null
    pos += word[0].length
    if (word[0] === 'x') return (x) => x
    if (word[0] === 'pi') return () => Math.PI
    if (word[0] === 'e') return () => Math.E
    const fn = FUNCS[word[0]]
    if (!fn || peek() !== '[') return null
    const inner = atom()
    return inner ? (x) => fn(inner(x)) : null
  }
  const tree = sum()
  return tree && pos === text.length ? tree : null
}

function plane(q: Params): Shape[] {
  const [x0, x1] = (q.get('x') ?? '-5:5').split(':').map(Number) as [number, number]
  const [y0, y1] = (q.get('y') ?? '-4:4').split(':').map(Number) as [number, number]
  const xmin = Number.isFinite(x0) ? x0 : -5
  const xmax = Number.isFinite(x1) && x1 > xmin ? x1 : xmin + 10
  const ymin = Number.isFinite(y0) ? y0 : -4
  const ymax = Number.isFinite(y1) && y1 > ymin ? y1 : ymin + 8
  // Une figure de géométrie garde le même pas sur les deux axes (`eq=1`) ; un graphique de fonction remplit le cadre.
  // La zone utile laisse de la place aux graduations à gauche et en bas.
  const [areaLeft, areaTop, areaW, areaH] = [44, 14, 262, 176]
  const fit = Math.min(areaW / (xmax - xmin), areaH / (ymax - ymin))
  const sx = q.get('eq') !== null ? fit : areaW / (xmax - xmin)
  const sy = q.get('eq') !== null ? fit : areaH / (ymax - ymin)
  const left = areaLeft + (areaW - (xmax - xmin) * sx) / 2
  const bottom = areaTop + areaH - (areaH - (ymax - ymin) * sy) / 2
  const px = (v: number): number => left + (v - xmin) * sx
  const py = (v: number): number => bottom - (v - ymin) * sy
  const shapes: Shape[] = []
  const stepX = niceStep(xmax - xmin, 10)
  const stepY = niceStep(ymax - ymin, 8)
  // `bare=1` : une construction de géométrie sans grille, sans axes ni graduations.
  const bare = q.get('bare') !== null
  if (!bare) for (let v = Math.ceil(xmin / stepX) * stepX; v <= xmax + 1e-9; v += stepX) shapes.push({ t: 'line', a: [px(v), py(ymin)], b: [px(v), py(ymax)], color: '#e2e8f0', w: 1 })
  if (!bare) for (let v = Math.ceil(ymin / stepY) * stepY; v <= ymax + 1e-9; v += stepY) shapes.push({ t: 'line', a: [px(xmin), py(v)], b: [px(xmax), py(v)], color: '#e2e8f0', w: 1 })
  const axisX = Math.min(Math.max(0, ymin), ymax)
  const axisY = Math.min(Math.max(0, xmin), xmax)
  if (!bare) {
    shapes.push(...arrow([px(xmin) - 4, py(axisX)], [px(xmax) + 6, py(axisX)]), ...arrow([px(axisY), py(ymin) + 4], [px(axisY), py(ymax) - 6]))
    for (let v = Math.ceil(xmin / stepX) * stepX; v <= xmax + 1e-9; v += stepX) if (Math.abs(v) > 1e-9) shapes.push(text([px(v), py(axisX) + 13], minus(+v.toFixed(2)), { size: 9 }))
    for (let v = Math.ceil(ymin / stepY) * stepY; v <= ymax + 1e-9; v += stepY) if (Math.abs(v) > 1e-9) shapes.push(text([px(axisY) - 7, py(v)], minus(+v.toFixed(2)), { size: 9, anchor: 'end' }))
    if (xmin <= 0 && ymin <= 0) shapes.push(text([px(0) - 7, py(0) + 12], 'O', { size: 10 }))
    const [nameX = 'x', nameY = 'y'] = (q.get('axes') ?? '').split(',')
    shapes.push(text([px(xmax) - 2, py(axisX) - 10], nameX || 'x', { size: 11, anchor: 'end', color: ACCENT }), text([px(axisY) + 8, py(ymax) + 2], nameY || 'y', { size: 11, anchor: 'start', color: ACCENT }))
  }

  const named = new Map<string, Pt>()
  for (const item of list(q.get('pts'))) {
    const [label, vx, vy] = item.split(':')
    const [X, Y] = [Number(vx), Number(vy)]
    if (label && Number.isFinite(X) && Number.isFinite(Y)) named.set(label, [px(X), py(Y)])
  }
  const at = (label: string | undefined): Pt | undefined => (label === 'O' && !named.has('O') ? [px(0), py(0)] : named.get(label ?? ''))
  // `dom=a:b` restreint les courbes à un intervalle (un domaine de définition qui n'est pas tout ℝ).
  const [domLo, domHi] = q.get('dom') ? (q.get('dom') ?? '').split(':').map(Number) : [Number.NaN, Number.NaN]
  const lo = Math.max(xmin, Number.isFinite(domLo) ? (domLo as number) : xmin)
  const hi = Math.min(xmax, Number.isFinite(domHi) ? (domHi as number) : xmax)
  // `fx=expression:de:à` limite une courbe à son propre intervalle (fonction définie par morceaux).
  const piece = (value: string | undefined): number | undefined => (value !== undefined && value !== '' && Number.isFinite(Number(value)) ? Number(value) : undefined)
  const curves = [
    ...list(q.get('f')).map((item) => ({ fn: curveOf(item), from: undefined, to: undefined })),
    ...(q.get('fx') ?? '').split(';').filter(Boolean).map((item) => {
      const [source = '', from, to] = item.split(':')
      return { fn: expression(source), from: piece(from), to: piece(to) }
    }),
  ]
  for (const { fn, from, to } of curves) {
    if (!fn) continue
    let d = ''
    let pen = false
    const start = Math.max(lo, from ?? lo)
    const end = Math.min(hi, to ?? hi)
    if (end <= start) continue
    for (let i = 0; i <= 160; i += 1) {
      const x = start + ((end - start) * i) / 160
      const y = fn(x)
      if (!Number.isFinite(y) || y < ymin - 0.2 || y > ymax + 0.2) { pen = false; continue }
      d += `${pen ? 'L' : 'M'} ${px(x).toFixed(1)} ${py(y).toFixed(1)} `
      pen = true
    }
    if (d) shapes.push({ t: 'path', d: d.trim(), color: ACCENT })
  }
  for (const item of list(q.get('line'))) {
    const [a, b] = item.split(':').map(Number) as [number, number]
    if (!Number.isFinite(a) || !Number.isFinite(b)) continue
    const from = Math.max(xmin, a === 0 ? xmin : Math.min((ymin - b) / a, (ymax - b) / a))
    const to = Math.min(xmax, a === 0 ? xmax : Math.max((ymin - b) / a, (ymax - b) / a))
    shapes.push({ t: 'line', a: [px(from), py(a * from + b)], b: [px(to), py(a * to + b)], color: ACCENT, w: 2.2 })
  }
  for (const polygon of (q.get('fill') ?? '').split('|').filter(Boolean)) {
    const corners = polygon.split(';').map((pair) => pair.split(':').map(Number) as [number, number]).filter(([X, Y]) => Number.isFinite(X) && Number.isFinite(Y)).map(([X, Y]): Pt => [px(X), py(Y)])
    if (corners.length >= 3) shapes.push({ t: 'poly', pts: corners, fill: 'rgba(147,197,253,0.45)' })
  }
  for (const item of list(q.get('circle'))) {
    const [cx, cy, r] = item.split(':').map(Number) as [number, number, number]
    if ([cx, cy, r].every(Number.isFinite)) shapes.push({ t: 'circle', c: [px(cx), py(cy)], r: r * sx, fill: 'none' })
  }
  const poly = (q.get('poly') ?? '').split('-').map((label) => at(label)).filter((p): p is Pt => !!p)
  if (poly.length >= 3) shapes.push({ t: 'poly', pts: poly, fill: SOFT })
  // Les droites pointillées (asymptotes, axes de symétrie) passent par-dessus un polygone coloré.
  for (const item of list(q.get('asym'))) {
    const [kind, v1, v2] = item.split(':')
    const [a, b] = [Number(v1), Number(v2)]
    const dashed = { dash: true, color: '#64748b', w: 1.6 } as const
    if (kind === 'v' && Number.isFinite(a)) shapes.push({ t: 'line', a: [px(a), py(ymin)], b: [px(a), py(ymax)], ...dashed })
    if (kind === 'h' && Number.isFinite(a)) shapes.push({ t: 'line', a: [px(xmin), py(a)], b: [px(xmax), py(a)], ...dashed })
    if (kind === 's' && Number.isFinite(a) && Number.isFinite(b) && a !== 0) {
      const from = Math.max(xmin, Math.min((ymin - b) / a, (ymax - b) / a))
      const to = Math.min(xmax, Math.max((ymin - b) / a, (ymax - b) / a))
      shapes.push({ t: 'line', a: [px(from), py(a * from + b)], b: [px(to), py(a * to + b)], ...dashed })
    }
  }
  for (const item of list(q.get('seg'))) {
    const [a, b] = item.split('-').map(at)
    if (a && b) shapes.push({ t: 'line', a, b, color: INK, w: 2 })
  }
  for (const item of list(q.get('dash'))) {
    const [a, b] = item.split('-').map(at)
    if (a && b) shapes.push({ t: 'line', a, b, dash: true, color: '#64748b', w: 1.5 })
  }
  for (const item of list(q.get('vec'))) {
    const [a, b] = item.split('>').map(at)
    if (a && b) shapes.push(...arrow(a, b, ACCENT))
  }
  // `path=x:y;x:y;…` trace une ligne brisée (escalier d'une suite) ; `hl=` la même en gras et en couleur ;
  // `dot=x:y,…` et `open=x:y,…` posent un point plein ou vide, sans nom.
  const polyline = (value: string | null): Pt[][] =>
    (value ?? '').split('|').filter(Boolean).map((chain) => chain.split(';').map((pair) => pair.split(':').map(Number) as [number, number]).filter(([X, Y]) => Number.isFinite(X) && Number.isFinite(Y)).map(([X, Y]): Pt => [px(X), py(Y)]))
  for (const chain of polyline(q.get('path'))) for (let i = 1; i < chain.length; i += 1) shapes.push({ t: 'line', a: chain[i - 1] as Pt, b: chain[i] as Pt, color: INK, w: 1.6 })
  for (const chain of polyline(q.get('hl'))) for (let i = 1; i < chain.length; i += 1) shapes.push({ t: 'line', a: chain[i - 1] as Pt, b: chain[i] as Pt, color: ACCENT, w: 5 })
  for (const [key, fill] of [['dot', INK], ['open', '#fff']] as const) {
    for (const item of list(q.get(key))) {
      const [X, Y] = item.split(':').map(Number) as [number, number]
      if (Number.isFinite(X) && Number.isFinite(Y)) shapes.push({ t: 'circle', c: [px(X), py(Y)], r: 4, fill })
    }
  }
  for (const [label, p] of named) {
    shapes.push({ t: 'circle', c: p, r: 3.5, fill: INK }, text([p[0] + 11, p[1] - 9], label, { bold: true }))
  }
  for (const item of (q.get('lbl') ?? '').split(';').filter(Boolean)) {
    const [vx, vy, label] = item.split(':')
    const [X, Y] = [Number(vx), Number(vy)]
    if (label && Number.isFinite(X) && Number.isFinite(Y)) shapes.push(text([px(X), py(Y)], label, { color: ACCENT, bold: true, size: 12 }))
  }
  return shapes
}

/** Arbre de probabilités : `a` = branches du premier niveau, `b` = branches du second, une liste par nœud, séparées par « | ». */
function tree(q: Params): Shape[] {
  const branches = (value: string | null): [string, string][] =>
    list(value).map((item) => {
      const [name = '', prob = ''] = item.split(':')
      return [name, prob]
    })
  const first = branches(q.get('a'))
  if (!first.length) return []
  const seconds = (q.get('b') ?? '').split('|').map((part) => branches(part))
  const results = list(q.get('res'))
  const root: Pt = [22, 110]
  const shapes: Shape[] = [{ t: 'circle', c: root, r: 4, fill: INK }]
  const hasSecond = seconds.some((s) => s.length)
  const x1 = hasSecond ? 118 : 200
  const x2 = 212
  const rows = first.map((_, i) => (hasSecond ? 110 + (i - (first.length - 1) / 2) * (first.length > 2 ? 62 : 84) : 110 + (i - (first.length - 1) / 2) * 56))
  let leaf = 0
  first.forEach(([name, prob], i) => {
    const node: Pt = [x1, rows[i] ?? 110]
    shapes.push({ t: 'line', a: root, b: node }, { t: 'circle', c: node, r: 4, fill: INK })
    shapes.push(text([(root[0] + node[0]) / 2 - 4, ((root[1] + node[1]) / 2) - (node[1] < root[1] ? 12 : -4) - (node[1] === root[1] ? 10 : 0)], prob, { size: 12, color: ACCENT }))
    shapes.push(text([node[0] + (hasSecond ? 0 : 18), node[1] - (hasSecond ? 11 : -4)], name, { bold: true, size: 13, anchor: hasSecond ? 'middle' : 'start' }))
    const kids = seconds[i] ?? []
    kids.forEach(([kidName, kidProb], j) => {
      const spread = kids.length > 2 ? 26 : 22
      const end: Pt = [x2, node[1] + (j - (kids.length - 1) / 2) * spread * 1.6]
      shapes.push({ t: 'line', a: node, b: end }, { t: 'circle', c: end, r: 3.5, fill: INK })
      shapes.push(text([(node[0] + end[0]) / 2 + 2, (node[1] + end[1]) / 2 + (end[1] < node[1] ? -8 : 15) - (end[1] === node[1] ? 8 : 0)], kidProb, { size: 11, color: ACCENT }))
      const tail = results[leaf] ? `${name}${kidName} : ${results[leaf]}` : `${name}${kidName}`
      shapes.push(text([end[0] + 9, end[1]], tail, { size: 12, anchor: 'start', bold: true }))
      leaf += 1
    })
  })
  return shapes
}

function histogram(q: Params): Shape[] {
  const edges = list(q.get('e')).map(Number)
  const values = list(q.get('v')).map(Number)
  if (edges.length < 2 || values.length !== edges.length - 1 || ![...edges, ...values].every(Number.isFinite)) return []
  const widths = values.map((_, i) => (edges[i + 1] ?? 0) - (edges[i] ?? 0))
  if (widths.some((w) => w <= 0)) return []
  const unequal = widths.some((w) => Math.abs(w - (widths[0] ?? 1)) > 1e-9)
  const heights = values.map((v, i) => (unequal ? v / (widths[i] ?? 1) : v))
  const top = Math.max(...heights, 1)
  const first = edges[0] ?? 0
  const span = (edges[edges.length - 1] ?? 1) - first
  const X = (v: number): number => 40 + ((v - first) / span) * 262
  const base = 182
  const shapes: Shape[] = [{ t: 'line', a: [40, base], b: [306, base] }, { t: 'line', a: [40, 26], b: [40, base] }]
  values.forEach((v, i) => {
    const h = ((heights[i] ?? 0) / top) * 128
    const l = X(edges[i] ?? 0)
    const r = X(edges[i + 1] ?? 0)
    shapes.push({ t: 'poly', pts: [[l, base], [l, base - h], [r, base - h], [r, base]], fill: PALETTE[i % 2] ?? '#93c5fd' }, text([(l + r) / 2, base - h - 7], String(v), { size: 12, bold: true }))
  })
  const step = edges.length > 8 ? 2 : 1
  edges.forEach((e, i) => { if (i % step === 0) shapes.push({ t: 'line', a: [X(e), base], b: [X(e), base + 4] }, text([X(e), base + 17], minus(e), { size: 10 })) })
  shapes.push(text([44, 12], q.get('yl') ?? (unequal ? 'effectif ÷ amplitude' : 'effectif'), { size: 11, anchor: 'start', color: ACCENT }))
  const unit = q.get('u')
  if (unit) shapes.push(text([306, base + 31], unit, { size: 10, anchor: 'end', color: ACCENT }))
  for (const [key, label, dash] of [['mean', 'x̄', false], ['med', 'Me', true]] as const) {
    const v = Number(q.get(key))
    if (q.get(key) !== null && Number.isFinite(v) && v >= first && v <= first + span) {
      shapes.push({ t: 'line', a: [X(v), 26], b: [X(v), base], color: ACCENT, dash, w: 2 }, text([X(v) + 4, 30], `${label} = ${minus(v)}`, { size: 11, anchor: 'start', color: ACCENT, bold: true }))
    }
  }
  return shapes
}

function boxplot(q: Params): Shape[] {
  const v = list(q.get('v')).map(Number)
  if (v.length !== 5 || !v.every(Number.isFinite) || v.some((n, i) => i > 0 && n < (v[i - 1] ?? 0))) return []
  const [mn = 0, q1 = 0, med = 0, q3 = 0, mx = 0] = v
  const from = Math.min(mn, Number(q.get('from') ?? mn))
  const to = Math.max(mx, Number(q.get('to') ?? mx))
  const span = to - from || 1
  const X = (value: number): number => 30 + ((value - from) / span) * 260
  const y = 100
  const shapes: Shape[] = [
    { t: 'line', a: [X(mn), y], b: [X(q1), y] }, { t: 'line', a: [X(q3), y], b: [X(mx), y] },
    { t: 'line', a: [X(mn), y - 14], b: [X(mn), y + 14] }, { t: 'line', a: [X(mx), y - 14], b: [X(mx), y + 14] },
    { t: 'poly', pts: [[X(q1), y - 28], [X(q3), y - 28], [X(q3), y + 28], [X(q1), y + 28]], fill: SOFT },
    { t: 'line', a: [X(med), y - 28], b: [X(med), y + 28], color: ACCENT, w: 3 },
  ]
  const names = ['min', 'Q₁', 'Me', 'Q₃', 'max']
  v.forEach((value, i) => {
    shapes.push(text([X(value), i % 2 ? y + 48 : y - 44], `${names[i]} = ${minus(value)}`, { size: 11, bold: true, color: i === 2 ? ACCENT : INK }))
  })
  const step = niceStep(span, 8)
  shapes.push({ t: 'line', a: [X(from), 170], b: [X(to), 170] })
  for (let t = Math.ceil(from / step) * step; t <= to + 1e-9; t += step) shapes.push({ t: 'line', a: [X(t), 166], b: [X(t), 174] }, text([X(t), 190], minus(+t.toFixed(2)), { size: 10 }))
  return shapes
}

function venn(q: Params): Shape[] {
  const [a, b] = [q.get('a') ?? 'A', q.get('b') ?? 'B']
  const A: Pt = [120, 110]
  const B: Pt = [200, 110]
  return [
    { t: 'poly', pts: [[8, 12], [312, 12], [312, 210], [8, 210]], fill: 'none' },
    { t: 'circle', c: A, r: 66, fill: 'rgba(147,197,253,0.45)' }, { t: 'circle', c: B, r: 66, fill: 'rgba(253,186,116,0.45)' },
    text([86, 36], a, { bold: true, color: ACCENT }), text([234, 36], b, { bold: true, color: ACCENT }),
    text([88, 114], q.get('na') ?? '', { size: 16, bold: true }), text([160, 114], q.get('nab') ?? '', { size: 16, bold: true }),
    text([232, 114], q.get('nb') ?? '', { size: 16, bold: true }), text([284, 198], q.get('nout') ?? '', { size: 14, bold: true, anchor: 'end' }),
    text([18, 28], 'Ω', { size: 15, anchor: 'start', bold: true }),
  ]
}

function pie(q: Params): Shape[] {
  const values = list(q.get('v')).map(Number)
  const labels = list(q.get('l'))
  if (!values.length || !values.every((n) => Number.isFinite(n) && n >= 0)) return []
  const total = values.reduce((sum, n) => sum + n, 0)
  if (total <= 0) return []
  const C: Pt = [110, 110]
  const R = 82
  let angle = 90
  const shapes: Shape[] = []
  // `col=red,gray` fixe les couleurs (une urne de boules rouges doit se dessiner en rouge).
  const given = list(q.get('col'))
  const colour = (i: number): string => COLORS[given[i] ?? ''] ?? PALETTE[i % PALETTE.length] ?? '#93c5fd'
  values.forEach((value, i) => {
    const sweep = (value / total) * 360
    const from = angle
    const to = angle - sweep
    const at = (deg: number): string => `${(C[0] + R * Math.cos(rad(deg))).toFixed(1)} ${(C[1] - R * Math.sin(rad(deg))).toFixed(1)}`
    if (sweep >= 359.9) shapes.push({ t: 'circle', c: C, r: R, fill: colour(i) })
    else shapes.push({ t: 'path', d: `M ${C[0]} ${C[1]} L ${at(from)} A ${R} ${R} 0 ${sweep > 180 ? 1 : 0} 1 ${at(to)} Z`, color: '#ffffff', fill: colour(i) })
    const middle = rad((from + to) / 2)
    shapes.push(text([C[0] + R * 0.62 * Math.cos(middle), C[1] - R * 0.62 * Math.sin(middle)], `${Math.round((value / total) * 100)} %`, { size: 11, bold: true }))
    shapes.push({ t: 'poly', pts: [[216, 40 + i * 24], [228, 40 + i * 24], [228, 52 + i * 24], [216, 52 + i * 24]], fill: colour(i) })
    shapes.push(text([234, 47 + i * 24], labels[i] ?? '', { size: 12, anchor: 'start' }))
    angle = to
  })
  return shapes
}

function pythagoras(q: Params): Shape[] {
  const C: Pt = [130, 120]
  const B: Pt = [190, 120]
  const A: Pt = [130, 75]
  const [a, b, c] = names(q.get('p'), ['A', 'B', 'C'])
  const sq = (pts: Pt[], fill: string, label: string | null): Shape[] => [{ t: 'poly', pts, fill }, ...(label ? [text(centroid(pts), label, { size: 13, bold: true, color: ACCENT })] : [])]
  const outward: Pt = [45, -60]
  return [
    ...sq([C, B, [190, 180], [130, 180]], '#dbeafe', q.get('sa')), ...sq([C, A, [85, 75], [85, 120]], '#dcfce7', q.get('sb')),
    ...sq([A, B, [B[0] + outward[0], B[1] + outward[1]], [A[0] + outward[0], A[1] + outward[1]]], '#ffedd5', q.get('sc')),
    { t: 'poly', pts: [A, B, C], fill: SOFT }, rightMark(C, [1, 0], [0, -1], 10),
    text([A[0] + 12, A[1] + 16], a ?? 'A', { bold: true, size: 12 }), text([B[0] - 14, B[1] - 6], b ?? 'B', { bold: true, size: 12 }), text([C[0] + 22, C[1] - 8], c ?? 'C', { bold: true }),
  ]
}

function shadow(q: Params): Shape[] {
  const ground = 186
  // `r` = hauteur / ombre : les rayons du soleil suivent la même pente pour les deux objets.
  const ratio = Math.min(2.5, Math.max(0.4, num(q.get('r'), 0.75)))
  const treeShadow = Math.min(170, 120 / ratio)
  const stakeShadow = 45 / ratio
  const ray = (top: Pt, end: Pt): Shape => ({ t: 'line', a: top, b: end, dash: true, color: '#f59e0b', w: 1.8 })
  return [
    { t: 'line', a: [10, ground], b: [310, ground], w: 2.5 },
    { t: 'line', a: [34, ground], b: [34, ground - 120], color: '#15803d', w: 7 }, { t: 'circle', c: [34, ground - 130], r: 22, fill: '#bbf7d0' },
    { t: 'line', a: [34, ground], b: [34 + treeShadow, ground], color: '#64748b', w: 5 }, ray([34, ground - 120], [34 + treeShadow, ground]),
    text([27, ground - 60], q.get('h1') ?? '', { anchor: 'end', color: ACCENT, bold: true }), text([34 + treeShadow / 2, ground + 16], q.get('s1') ?? '', { color: ACCENT, bold: true }),
    { t: 'line', a: [232, ground], b: [232, ground - 45], color: '#92400e', w: 5 }, ray([232, ground - 45], [232 + stakeShadow, ground]),
    { t: 'line', a: [232, ground], b: [232 + stakeShadow, ground], color: '#64748b', w: 5 },
    text([220, ground - 22], q.get('h2') ?? '', { anchor: 'end', color: ACCENT, bold: true }), text([232 + stakeShadow / 2, ground + 16], q.get('s2') ?? '', { color: ACCENT, bold: true }),
    text([114, 30], q.get('t1') ?? '', { bold: true }), text([262, 100], q.get('t2') ?? '', { bold: true }),
  ]
}

/** Solides usuels : arêtes cachées en pointillés, hauteur et rayon en pointillés, mesures en orange. */
function solid(q: Params): Shape[] {
  const kind = q.get('k') ?? 'cylinder'
  const label = (at: Pt, key: string, extra: Partial<Extract<Shape, { t: 'text' }>> = {}): Shape[] => {
    const value = q.get(key)
    return value ? [text(at, value, { color: ACCENT, bold: true, ...extra })] : []
  }
  const dashed = (a: Pt, b: Pt, color = ACCENT): Shape => ({ t: 'line', a, b, dash: true, color, w: 1.8 })
  const half = (cx: number, y: number, rx: number, ry: number, front: boolean): string =>
    `M ${cx - rx} ${y} A ${rx} ${ry} 0 0 ${front ? 0 : 1} ${cx + rx} ${y}`
  const stroke = { color: INK }
  const hidden = { color: INK, dash: true, w: 1.6 }
  const cx = 160
  if (kind === 'cone') {
    const apex: Pt = [cx, 26]
    const [rx, ry, y] = [70, 18, 170]
    return [
      { t: 'path', d: `M ${cx} 26 L ${cx - rx} ${y} A ${rx} ${ry} 0 0 0 ${cx + rx} ${y} Z`, fill: SOFT, color: 'none' },
      { t: 'path', d: `M ${cx - rx} ${y} L ${cx} 26 L ${cx + rx} ${y}`, ...stroke },
      { t: 'path', d: half(cx, y, rx, ry, true), ...stroke }, { t: 'path', d: half(cx, y, rx, ry, false), ...hidden },
      dashed(apex, [cx, y]), dashed([cx, y], [cx + rx, y]), { t: 'circle', c: [cx, y], r: 2.5, fill: INK },
      ...label([cx + 12, 128], 'h', { anchor: 'start' }), ...label([cx + rx + 8, y - 8], 'r', { anchor: 'start' }), ...label([cx + 58, 86], 'l', { anchor: 'start' }),
    ]
  }
  if (kind === 'sphere') {
    const [x, y, r] = [cx, 110, 80]
    return [
      { t: 'circle', c: [x, y], r, fill: SOFT },
      { t: 'path', d: half(x, y, r, 22, true), ...stroke, w: 1.6 }, { t: 'path', d: half(x, y, r, 22, false), ...hidden },
      dashed([x, y], [x + r, y]), { t: 'circle', c: [x, y], r: 2.5, fill: INK },
      ...label([x + r / 2, y + 11], 'r'),
    ]
  }
  if (kind === 'cuboid' || kind === 'cube') {
    const a = q.get('a')
    const same = kind === 'cube'
    const pick = (key: string): string | null => (same ? a : q.get(key))
    const [fl, fr, bl, br]: Pt[] = [[50, 90], [190, 90], [110, 50], [250, 50]]
    const down: Pt = [0, 100]
    const add = (p: Pt, d: Pt): Pt => [p[0] + d[0], p[1] + d[1]]
    const front: Pt[] = [fl, fr, add(fr, down), add(fl, down)]
    const mark = (at: Pt, key: string, extra: Partial<Extract<Shape, { t: 'text' }>> = {}): Shape[] => {
      const value = pick(key)
      return value ? [text(at, value, { color: ACCENT, bold: true, ...extra })] : []
    }
    return [
      { t: 'poly', pts: [fl, fr, br, bl], fill: '#dbeafe' }, { t: 'poly', pts: [fr, br, add(br, down), add(fr, down)], fill: '#bfdbfe' }, { t: 'poly', pts: front, fill: SOFT },
      { t: 'line', a: add(fl, down), b: add(bl, down), ...hidden }, { t: 'line', a: add(bl, down), b: bl, ...hidden }, { t: 'line', a: add(bl, down), b: add(br, down), ...hidden },
      ...mark([120, 206], 'a'), ...mark([36, 140], 'c', { anchor: 'end' }), ...mark([246, 178], 'b', { anchor: 'start' }),
    ]
  }
  if (kind === 'pyramid') {
    const [f1, f2, b2, b1, top]: Pt[] = [[70, 170], [210, 170], [260, 140], [120, 140], [165, 30]]
    const base: Pt = [165, 155]
    return [
      { t: 'poly', pts: [top, f2, b2], fill: '#bfdbfe' }, { t: 'poly', pts: [top, f1, f2], fill: SOFT },
      { t: 'line', a: top, b: b1, ...hidden }, { t: 'line', a: b1, b: f1, ...hidden }, { t: 'line', a: b1, b: b2, ...hidden },
      dashed(top, base), { t: 'circle', c: base, r: 2.5, fill: INK },
      ...label([base[0] - 8, 124], 'h', { anchor: 'end' }), ...label([140, 188], 'a'), ...label([224, 80], 'l', { anchor: 'start' }),
    ]
  }
  const [rx, ry, top, bottom] = [60, 16, 50, 170]
  return [
    { t: 'path', d: `M ${cx - rx} ${top} L ${cx - rx} ${bottom} A ${rx} ${ry} 0 0 0 ${cx + rx} ${bottom} L ${cx + rx} ${top} A ${rx} ${ry} 0 0 0 ${cx - rx} ${top} Z`, fill: SOFT, color: 'none' },
    { t: 'path', d: `M ${cx - rx} ${top} L ${cx - rx} ${bottom} M ${cx + rx} ${top} L ${cx + rx} ${bottom}`, ...stroke },
    { t: 'path', d: half(cx, top, rx, ry, true), ...stroke }, { t: 'path', d: half(cx, top, rx, ry, false), ...stroke },
    { t: 'path', d: half(cx, bottom, rx, ry, true), ...stroke }, { t: 'path', d: half(cx, bottom, rx, ry, false), ...hidden },
    dashed([cx, top], [cx, bottom]), dashed([cx, top], [cx + rx, top]), { t: 'circle', c: [cx, top], r: 2.5, fill: INK },
    ...label([cx + 12, 112], 'h', { anchor: 'start' }), ...label([cx + rx / 2, top - 22], 'r'),
  ]
}

const BUILDERS: Record<(typeof FIGURE_NAMES)[number], (q: Params) => Shape[]> = {
  triangle, 'right-triangle': rightTriangle, trig, rectangle, square, parallelogram, circle, angle,
  parallels, thales, numberline, graph, barchart, symmetry, plane, tree, histogram, boxplot, venn, pie, pythagoras, shadow, solid,
}

export const isFigure = (name: string): name is (typeof FIGURE_NAMES)[number] => (FIGURE_NAMES as readonly string[]).includes(name)

/** Les formes d'une figure ; une liste vide si le nom est inconnu. */
export function buildFigure(name: string, query: string): Shape[] {
  return isFigure(name) ? BUILDERS[name](new URLSearchParams(query)) : []
}

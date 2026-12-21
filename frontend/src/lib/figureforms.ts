/**
 * Les formulaires de l'outil « Figure » de l'éditeur : l'enseignant remplit des cases (noms des points,
 * longueurs, valeurs) et voit la figure se dessiner ; le formulaire écrit l'appel de figure
 * (`fig:triangle?p=A,B,C&ab=5`) et sait le relire pour modifier une figure existante.
 */
import type { FIGURE_NAMES } from './figures'

export type L = { fr: string; en: string; ar: string }
const l = (fr: string, en: string, ar: string): L => ({ fr, en, ar })

export type Row = Record<string, string>
export type Values = Record<string, string | boolean | string[] | Row[]>
type Label = L | ((values: Values) => L)

export interface Col { key: string; label: L; ph?: string; kind?: 'text' | 'number'; options?: [string, L][]; optional?: boolean; expr?: boolean }
interface Base { key: string; label: Label; hint?: L; show?: (values: Values) => boolean; virtual?: boolean }
export type Field = Base & (
  | { type: 'text'; ph?: string; def?: string; words?: string }
  | { type: 'number'; def?: string; min?: number; max?: number; step?: number }
  | { type: 'flag'; def?: boolean }
  | { type: 'names'; count: number; def: string[] }
  | { type: 'select'; def: string; options: [string, L][] }
  | { type: 'checks'; options: string[] }
  | { type: 'range'; def: [string, string] }
  | { type: 'rows'; cols: Col[]; def: Row[]; add: L; cellSep?: string; rowSep?: string; max?: number }
)
export type FieldType = Field['type']

export type Group = 'geometry' | 'plane' | 'stats' | 'proba'
export interface FigureForm {
  id: string
  name: (typeof FIGURE_NAMES)[number]
  group: Group
  title: L
  blurb: L
  fields: Field[]
  /** Paramètres fixes de la figure (par exemple `bare=1`). */
  fixed?: Record<string, string>
  /** Écritures qui ne tiennent pas dans le schéma des cases (histogramme, arbre). */
  /** Paramètres lus par `write`/`read`, qui ne sont pas des cases. */
  consumes?: string[]
  write?: (values: Values, params: Record<string, string>) => void
  read?: (query: URLSearchParams, values: Values) => void
}

/** Retire ce qui casserait une liste (virgule, deux-points…), puis protège le reste de l'adresse. */
const clean = (value: string, ...seps: string[]): string => {
  let out = value
  for (const sep of seps) out = out.replaceAll(sep, ' ')
  return out.replace(/\s+/g, ' ').trim()
}
/** Une expression de courbe écrite comme sur une calculatrice, mise sous la forme lue par le tracé (sans espace ni parenthèse). */
export function toCurve(source: string): string {
  const compact = source.replace(/\s+/g, '').replace(/\(/g, '[').replace(/\)/g, ']').replace(/,/g, '.')
  // Multiplication sous-entendue : 2x, 3[x+1], x[x-1], ][ , 2exp[x].
  return compact.replace(/(\d|x|\])(?=x|\[|exp|ln|sqrt|abs|sin|cos|tan)/g, '$1*').replace(/\](?=\d)/g, ']*').replace(/\+/g, '%2B')
}
const fromCurve = (value: string): string => value.replace(/ /g, '+').replace(/\[/g, '(').replace(/\]/g, ')')
export const encode = (value: string): string => value.replace(/[%&#+()]/g, (c) => `%${c.charCodeAt(0).toString(16).toUpperCase().padStart(2, '0')}`)
const decimal = (value: string): string => value.trim().replace(',', '.')
const isNumber = (value: string): boolean => value.trim() !== '' && Number.isFinite(Number(decimal(value)))

const names = (key: string, count: number, def: string[], label: Label): Field => ({ type: 'names', key, count, def, label })
const text = (key: string, label: Label, extra: { ph?: string; def?: string; hint?: L; words?: string; show?: (values: Values) => boolean } = {}): Field => ({ type: 'text', key, label, ...extra })
const flag = (key: string, label: Label, def = false): Field => ({ type: 'flag', key, label, def })
const num = (key: string, label: Label, def = '', extra: Partial<Extract<Field, { type: 'number' }>> = {}): Field => ({ type: 'number', key, label, def, ...extra })

/** « AB » : le nom d'un côté, d'après les noms de sommets saisis. */
const edge = (key: string, i: number, j: number, fr: string, en: string, ar: string): Field =>
  text(key, (v) => {
    const n = (v['p'] as string[] | undefined) ?? []
    const name = `${n[i] ?? '?'}${n[j] ?? '?'}`
    return l(`${fr} ${name}`, `${en} ${name}`, `${ar} ${name}`)
  }, { ph: '5 cm' })


const THREE = ['A', 'B', 'C']
const FOUR = ['A', 'B', 'C', 'D']
const nameFields = (count: number, def: string[]): Field =>
  names('p', count, def, l('Noms des sommets', 'Vertex names', 'أسماء الرؤوس'))

/* ---------- Géométrie ---------- */

const GEOMETRY: FigureForm[] = [
  {
    id: 'triangle', name: 'triangle', group: 'geometry',
    title: l('Triangle', 'Triangle', 'مثلث'), blurb: l('Triangle quelconque, avec longueurs et hauteur', 'Any triangle, with lengths and height', 'مثلث كيفي مع الأطوال والارتفاع'),
    fields: [
      nameFields(3, THREE), edge('ab', 0, 1, 'Côté', 'Side', 'الضلع'), edge('bc', 1, 2, 'Côté', 'Side', 'الضلع'), edge('ac', 2, 0, 'Côté', 'Side', 'الضلع'),
      flag('h', l('Tracer la hauteur issue du premier sommet', 'Draw the height from the first vertex', 'رسم الارتفاع الخارج من الرأس الأول')),
    ],
  },
  {
    id: 'right-triangle', name: 'right-triangle', group: 'geometry',
    title: l('Triangle rectangle', 'Right triangle', 'مثلث قائم'), blurb: l('Angle droit au premier sommet', 'Right angle at the first vertex', 'زاوية قائمة عند الرأس الأول'),
    fields: [nameFields(3, THREE), edge('ab', 0, 1, 'Côté', 'Side', 'الضلع'), edge('ac', 0, 2, 'Côté', 'Side', 'الضلع'), edge('bc', 1, 2, 'Hypoténuse', 'Hypotenuse', 'الوتر')],
  },
  {
    id: 'trig', name: 'trig', group: 'geometry',
    title: l('Trigonométrie', 'Trigonometry', 'حساب المثلثات'), blurb: l('Triangle rectangle avec un angle marqué', 'Right triangle with a marked angle', 'مثلث قائم مع زاوية مُعلَّمة'),
    fields: [
      nameFields(3, THREE), text('angle', l('Nom ou mesure de l’angle marqué', 'Marked angle name or measure', 'اسم الزاوية أو قياسها'), { ph: 'α', def: 'α' }),
      edge('hyp', 0, 2, 'Hypoténuse', 'Hypotenuse', 'الوتر'), edge('opp', 1, 2, 'Côté opposé', 'Opposite side', 'الضلع المقابل'), edge('adj', 0, 1, 'Côté adjacent', 'Adjacent side', 'الضلع المجاور'),
    ],
  },
  {
    id: 'rectangle', name: 'rectangle', group: 'geometry',
    title: l('Rectangle', 'Rectangle', 'مستطيل'), blurb: l('Longueur, largeur, diagonale', 'Length, width, diagonal', 'الطول والعرض والقطر'),
    fields: [nameFields(4, FOUR), edge('ab', 0, 1, 'Côté', 'Side', 'الضلع'), edge('bc', 1, 2, 'Côté', 'Side', 'الضلع'), flag('diag', l('Tracer une diagonale', 'Draw a diagonal', 'رسم قطر'))],
  },
  {
    id: 'square', name: 'square', group: 'geometry',
    title: l('Carré', 'Square', 'مربع'), blurb: l('Côté et diagonale', 'Side and diagonal', 'الضلع والقطر'),
    fields: [nameFields(4, FOUR), edge('ab', 0, 1, 'Côté', 'Side', 'الضلع'), flag('diag', l('Tracer une diagonale', 'Draw a diagonal', 'رسم قطر'))],
  },
  {
    id: 'parallelogram', name: 'parallelogram', group: 'geometry',
    title: l('Parallélogramme', 'Parallelogram', 'متوازي أضلاع'), blurb: l('Côtés, hauteur, diagonales', 'Sides, height, diagonals', 'الأضلاع والارتفاع والقطران'),
    fields: [
      nameFields(4, FOUR), edge('ab', 0, 1, 'Côté', 'Side', 'الضلع'), edge('ad', 0, 3, 'Côté', 'Side', 'الضلع'),
      text('h', l('Hauteur (laisser vide pour ne pas la tracer)', 'Height (empty = not drawn)', 'الارتفاع (فارغ = لا يُرسم)'), { ph: '4 cm' }),
      text('diag', l('Centre : nom du point d’intersection des diagonales (vide = pas de diagonales)', 'Centre: name of the point where diagonals meet (empty = none)', 'اسم نقطة تقاطع القطرين (فارغ = دون قطرين)'), { ph: 'O' }),
    ],
    write: (v, params) => {
      if (String(v['diag'] ?? '').trim()) params['diag'] = encode(String(v['diag']).trim())
    },
  },
  {
    id: 'circle', name: 'circle', group: 'geometry',
    title: l('Cercle', 'Circle', 'دائرة'), blurb: l('Rayon, diamètre ou corde', 'Radius, diameter or chord', 'نصف القطر أو القطر أو الوتر'),
    consumes: ['r', 'd', 'chord'],
    fields: [
      names('p', 3, ['O', 'A', 'B'], l('Noms : centre, puis extrémités', 'Names: centre, then end points', 'الأسماء: المركز ثم الطرفان')),
      { type: 'select', key: 'mode', virtual: true, label: l('Tracer', 'Draw', 'رسم'), def: 'r', options: [['r', l('un rayon', 'a radius', 'نصف قطر')], ['d', l('un diamètre', 'a diameter', 'قطر')], ['chord', l('une corde', 'a chord', 'وترًا')]] },
      text('value', l('Longueur écrite', 'Written length', 'الطول المكتوب'), { ph: '5 cm', def: '' }),
    ],
    write: (v, params) => {
      params[String(v['mode'] ?? 'r')] = encode(String(v['value'] ?? '').trim())
      delete params['value']
      delete params['mode']
    },
    read: (q, v) => {
      for (const mode of ['d', 'chord', 'r']) if (q.get(mode) !== null) {
        v['mode'] = mode
        v['value'] = q.get(mode) ?? ''
        return
      }
    },
  },
  {
    id: 'angle', name: 'angle', group: 'geometry',
    title: l('Angle', 'Angle', 'زاوية'), blurb: l('Angle de mesure donnée', 'Angle of a given measure', 'زاوية بقياس معلوم'),
    fields: [names('p', 3, ['A', 'O', 'B'], l('Noms : point, sommet, point', 'Names: point, vertex, point', 'الأسماء: نقطة، رأس، نقطة')), num('deg', l('Mesure (entre 10° et 170°)', 'Measure (10° to 170°)', 'القياس (بين 10° و170°)'), '40', { min: 10, max: 170 }), text('label', l('Texte écrit sur l’angle (vide = la mesure)', 'Text on the angle (empty = measure)', 'النص على الزاوية (فارغ = القياس)'), { ph: '40°' })],
  },
  {
    id: 'parallels', name: 'parallels', group: 'geometry',
    title: l('Parallèles et sécante', 'Parallels and transversal', 'مستقيمان متوازيان وقاطع'), blurb: l('Angles numérotés de 1 à 8', 'Angles numbered 1 to 8', 'زوايا مرقمة من 1 إلى 8'),
    fields: [{ type: 'checks', key: 'hl', label: l('Angles à mettre en évidence', 'Angles to highlight', 'الزوايا المراد إبرازها'), options: ['1', '2', '3', '4', '5', '6', '7', '8'] }],
  },
  {
    id: 'thales', name: 'thales', group: 'geometry',
    title: l('Thalès', 'Thales', 'طاليس'), blurb: l('Triangle coupé par une parallèle', 'Triangle cut by a parallel', 'مثلث تقطعه موازية'),
    fields: [
      names('p', 5, ['A', 'B', 'C', 'M', 'N'], l('Noms : sommet, base, puis M et N', 'Names: apex, base, then M and N', 'الأسماء: القمة، القاعدة، ثم M وN')),
      num('t', l('Position de la parallèle (0,1 à 0,9)', 'Position of the parallel (0.1 to 0.9)', 'موضع الموازي (0٫1 إلى 0٫9)'), '0.4', { min: 0.1, max: 0.9, step: 0.05 }),
      text('am', l('Longueur AM', 'Length AM', 'الطول AM'), { ph: '3' }), text('mb', l('Longueur MB', 'Length MB', 'الطول MB'), { ph: '4' }),
      text('an', l('Longueur AN', 'Length AN', 'الطول AN'), { ph: '4,5' }), text('nc', l('Longueur NC', 'Length NC', 'الطول NC'), { ph: '6' }),
      text('mn', l('Longueur MN', 'Length MN', 'الطول MN'), { ph: '?' }), text('bc', l('Longueur BC', 'Length BC', 'الطول BC'), { ph: '14' }),
    ],
  },
  {
    id: 'pythagoras', name: 'pythagoras', group: 'geometry',
    title: l('Pythagore', 'Pythagoras', 'فيثاغورس'), blurb: l('Carrés construits sur les côtés', 'Squares on the sides', 'مربعات مبنية على الأضلاع'),
    fields: [nameFields(3, THREE), text('sa', l('Aire du carré bleu', 'Blue square area', 'مساحة المربع الأزرق'), { ph: '9' }), text('sb', l('Aire du carré vert', 'Green square area', 'مساحة المربع الأخضر'), { ph: '16' }), text('sc', l('Aire du carré orange', 'Orange square area', 'مساحة المربع البرتقالي'), { ph: '?' })],
  },
  {
    id: 'symmetry', name: 'symmetry', group: 'geometry',
    title: l('Symétrie axiale', 'Reflection', 'تناظر محوري'), blurb: l('Une figure et son symétrique', 'A shape and its mirror image', 'شكل ونظيره'),
    fields: [nameFields(3, THREE)],
  },
  {
    id: 'shadow', name: 'shadow', group: 'geometry',
    title: l('Ombres (Thalès)', 'Shadows (Thales)', 'الظلال (طاليس)'), blurb: l('Un arbre et un piquet au même moment', 'A tree and a stake at the same time', 'شجرة ووتد في اللحظة نفسها'),
    fields: [
      text('t1', l('Premier objet', 'First object', 'الشيء الأول'), { def: 'Arbre' }), text('h1', l('Sa hauteur', 'Its height', 'ارتفاعه'), { def: '?' }), text('s1', l('Son ombre', 'Its shadow', 'ظله'), { def: '9 m' }),
      text('t2', l('Second objet', 'Second object', 'الشيء الثاني'), { def: 'Piquet' }), text('h2', l('Sa hauteur', 'Its height', 'ارتفاعه'), { def: '2 m' }), text('s2', l('Son ombre', 'Its shadow', 'ظله'), { def: '1,5 m' }),
      num('r', l('Inclinaison des rayons (0,4 à 2,5)', 'Ray slope (0.4 to 2.5)', 'ميل الأشعة (0٫4 إلى 2٫5)'), '0.75', { min: 0.4, max: 2.5, step: 0.05 }),
    ],
  },
  {
    id: 'solid', name: 'solid', group: 'geometry',
    title: l('Solide', 'Solid', 'مجسّم'), blurb: l('Cylindre, cône, sphère, pavé, cube, pyramide', 'Cylinder, cone, sphere, cuboid, cube, pyramid', 'أسطوانة، مخروط، كرة، متوازي مستطيلات، مكعّب، هرم'),
    fields: [
      { type: 'select', key: 'k', label: l('Solide', 'Solid', 'المجسّم'), def: 'cylinder', options: [['cylinder', l('Cylindre', 'Cylinder', 'أسطوانة')], ['cone', l('Cône', 'Cone', 'مخروط')], ['sphere', l('Sphère', 'Sphere', 'كرة')], ['cuboid', l('Pavé droit', 'Cuboid', 'متوازي مستطيلات')], ['cube', l('Cube', 'Cube', 'مكعّب')], ['pyramid', l('Pyramide à base carrée', 'Square pyramid', 'هرم قاعدته مربعة')]] },
      text('r', l('Rayon', 'Radius', 'نصف القطر'), { def: '5 cm', show: (v) => ['cylinder', 'cone', 'sphere'].includes(String(v['k'])) }),
      text('h', l('Hauteur', 'Height', 'الارتفاع'), { def: '12 cm', show: (v) => ['cylinder', 'cone', 'pyramid'].includes(String(v['k'])) }),
      text('l', l('Génératrice (cône) / arête latérale (pyramide)', 'Slant height (cone) / lateral edge (pyramid)', 'الراسم (مخروط) / الحرف الجانبي (هرم)'), { show: (v) => ['cone', 'pyramid'].includes(String(v['k'])) }),
      text('a', l('Côté / longueur', 'Side / length', 'الضلع / الطول'), { def: '4 cm', show: (v) => ['cuboid', 'cube', 'pyramid'].includes(String(v['k'])) }),
      text('b', l('Largeur', 'Width', 'العرض'), { show: (v) => v['k'] === 'cuboid' }),
      text('c', l('Hauteur du pavé', 'Cuboid height', 'ارتفاع المتوازي'), { show: (v) => v['k'] === 'cuboid' }),
    ],
  },
]

/* ---------- Repère, fonctions et constructions ---------- */

const POINTS: Field = {
  type: 'rows', key: 'pts', label: l('Points', 'Points', 'النقاط'), add: l('Ajouter un point', 'Add a point', 'إضافة نقطة'),
  cols: [{ key: 'name', label: l('Nom', 'Name', 'الاسم'), ph: 'A' }, { key: 'x', label: l('x', 'x', 'x'), kind: 'number' }, { key: 'y', label: l('y', 'y', 'y'), kind: 'number' }],
  def: [{ name: 'A', x: '1', y: '2' }, { name: 'B', x: '4', y: '3' }],
}
const pair = (key: string, label: L, add: L, sep: string, def: Row[]): Field => ({
  type: 'rows', key, label, add, cellSep: sep, def,
  cols: [{ key: 'a', label: l('De', 'From', 'من'), ph: 'A' }, { key: 'b', label: l('Vers', 'To', 'إلى'), ph: 'B' }],
})
const RANGE_X: Field = { type: 'range', key: 'x', label: l('Axe horizontal : de … à …', 'Horizontal axis: from … to …', 'المحور الأفقي: من … إلى …'), def: ['-5', '5'] }
const RANGE_Y: Field = { type: 'range', key: 'y', label: l('Axe vertical : de … à …', 'Vertical axis: from … to …', 'المحور الرأسي: من … إلى …'), def: ['-4', '4'] }
const AXES: Field = names('axes', 2, ['x', 'y'], l('Noms des axes', 'Axis names', 'اسما المحورين'))
const CURVES: Field = {
  type: 'rows', key: 'fx', label: l('Courbes : f(x) =', 'Curves: f(x) =', 'المنحنيات: f(x) ='), add: l('Ajouter une courbe', 'Add a curve', 'إضافة منحنى'), rowSep: ';',
  hint: l('Écrivez comme sur une calculatrice : x^2 - 3x + 1, 1/x, sqrt(x), exp(x), ln(x), sin(x).', 'Write as on a calculator: x^2 - 3x + 1, 1/x, sqrt(x), exp(x), ln(x), sin(x).', 'اكتب كما في الحاسبة: x^2 - 3x + 1 ، 1/x ، sqrt(x) ، exp(x) ، ln(x) ، sin(x).'),
  cols: [
    { key: 'e', label: l('Expression', 'Expression', 'العبارة'), ph: 'x^2 - 3x + 1', expr: true },
    { key: 'a', label: l('de (vide = tout)', 'from (empty = all)', 'من (فارغ = الكل)'), kind: 'number', optional: true },
    { key: 'b', label: l('à', 'to', 'إلى'), kind: 'number', optional: true },
  ], def: [{ e: 'x^2 - 2x - 1' }],
}
const LINES: Field = {
  type: 'rows', key: 'line', label: l('Droites : y = a·x + b', 'Lines: y = a·x + b', 'مستقيمات: y = a·x + b'), add: l('Ajouter une droite', 'Add a line', 'إضافة مستقيم'),
  cols: [{ key: 'a', label: l('a (pente)', 'a (slope)', 'a (الميل)'), kind: 'number' }, { key: 'b', label: l('b (ordonnée à l’origine)', 'b (y-intercept)', 'b (التقاطع)'), kind: 'number' }], def: [],
}
const ASYMPTOTES: Field = {
  type: 'rows', key: 'asym', label: l('Asymptotes (traits pointillés)', 'Asymptotes (dashed)', 'خطوط التقارب (متقطعة)'), add: l('Ajouter une asymptote', 'Add an asymptote', 'إضافة خط تقارب'),
  cols: [
    { key: 'k', label: l('Type', 'Type', 'النوع'), options: [['v', l('verticale x = a', 'vertical x = a', 'رأسي x = a')], ['h', l('horizontale y = a', 'horizontal y = a', 'أفقي y = a')], ['s', l('oblique y = a·x + b', 'oblique y = a·x + b', 'مائل y = a·x + b')]] },
    { key: 'a', label: l('a', 'a', 'a'), kind: 'number' }, { key: 'b', label: l('b (oblique)', 'b (oblique)', 'b (مائل)'), kind: 'number', optional: true },
  ], def: [],
}
const CIRCLES: Field = {
  type: 'rows', key: 'circle', label: l('Cercles', 'Circles', 'دوائر'), add: l('Ajouter un cercle', 'Add a circle', 'إضافة دائرة'),
  cols: [{ key: 'cx', label: l('Centre x', 'Centre x', 'مركز x'), kind: 'number' }, { key: 'cy', label: l('Centre y', 'Centre y', 'مركز y'), kind: 'number' }, { key: 'r', label: l('Rayon', 'Radius', 'نصف القطر'), kind: 'number' }], def: [],
}
const LABELS: Field = {
  type: 'rows', key: 'lbl', label: l('Textes écrits sur la figure', 'Texts written on the figure', 'نصوص مكتوبة على الشكل'), add: l('Ajouter un texte', 'Add a text', 'إضافة نص'), rowSep: ';',
  cols: [{ key: 'x', label: l('x', 'x', 'x'), kind: 'number' }, { key: 'y', label: l('y', 'y', 'y'), kind: 'number' }, { key: 't', label: l('Texte', 'Text', 'النص'), ph: '5 cm' }], def: [],
}
const EQUAL: Field = flag('eq', l('Repère orthonormé (même unité sur les deux axes)', 'Orthonormal grid (same unit on both axes)', 'معلم متعامد ممنظم (الوحدة نفسها على المحورين)'))

const PLANE: FigureForm[] = [
  {
    id: 'plane-curve', name: 'plane', group: 'plane',
    title: l('Courbe d’une fonction', 'Graph of a function', 'تمثيل دالة'), blurb: l('Une ou plusieurs courbes, asymptotes, points', 'One or more curves, asymptotes, points', 'منحنى أو أكثر مع خطوط تقارب ونقاط'),
    fields: [RANGE_X, RANGE_Y, CURVES, { type: 'range', key: 'dom', label: l('Tracer seulement de … à … (vide = tout)', 'Draw only from … to … (empty = all)', 'الرسم فقط من … إلى … (فارغ = الكل)'), def: ['', ''] }, ASYMPTOTES, LINES, POINTS, AXES],
  },
  {
    id: 'plane-points', name: 'plane', group: 'plane',
    title: l('Repère avec points et segments', 'Grid with points and segments', 'معلم مع نقاط وقطع'), blurb: l('Points, segments, vecteurs, polygone, cercles', 'Points, segments, vectors, polygon, circles', 'نقاط وقطع ومتجهات ومضلع ودوائر'),
    fields: [
      RANGE_X, RANGE_Y, EQUAL, POINTS,
      pair('seg', l('Segments', 'Segments', 'قطع'), l('Ajouter un segment', 'Add a segment', 'إضافة قطعة'), '-', [{ a: 'A', b: 'B' }]),
      pair('dash', l('Segments en pointillés', 'Dashed segments', 'قطع متقطعة'), l('Ajouter un pointillé', 'Add a dashed segment', 'إضافة قطعة متقطعة'), '-', []),
      pair('vec', l('Vecteurs', 'Vectors', 'متجهات'), l('Ajouter un vecteur', 'Add a vector', 'إضافة متجه'), '>', []),
      text('poly', l('Polygone : noms des sommets dans l’ordre', 'Polygon: vertex names in order', 'مضلع: أسماء الرؤوس بالترتيب'), { ph: 'A B C', words: '-' }),
      CIRCLES, LINES, LABELS, AXES,
    ],
  },
  {
    id: 'plane-construct', name: 'plane', group: 'plane',
    title: l('Construction géométrique', 'Geometric construction', 'إنشاء هندسي'), blurb: l('Points, segments, cercles sans quadrillage', 'Points, segments, circles without grid', 'نقاط وقطع ودوائر دون شبكة'),
    fixed: { bare: '1', eq: '1' },
    fields: [
      RANGE_X, RANGE_Y,
      { ...POINTS, def: [{ name: 'A', x: '0', y: '0' }, { name: 'B', x: '6', y: '0' }, { name: 'C', x: '2', y: '4' }] } as Field,
      pair('seg', l('Segments', 'Segments', 'قطع'), l('Ajouter un segment', 'Add a segment', 'إضافة قطعة'), '-', [{ a: 'A', b: 'B' }, { a: 'B', b: 'C' }, { a: 'C', b: 'A' }]),
      pair('dash', l('Segments en pointillés', 'Dashed segments', 'قطع متقطعة'), l('Ajouter un pointillé', 'Add a dashed segment', 'إضافة قطعة متقطعة'), '-', []),
      text('poly', l('Polygone coloré : noms des sommets dans l’ordre', 'Filled polygon: vertex names in order', 'مضلع ملوّن: أسماء الرؤوس بالترتيب'), { ph: 'A B C', words: '-' }),
      CIRCLES, LABELS,
    ],
  },
  {
    id: 'numberline', name: 'numberline', group: 'plane',
    title: l('Droite graduée', 'Number line', 'مستقيم مدرّج'), blurb: l('Nombres et points repérés', 'Numbers and marked points', 'أعداد ونقاط معلّمة'),
    fields: [
      num('from', l('Première graduation', 'First tick', 'أول تدريج'), '-5'), num('to', l('Dernière graduation', 'Last tick', 'آخر تدريج'), '5'),
      { type: 'rows', key: 'pts', label: l('Points marqués', 'Marked points', 'النقاط المعلّمة'), add: l('Ajouter un point', 'Add a point', 'إضافة نقطة'), cols: [{ key: 'v', label: l('Valeur', 'Value', 'القيمة'), kind: 'number' }, { key: 'n', label: l('Nom', 'Name', 'الاسم'), ph: 'A' }], def: [{ v: '-2', n: 'A' }, { v: '3', n: 'B' }] },
      {
        type: 'rows', key: 'iv', label: l('Intervalles colorés (solutions d’une inéquation)', 'Coloured intervals (solutions of an inequality)', 'مجالات ملوّنة (حلول متراجحة)'), add: l('Ajouter un intervalle', 'Add an interval', 'إضافة مجال'),
        cols: [
          { key: 'lo', label: l('De (ou -inf)', 'From (or -inf)', 'من (أو -inf)'), ph: '-inf' }, { key: 'hi', label: l('À (ou inf)', 'To (or inf)', 'إلى (أو inf)'), ph: '3' },
          { key: 'e', label: l('Bornes', 'Ends', 'الطرفان'), options: [['cc', l('fermées [ ]', 'closed [ ]', 'مغلقان [ ]')], ['co', l('fermée, ouverte [ [', 'closed, open [ [', 'مغلق ومفتوح')], ['oc', l('ouverte, fermée ] ]', 'open, closed ] ]', 'مفتوح ومغلق')], ['oo', l('ouvertes ] [', 'open ] [', 'مفتوحان ] [')]] },
        ],
        def: [],
      },
    ],
  },
  {
    id: 'graph', name: 'graph', group: 'plane',
    title: l('Droite dans un repère', 'Line on a grid', 'مستقيم في معلم'), blurb: l('Droite y = ax + b avec points', 'Line y = ax + b with points', 'المستقيم y = ax + b مع نقاط'),
    fields: [
      num('a', l('a (pente)', 'a (slope)', 'a (الميل)'), '1'), num('b', l('b (ordonnée à l’origine)', 'b (y-intercept)', 'b (التقاطع)'), '0'), text('f', l('Équation écrite sur le dessin', 'Equation written on the drawing', 'المعادلة المكتوبة على الرسم'), { ph: 'y = x' }),
      { type: 'rows', key: 'pts', label: l('Points', 'Points', 'النقاط'), add: l('Ajouter un point', 'Add a point', 'إضافة نقطة'), cols: [{ key: 'x', label: l('x', 'x', 'x'), kind: 'number' }, { key: 'y', label: l('y', 'y', 'y'), kind: 'number' }, { key: 'n', label: l('Nom', 'Name', 'الاسم'), ph: 'A' }], def: [{ x: '2', y: '2', n: 'A' }] },
    ],
  },
]

/* ---------- Statistiques ---------- */

const STATS: FigureForm[] = [
  {
    id: 'barchart', name: 'barchart', group: 'stats',
    title: l('Diagramme en bâtons', 'Bar chart', 'مخطط بالأعمدة'), blurb: l('Une barre par valeur', 'One bar per value', 'عمود لكل قيمة'),
    consumes: ['v', 'l'],
    fields: [{ type: 'rows', key: 'data', virtual: true, label: l('Données', 'Data', 'المعطيات'), add: l('Ajouter une barre', 'Add a bar', 'إضافة عمود'), cols: [{ key: 'l', label: l('Étiquette', 'Label', 'التسمية'), ph: '12' }, { key: 'v', label: l('Effectif', 'Count', 'التكرار'), kind: 'number' }], def: [{ l: '10', v: '3' }, { l: '12', v: '5' }, { l: '14', v: '8' }, { l: '16', v: '4' }] }],
    write: (v, params) => {
      const rows = (v['data'] as Row[] | undefined) ?? []
      params['v'] = rows.map((r) => decimal(r['v'] ?? '')).join(',')
      params['l'] = rows.map((r) => encode(clean(r['l'] ?? '', ','))).join(',')
    },
    read: (q, v) => {
      const labels = (q.get('l') ?? '').split(',')
      v['data'] = (q.get('v') ?? '').split(',').filter(Boolean).map((value, i) => ({ l: labels[i] ?? '', v: value }))
    },
  },
  {
    id: 'histogram', name: 'histogram', group: 'stats',
    title: l('Histogramme', 'Histogram', 'مدرج تكراري'), blurb: l('Classes, effectifs, moyenne et médiane', 'Classes, counts, mean and median', 'فئات وتكرارات ومتوسط ووسيط'),
    consumes: ['e', 'v'],
    fields: [
      num('first', l('Début de la première classe', 'Start of the first class', 'بداية الفئة الأولى'), '0', { }),
      { type: 'rows', key: 'classes', virtual: true, label: l('Classes', 'Classes', 'الفئات'), add: l('Ajouter une classe', 'Add a class', 'إضافة فئة'), cols: [{ key: 'to', label: l('Fin de la classe', 'End of class', 'نهاية الفئة'), kind: 'number' }, { key: 'v', label: l('Effectif', 'Count', 'التكرار'), kind: 'number' }], def: [{ to: '10', v: '4' }, { to: '20', v: '7' }, { to: '30', v: '6' }, { to: '40', v: '3' }] },
      text('u', l('Unité (facultatif)', 'Unit (optional)', 'الوحدة (اختياري)'), { ph: 'min' }), text('mean', l('Moyenne à marquer (facultatif)', 'Mean to mark (optional)', 'المتوسط المراد إبرازه (اختياري)'), { ph: '19,5' }),
      text('med', l('Médiane à marquer (facultatif)', 'Median to mark (optional)', 'الوسيط المراد إبرازه (اختياري)'), { ph: '18' }), text('yl', l('Titre de l’axe vertical (facultatif)', 'Vertical axis title (optional)', 'عنوان المحور الرأسي (اختياري)'), { ph: 'effectif' }),
    ],
    write: (v, params) => {
      const rows = (v['classes'] as Row[] | undefined) ?? []
      params['e'] = [decimal(String(v['first'] ?? '0')), ...rows.map((r) => decimal(r['to'] ?? ''))].join(',')
      params['v'] = rows.map((r) => decimal(r['v'] ?? '')).join(',')
      delete params['first']
    },
    read: (q, v) => {
      const edges = (q.get('e') ?? '').split(',')
      const counts = (q.get('v') ?? '').split(',')
      v['first'] = edges[0] ?? '0'
      v['classes'] = counts.filter(Boolean).map((count, i) => ({ to: edges[i + 1] ?? '', v: count }))
    },
  },
  {
    id: 'boxplot', name: 'boxplot', group: 'stats',
    title: l('Boîte à moustaches', 'Box plot', 'مخطط الصندوق'), blurb: l('Minimum, quartiles, médiane, maximum', 'Minimum, quartiles, median, maximum', 'القيمة الصغرى والربيعات والوسيط والعظمى'),
    consumes: ['v'],
    fields: [
      num('min', l('Minimum', 'Minimum', 'القيمة الصغرى'), '2', { }), num('q1', l('1er quartile', '1st quartile', 'الربيع الأول'), '5'), num('med', l('Médiane', 'Median', 'الوسيط'), '8'), num('q3', l('3e quartile', '3rd quartile', 'الربيع الثالث'), '11'), num('max', l('Maximum', 'Maximum', 'القيمة العظمى'), '15'),
    ].map((f) => ({ ...f, virtual: true }) as Field),
    write: (v, params) => {
      params['v'] = ['min', 'q1', 'med', 'q3', 'max'].map((k) => decimal(String(v[k] ?? ''))).join(',')
    },
    read: (q, v) => {
      ;(q.get('v') ?? '').split(',').forEach((value, i) => {
        const key = ['min', 'q1', 'med', 'q3', 'max'][i]
        if (key) v[key] = value
      })
    },
  },
  {
    id: 'pie', name: 'pie', group: 'stats',
    title: l('Diagramme circulaire', 'Pie chart', 'مخطط دائري'), blurb: l('Parts d’un tout', 'Parts of a whole', 'أجزاء من كل'),
    consumes: ['v', 'l', 'col'],
    fields: [{
      type: 'rows', key: 'data', virtual: true, label: l('Parts', 'Parts', 'الأجزاء'), add: l('Ajouter une part', 'Add a part', 'إضافة جزء'),
      cols: [{ key: 'l', label: l('Étiquette', 'Label', 'التسمية'), ph: 'Rouges' }, { key: 'v', label: l('Valeur', 'Value', 'القيمة'), kind: 'number' }, { key: 'c', label: l('Couleur', 'Colour', 'اللون'), options: [['', l('automatique', 'automatic', 'تلقائي')], ['blue', l('bleu', 'blue', 'أزرق')], ['orange', l('orange', 'orange', 'برتقالي')], ['green', l('vert', 'green', 'أخضر')], ['red', l('rouge', 'red', 'أحمر')], ['violet', l('violet', 'violet', 'بنفسجي')], ['yellow', l('jaune', 'yellow', 'أصفر')], ['gray', l('gris', 'grey', 'رمادي')]] }],
      def: [{ l: 'Sport', v: '40', c: '' }, { l: 'Lecture', v: '35', c: '' }, { l: 'Musique', v: '25', c: '' }],
    }],
    write: (v, params) => {
      const rows = (v['data'] as Row[] | undefined) ?? []
      params['v'] = rows.map((r) => decimal(r['v'] ?? '')).join(',')
      params['l'] = rows.map((r) => encode(clean(r['l'] ?? '', ','))).join(',')
      if (rows.some((r) => r['c'])) params['col'] = rows.map((r) => r['c'] || 'gray').join(',')
    },
    read: (q, v) => {
      const labels = (q.get('l') ?? '').split(',')
      const colours = (q.get('col') ?? '').split(',')
      v['data'] = (q.get('v') ?? '').split(',').filter(Boolean).map((value, i) => ({ l: labels[i] ?? '', v: value, c: colours[i] ?? '' }))
    },
  },
]

/* ---------- Probabilités ---------- */

const BRANCHES = (key: string, label: L, def: Row[], show?: (v: Values) => boolean): Field => ({
  type: 'rows', key, virtual: true, label, add: l('Ajouter une branche', 'Add a branch', 'إضافة فرع'), show, max: 6,
  cols: [{ key: 'n', label: l('Événement', 'Event', 'الحدث'), ph: 'R' }, { key: 'p', label: l('Probabilité', 'Probability', 'الاحتمال'), ph: '0,6' }], def,
})

const PROBA: FigureForm[] = [
  {
    id: 'tree', name: 'tree', group: 'proba',
    title: l('Arbre de probabilités', 'Probability tree', 'شجرة الاحتمالات'), blurb: l('Une ou deux épreuves successives', 'One or two successive trials', 'تجربة أو تجربتان متتاليتان'),
    consumes: ['a', 'b', 'res'],
    fields: [
      BRANCHES('first', l('Première épreuve', 'First trial', 'التجربة الأولى'), [{ n: 'R', p: '0.4' }, { n: 'B', p: '0.6' }]),
      { type: 'select', key: 'mode', virtual: true, label: l('Seconde épreuve', 'Second trial', 'التجربة الثانية'), def: 'same', options: [['none', l('aucune', 'none', 'لا توجد')], ['same', l('mêmes branches après chaque issue', 'same branches after each outcome', 'الفروع نفسها بعد كل نتيجة')], ['different', l('branches différentes après chaque issue', 'different branches after each outcome', 'فروع مختلفة بعد كل نتيجة')]] },
      BRANCHES('second', l('Branches de la seconde épreuve', 'Second trial branches', 'فروع التجربة الثانية'), [{ n: 'R', p: '0.4' }, { n: 'B', p: '0.6' }], (v) => v['mode'] === 'same'),
      BRANCHES('b1', l('Après la 1re issue', 'After 1st outcome', 'بعد النتيجة الأولى'), [{ n: 'R', p: '0.3' }, { n: 'B', p: '0.7' }], (v) => v['mode'] === 'different' && ((v['first'] as Row[] | undefined)?.length ?? 0) >= 1),
      BRANCHES('b2', l('Après la 2e issue', 'After 2nd outcome', 'بعد النتيجة الثانية'), [{ n: 'R', p: '0.5' }, { n: 'B', p: '0.5' }], (v) => v['mode'] === 'different' && ((v['first'] as Row[] | undefined)?.length ?? 0) >= 2),
      BRANCHES('b3', l('Après la 3e issue', 'After 3rd outcome', 'بعد النتيجة الثالثة'), [{ n: 'R', p: '0.5' }, { n: 'B', p: '0.5' }], (v) => v['mode'] === 'different' && ((v['first'] as Row[] | undefined)?.length ?? 0) >= 3),
      BRANCHES('b4', l('Après la 4e issue', 'After 4th outcome', 'بعد النتيجة الرابعة'), [{ n: 'R', p: '0.5' }, { n: 'B', p: '0.5' }], (v) => v['mode'] === 'different' && ((v['first'] as Row[] | undefined)?.length ?? 0) >= 4),
      text('res', l('Résultats écrits au bout des branches (séparés par des virgules, facultatif)', 'Outcomes written at the ends (comma separated, optional)', 'النتائج المكتوبة في نهاية الفروع (مفصولة بفواصل، اختياري)'), { ph: 'RR, RB, BR, BB' }),
    ],
    write: (v, params) => {
      const branches = (rows: Row[]): string => rows.filter((r) => (r['n'] ?? '').trim()).map((r) => `${encode(clean(r['n'] ?? '', ',', ':', '|'))}:${encode(decimal(r['p'] ?? ''))}`).join(',')
      const first = (v['first'] as Row[] | undefined) ?? []
      params['a'] = branches(first)
      const mode = String(v['mode'] ?? 'none')
      if (mode === 'same') params['b'] = first.map(() => branches((v['second'] as Row[] | undefined) ?? [])).join('|')
      else if (mode === 'different') params['b'] = first.map((_, i) => branches((v[`b${i + 1}`] as Row[] | undefined) ?? [])).join('|')
      if (String(v['res'] ?? '').trim()) params['res'] = String(v['res']).split(',').map((s) => encode(s.trim())).filter(Boolean).join(',')
      else delete params['res']
    },
    read: (q, v) => {
      const rows = (value: string | null): Row[] => (value ?? '').split(',').filter(Boolean).map((item) => {
        const [n = '', p = ''] = item.split(':')
        return { n, p }
      })
      v['first'] = rows(q.get('a'))
      const groups = (q.get('b') ?? '').split('|').filter(Boolean)
      if (!groups.length) v['mode'] = 'none'
      else if (groups.every((g) => g === groups[0])) {
        v['mode'] = 'same'
        v['second'] = rows(groups[0] ?? '')
      } else {
        v['mode'] = 'different'
        groups.slice(0, 4).forEach((g, i) => (v[`b${i + 1}`] = rows(g)))
      }
      v['res'] = (q.get('res') ?? '').split(',').join(', ')
    },
  },
  {
    id: 'venn', name: 'venn', group: 'proba',
    title: l('Diagramme de Venn', 'Venn diagram', 'مخطط فن'), blurb: l('Deux ensembles qui se recoupent', 'Two overlapping sets', 'مجموعتان متقاطعتان'),
    fields: [
      text('a', l('Nom du 1er ensemble', 'First set name', 'اسم المجموعة الأولى'), { def: 'A' }), text('b', l('Nom du 2e ensemble', 'Second set name', 'اسم المجموعة الثانية'), { def: 'B' }),
      text('na', l('Seulement dans le 1er', 'Only in the first', 'في الأولى فقط'), { ph: '12' }), text('nab', l('Dans les deux', 'In both', 'في المجموعتين'), { ph: '5' }),
      text('nb', l('Seulement dans le 2e', 'Only in the second', 'في الثانية فقط'), { ph: '8' }), text('nout', l('Dans aucun', 'In neither', 'في أي منهما'), { ph: '3' }),
    ],
  },
]

export const FIGURE_FORMS: FigureForm[] = [...GEOMETRY, ...PLANE, ...STATS, ...PROBA]
export const GROUPS: { id: Group; title: L }[] = [
  { id: 'geometry', title: l('Géométrie', 'Geometry', 'الهندسة') },
  { id: 'plane', title: l('Repère et fonctions', 'Graphs and functions', 'المعلم والدوال') },
  { id: 'stats', title: l('Statistiques', 'Statistics', 'الإحصاء') },
  { id: 'proba', title: l('Probabilités', 'Probability', 'الاحتمالات') },
]

export const pick = (label: L, language: string): string => (language === 'ar' ? label.ar : language === 'en' ? label.en : label.fr)
export const labelOf = (field: Field | Col, values: Values, language: string): string => {
  const label = 'label' in field ? field.label : ({ fr: '', en: '', ar: '' } as L)
  return pick(typeof label === 'function' ? label(values) : label, language)
}

/* ---------- Valeurs ↔ appel de figure ---------- */

const rowsOf = (field: Extract<Field, { type: 'rows' }>): Row[] => field.def.map((row) => ({ ...row }))

/** Les valeurs d'un formulaire neuf. */
export function defaults(form: FigureForm): Values {
  const values: Values = {}
  for (const field of form.fields) {
    if (field.type === 'text' || field.type === 'number') values[field.key] = field.def ?? ''
    else if (field.type === 'flag') values[field.key] = field.def ?? false
    else if (field.type === 'names') values[field.key] = [...field.def]
    else if (field.type === 'select') values[field.key] = field.def
    else if (field.type === 'checks') values[field.key] = []
    else if (field.type === 'range') values[field.key] = [...field.def]
    else values[field.key] = rowsOf(field)
  }
  return values
}

const cellOf = (col: Col, row: Row, seps: string[]): string => {
  const raw = row[col.key] ?? ''
  if (col.expr) return toCurve(raw)
  return col.kind === 'number' ? decimal(raw) : encode(clean(raw, ...seps))
}

/** L'adresse de la figure (sans le `?`) d'après les valeurs saisies. */
export function buildQuery(form: FigureForm, values: Values): string {
  const params: Record<string, string> = { ...(form.fixed ?? {}) }
  for (const field of form.fields) {
    if (field.show && !field.show(values)) continue
    const value = values[field.key]
    if (field.virtual) continue
    if (field.type === 'text') {
      const raw = String(value ?? '').trim()
      if (raw) params[field.key] = field.words ? raw.split(/\s+/).map((w) => encode(clean(w, field.words ?? '-', ','))).join(field.words) : encode(raw)
    } else if (field.type === 'number') {
      if (isNumber(String(value ?? ''))) params[field.key] = decimal(String(value))
    } else if (field.type === 'flag') {
      if (value === true) params[field.key] = '1'
    } else if (field.type === 'names') {
      const given = (value as string[] | undefined) ?? []
      const cleaned = field.def.map((fallback, i) => encode(clean(given[i] ?? '', ',')) || fallback)
      if (cleaned.join(',') !== field.def.join(',')) params[field.key] = cleaned.join(',')
    } else if (field.type === 'select') {
      params[field.key] = String(value ?? field.def)
    } else if (field.type === 'checks') {
      const picked = (value as string[] | undefined) ?? []
      if (picked.length) params[field.key] = field.options.filter((o) => picked.includes(o)).join(',')
    } else if (field.type === 'range') {
      const [lo = '', hi = ''] = (value as string[] | undefined) ?? []
      if (isNumber(lo) && isNumber(hi)) params[field.key] = `${decimal(lo)}:${decimal(hi)}`
    } else {
      const required = field.cols.filter((col) => !col.optional)
      const items = ((value as Row[] | undefined) ?? [])
        .filter((row) => required.every((col) => (col.options ? true : (row[col.key] ?? '').trim() !== '')))
        .filter((row) => field.cols.every((col) => col.kind !== 'number' || (row[col.key] ?? '').trim() === '' || isNumber(row[col.key] ?? '')))
        .map((row) => {
          const cells = field.cols.map((col) => cellOf(col, row, [field.cellSep ?? ':', field.rowSep ?? ',']))
          while (cells.length > 1 && cells[cells.length - 1] === '' && field.cols[cells.length - 1]?.optional) cells.pop()
          return cells.join(field.cellSep ?? ':')
        })
      if (items.length) params[field.key] = items.join(field.rowSep ?? ',')
    }
  }
  form.write?.(values, params)
  const rest = typeof values['__rest'] === 'string' ? values['__rest'] : ''
  // Les cases non remplies n'écrivent rien.
  return [...Object.entries(params).map(([k, v]) => `${k}=${v}`), ...(rest ? [rest] : [])].join('&')
}

/** Les valeurs d'un formulaire d'après l'adresse d'une figure existante. */
export function readQuery(form: FigureForm, query: string): Values {
  const q = new URLSearchParams(query)
  const values = defaults(form)
  for (const field of form.fields) {
    if (field.virtual) continue
    const raw = q.get(field.key)
    if (field.type === 'text') values[field.key] = raw === null ? '' : field.words ? raw.split(field.words).join(' ') : raw
    else if (field.type === 'number') values[field.key] = raw ?? field.def ?? ''
    else if (field.type === 'flag') values[field.key] = raw !== null
    else if (field.type === 'names') values[field.key] = field.def.map((fallback, i) => (raw ?? '').split(',')[i] || fallback)
    else if (field.type === 'select') values[field.key] = raw ?? field.def
    else if (field.type === 'checks') values[field.key] = (raw ?? '').split(',').filter(Boolean)
    else if (field.type === 'range') values[field.key] = raw ? (raw.split(':') as [string, string]) : [...field.def]
    else {
      const parsed = (raw ?? '').split(field.rowSep ?? ',').filter(Boolean).map((item) => {
        const cells = item.split(field.cellSep ?? ':')
        return Object.fromEntries(field.cols.map((col, i) => [col.key, col.expr ? fromCurve(cells[i] ?? '') : (cells[i] ?? '')])) as Row
      })
      values[field.key] = raw === null ? [] : parsed
    }
  }
  form.read?.(q, values)
  // Les réglages que les cases ne couvrent pas (courbe prédéfinie, remplissage…) sont conservés tels quels.
  const known = new Set([...form.fields.filter((f) => !f.virtual).map((f) => f.key), ...Object.keys(form.fixed ?? {}), ...(form.consumes ?? [])])
  const rest = query.split('&').filter((part) => part && !known.has(part.split('=')[0] ?? ''))
  if (rest.length) values['__rest'] = rest.join('&')
  return values
}

/** Le formulaire qui correspond à une figure déjà écrite (le premier du même nom). */
export function formFor(name: string, query: string): FigureForm | undefined {
  const same = FIGURE_FORMS.filter((form) => form.name === name)
  if (name !== 'plane') return same[0]
  const q = new URLSearchParams(query)
  if (q.get('bare') !== null) return same.find((f) => f.id === 'plane-construct')
  if (q.get('fx') !== null || q.get('f') !== null || q.get('asym') !== null) return same.find((f) => f.id === 'plane-curve')
  return same.find((f) => f.id === 'plane-points')
}

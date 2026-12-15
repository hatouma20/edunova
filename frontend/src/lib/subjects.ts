import type { IconName } from '../components/AppIcon.vue'

export interface SubjectStyle {
  icon: IconName
  /** Pastille : fond clair et texte foncé (contraste AA). */
  tint: string
  /** Bande de couleur en haut d'une carte. */
  band: string
}

// Classes écrites en entier : Tailwind ne génère pas celles qu'on assemble.
const sky = { tint: 'bg-sky-100 text-sky-800', band: 'bg-sky-500' }
const emerald = { tint: 'bg-emerald-100 text-emerald-800', band: 'bg-emerald-500' }
const rose = { tint: 'bg-rose-100 text-rose-800', band: 'bg-rose-500' }
const amber = { tint: 'bg-amber-100 text-amber-900', band: 'bg-amber-500' }
const violet = { tint: 'bg-violet-100 text-violet-800', band: 'bg-violet-500' }
const teal = { tint: 'bg-teal-100 text-teal-800', band: 'bg-teal-500' }
const orange = { tint: 'bg-orange-100 text-orange-900', band: 'bg-orange-500' }
const slate = { tint: 'bg-slate-100 text-slate-700', band: 'bg-slate-400' }

const STYLES: Record<string, SubjectStyle> = {
  arabic: { icon: 'pen', ...emerald },
  french: { icon: 'pen', ...rose },
  english: { icon: 'pen', ...sky },
  german: { icon: 'globe', ...amber },
  italian: { icon: 'globe', ...emerald },
  spanish: { icon: 'globe', ...orange },
  math: { icon: 'sigma', ...violet },
  physics: { icon: 'flask', ...sky },
  life_sciences: { icon: 'leaf', ...emerald },
  science_awakening: { icon: 'leaf', ...teal },
  computer_science: { icon: 'code', ...violet },
  technology: { icon: 'cog', ...slate },
  history_geography: { icon: 'map', ...amber },
  islamic_education: { icon: 'moon', ...teal },
  civic_education: { icon: 'scale', ...orange },
  philosophy: { icon: 'scale', ...rose },
  economics: { icon: 'coins', ...amber },
  management: { icon: 'coins', ...teal },
}

const FALLBACK: SubjectStyle = { icon: 'book', tint: 'bg-brand-50 text-brand-700', band: 'bg-brand-500' }

export function subjectStyle(code: string): SubjectStyle {
  return STYLES[code] ?? FALLBACK
}

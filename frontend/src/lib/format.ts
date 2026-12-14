const tags: Record<string, string> = { ar: 'ar-TN', fr: 'fr-TN', en: 'en-GB' }

export function formatPrice(millimes: number, locale: string): string {
  return new Intl.NumberFormat(tags[locale], { style: 'currency', currency: 'TND' }).format(
    millimes / 1000,
  )
}

export function formatDateTime(iso: string, locale: string): string {
  return new Intl.DateTimeFormat(tags[locale], {
    dateStyle: 'medium',
    timeStyle: 'short',
    timeZone: 'Africa/Tunis',
  }).format(new Date(iso))
}

export function formatKilobytes(bytes: number, locale: string): string {
  return new Intl.NumberFormat(tags[locale], {
    style: 'unit',
    unit: 'kilobyte',
    maximumFractionDigits: 0,
  }).format(Math.max(1, Math.round(bytes / 1024)))
}

export function formatDate(iso: string, locale: string): string {
  return new Intl.DateTimeFormat(tags[locale], {
    dateStyle: 'long',
    timeZone: 'Africa/Tunis',
  }).format(new Date(iso))
}

/** La Tunisie est à UTC+1 toute l'année. */
export function toTunisIso(local: string): string {
  return `${local}:00+01:00`
}

/** Inverse de toTunisIso, pour préremplir un champ date et heure. */
export function fromIso(iso: string): string {
  return new Date(new Date(iso).getTime() + 3_600_000).toISOString().slice(0, 16)
}

// Un terme : nombre ou variable d'une à trois lettres, avec parenthèses et exposant éventuels.
const TERM = String.raw`\(*[−+-]?\(*(?:\d+(?:[.,]\d+)?|(?<![A-Za-z])[A-Za-z]{1,3}(?![A-Za-z]))[²³]?%?\)*`
const OPERATOR = String.raw`[ \t]*[+−×÷=<>≤≥*/-][ \t]*`
// « −3 » seul s'afficherait « 3− ».
const SIGNED = String.raw`(?<![\p{L}\d²)])\(?[−+-]\d+(?:[.,]\d+)?\)?`
const CALCULATION = new RegExp(`${TERM}(?:${OPERATOR}(?:${TERM}|[؟?]))+|${SIGNED}`, 'gu')

/**
 * Dans un paragraphe arabe, « 4 - 1 » s'affiche « 1 - 4 ». Isole chaque calcul pour qu'il se lise
 * de gauche à droite ; à l'affichage seulement, le texte enregistré n'est pas modifié.
 */
export function isolateMath(text: string): string {
  return text.replace(CALCULATION, (found) => {
    if (!/\d/.test(found)) return found
    const extra = found.split('(').length - found.split(')').length
    // Une parenthèse de la phrase, sans paire dans le calcul, reste dehors.
    let start = 0
    let end = found.length
    for (let n = extra; n > 0 && found[start] === '('; n--) start++
    for (let n = -extra; n > 0 && found[end - 1] === ')'; n--) end--
    return `${found.slice(0, start)}⁦${found.slice(start, end)}⁩${found.slice(end)}`
  })
}

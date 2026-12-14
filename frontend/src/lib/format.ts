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

/** La Tunisie est à UTC+1 toute l'année. */
export function toTunisIso(local: string): string {
  return `${local}:00+01:00`
}

/** Inverse de toTunisIso, pour préremplir un champ date et heure. */
export function fromIso(iso: string): string {
  return new Date(new Date(iso).getTime() + 3_600_000).toISOString().slice(0, 16)
}

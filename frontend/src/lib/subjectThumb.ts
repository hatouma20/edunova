/** Vignette de chaque matière (images de la maquette, dossier public) ; les langues partagent la même. */
export const SUBJECT_THUMBS: Record<string, string> = {
  math: '/home/c-math.jpg',
  physics: '/home/c-physics.jpg',
  french: '/home/c-french.jpg',
  arabic: '/home/c-french.jpg',
  english: '/home/c-french.jpg',
  computer_science: '/home/c-computing.jpg',
}
export const thumbOf = (subject: string) => SUBJECT_THUMBS[subject] ?? SUBJECT_THUMBS.math

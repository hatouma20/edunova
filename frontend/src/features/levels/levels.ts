/** Niveaux mis en avant : du collège au baccalauréat. */
export const CYCLES = [
  { key: 'college', levels: ['b7', 'b8', 'b9'] },
  { key: 'lycee', levels: ['s1', 's2', 's3', 's4'] },
] as const

export const LEVEL_CODES: string[] = CYCLES.flatMap((cycle) => [...cycle.levels])

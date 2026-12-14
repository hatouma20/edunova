/** Contenu des jeux, tiré au sort dans le navigateur. `random` est injectable pour les tests. */
export type Level = 'easy' | 'medium' | 'hard'
export interface Question {
  text: string
  answer: number
}
export interface Card {
  kind: 'calculation' | 'result'
  text: string
  value: number
}

type Random = () => number

const pick = (random: Random, min: number, max: number) => min + Math.floor(random() * (max - min + 1))

/** Valeur d'une expression à une seule opération, telle qu'elle est affichée. */
export function solve(text: string): number {
  const [left, operator, right] = text.split(' ')
  const a = Number(left)
  const b = Number(right)
  if (operator === '+') return a + b
  if (operator === '−') return a - b
  if (operator === '×') return a * b
  return a / b
}

const question = (a: number, operator: string, b: number): Question => {
  const text = `${a} ${operator} ${b}`
  return { text, answer: solve(text) }
}

function addition(random: Random, max: number): Question {
  return question(pick(random, 1, max), '+', pick(random, 1, max))
}

/** Jamais de résultat négatif : le plus grand nombre vient d'abord. */
function subtraction(random: Random, max: number): Question {
  const b = pick(random, 1, max)
  return question(pick(random, b, max), '−', b)
}

const product = (random: Random) => question(pick(random, 2, 10), '×', pick(random, 2, 10))

/** Toujours une division exacte : on part du résultat. */
function division(random: Random): Question {
  const b = pick(random, 2, 10)
  return question(b * pick(random, 2, 10), '÷', b)
}

export function makeQuestion(level: Level, random: Random = Math.random): Question {
  const kinds = {
    easy: [() => addition(random, 10), () => subtraction(random, 20)],
    medium: [() => addition(random, 50), () => subtraction(random, 100), () => product(random)],
    hard: [() => addition(random, 500), () => product(random), () => division(random)],
  }[level]
  return kinds[pick(random, 0, kinds.length - 1)]()
}

export function makeDeck(random: Random = Math.random): Card[] {
  // Des résultats tous différents, sinon une carte aurait deux partenaires possibles.
  const questions = new Map<number, Question>()
  while (questions.size < 6) {
    const next = makeQuestion('medium', random)
    questions.set(next.answer, next)
  }
  const cards: Card[] = [...questions.values()].flatMap(({ text, answer }) => [
    { kind: 'calculation', text, value: answer },
    { kind: 'result', text: String(answer), value: answer },
  ])
  for (let i = cards.length - 1; i > 0; i--) {
    const j = pick(random, 0, i)
    ;[cards[i], cards[j]] = [cards[j], cards[i]]
  }
  return cards
}

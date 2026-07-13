import { describe, expect, it } from 'vitest'
import { calculateScore } from './scoring'

describe('assessment scoring mirror', () => {
  it('awards zero without correct answers', () => expect(calculateScore('sudoku', 'easy', 0, 8, 1)).toBe(0))
  it('awards full marks for accurate benchmark completion', () => expect(calculateScore('sudoku', 'easy', 8, 8, 120)).toBe(10))
})

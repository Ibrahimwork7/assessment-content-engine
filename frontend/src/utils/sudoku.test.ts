import { describe, expect, it } from 'vitest'
import { solveSudoku } from './sudoku'

describe('Sudoku completion helper', () => {
  it('solves a valid board without changing the input', () => {
    const puzzle = [
      [5,3,0,0,7,0,0,0,0], [6,0,0,1,9,5,0,0,0], [0,9,8,0,0,0,0,6,0],
      [8,0,0,0,6,0,0,0,3], [4,0,0,8,0,3,0,0,1], [7,0,0,0,2,0,0,0,6],
      [0,6,0,0,0,0,2,8,0], [0,0,0,4,1,9,0,0,5], [0,0,0,0,8,0,0,7,9],
    ]
    const solved = solveSudoku(puzzle)
    expect(solved?.flat().every((value) => value > 0)).toBe(true)
    expect(puzzle[0][2]).toBe(0)
  })
})

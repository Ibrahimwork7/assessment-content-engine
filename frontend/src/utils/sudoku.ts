export function solveSudoku(puzzle: number[][]): number[][] | null {
  const grid = puzzle.map((row) => [...row])
  const valid = (row: number, col: number, value: number) => {
    for (let index = 0; index < 9; index += 1) {
      if (grid[row][index] === value || grid[index][col] === value) return false
    }
    const rowStart = Math.floor(row / 3) * 3; const colStart = Math.floor(col / 3) * 3
    for (let r = rowStart; r < rowStart + 3; r += 1) for (let c = colStart; c < colStart + 3; c += 1) if (grid[r][c] === value) return false
    return true
  }
  const fill = (): boolean => {
    for (let row = 0; row < 9; row += 1) for (let col = 0; col < 9; col += 1) {
      if (grid[row][col] !== 0) continue
      for (let value = 1; value <= 9; value += 1) if (valid(row, col, value)) { grid[row][col] = value; if (fill()) return true; grid[row][col] = 0 }
      return false
    }
    return true
  }
  return fill() ? grid : null
}

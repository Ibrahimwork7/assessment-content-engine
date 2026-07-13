import { describe, expect, it } from 'vitest'
import { formatTime, titleCase } from './format'

describe('format utilities', () => {
  it('formats assessment time', () => expect(formatTime(125)).toBe('02:05'))
  it('formats route labels', () => expect(titleCase('word-search')).toBe('Word Search'))
})

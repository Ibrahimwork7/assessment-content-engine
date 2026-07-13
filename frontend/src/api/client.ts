import axios from 'axios'
import type {
  AssessmentResult,
  AssessmentSession,
  AuthSession,
  CrosswordPuzzle,
  Difficulty,
  GeneratedPuzzle,
  LeaderboardEntry,
  ProgressPayload,
  SubmissionPayload,
  SudokuPuzzle,
  UserProfile,
  WordSearchPuzzle,
} from '../types'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000',
  timeout: 20_000,
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('ace-access-token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export const apiClient = {
  async health() {
    return (await api.get<{ status: string; version: string }>('/health')).data
  },
  async login(email: string, password: string, remember: boolean) {
    return (await api.post<AuthSession>('/auth/login', { email, password, remember })).data
  },
  async register(email: string, password: string, fullName: string) {
    return (await api.post<AuthSession>('/auth/register', { email, password, full_name: fullName })).data
  },
  async forgotPassword(email: string) {
    await api.post('/auth/forgot-password', { email })
  },
  async logout() {
    await api.post('/auth/logout')
  },
  async profile() {
    return (await api.get<UserProfile>('/profile')).data
  },
  async updateProfile(profile: Pick<UserProfile, 'fullName'>) {
    return (await api.patch<UserProfile>('/profile', { full_name: profile.fullName })).data
  },
  async nextSudoku(difficulty: Difficulty, seed = Date.now()) {
    const clueCount = { easy: 73, medium: 67, hard: 59, expert: 47 }[difficulty]
    return (await api.post<GeneratedPuzzle<SudokuPuzzle>>('/generate/sudoku', { clue_count: clueCount, seed })).data
  },
  async nextWordSearch(difficulty: Difficulty, seed = Date.now()) {
    const settings = {
      easy: { grid_size: 10, word_count: 6 }, medium: { grid_size: 12, word_count: 8 },
      hard: { grid_size: 14, word_count: 10 }, expert: { grid_size: 16, word_count: 12 },
    }[difficulty]
    return (await api.post<GeneratedPuzzle<WordSearchPuzzle>>('/generate/word-search', { ...settings, seed })).data
  },
  async nextCrossword(difficulty: Difficulty, seed = Date.now()) {
    const settings = {
      easy: { grid_size: 9, word_count: 6 }, medium: { grid_size: 11, word_count: 8 },
      hard: { grid_size: 13, word_count: 10 }, expert: { grid_size: 15, word_count: 12 },
    }[difficulty]
    return (await api.post<GeneratedPuzzle<CrosswordPuzzle>>('/generate/crossword', { ...settings, seed })).data
  },
  async submitPuzzle(payload: SubmissionPayload) {
    return (await api.post<AssessmentResult>('/assessments/submit', payload)).data
  },
  async saveProgress(payload: ProgressPayload) {
    await api.put(`/assessments/${payload.sessionId}/progress`, payload)
  },
  async history() {
    return (await api.get<AssessmentSession[]>('/assessments/history')).data
  },
  async leaderboard() {
    return (await api.get<LeaderboardEntry[]>('/leaderboard')).data
  },
}

export function apiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    if (!error.response) return 'The API is unavailable. Start the FastAPI server and try again.'
    const detail = (error.response.data as { detail?: string } | undefined)?.detail
    return detail ?? `Request failed with status ${error.response.status}.`
  }
  return error instanceof Error ? error.message : 'Something went wrong.'
}

import { Navigate, Route, Routes } from 'react-router-dom'
import { ProtectedRoute } from './features/ProtectedRoute'
import { CrosswordGame } from './games/CrosswordGame'
import { SudokuGame } from './games/SudokuGame'
import { WordSearchGame } from './games/WordSearchGame'
import { AppLayout } from './layouts/AppLayout'
import { DashboardPage } from './pages/DashboardPage'
import { DifficultyPage } from './pages/DifficultyPage'
import { GameSelectionPage } from './pages/GameSelectionPage'
import { HistoryPage } from './pages/HistoryPage'
import { LoginPage } from './pages/LoginPage'
import { ProfilePage } from './pages/ProfilePage'
import { ResultPage } from './pages/ResultPage'
import { RulesPage } from './pages/RulesPage'
import { SettingsPage } from './pages/SettingsPage'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/games" element={<GameSelectionPage />} />
          <Route path="/games/difficulty" element={<DifficultyPage />} />
          <Route path="/games/rules" element={<RulesPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>
        <Route path="/games/sudoku" element={<SudokuGame />} />
        <Route path="/games/word-search" element={<WordSearchGame />} />
        <Route path="/games/crossword" element={<CrosswordGame />} />
        <Route path="/results/:id" element={<ResultPage />} />
      </Route>
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}

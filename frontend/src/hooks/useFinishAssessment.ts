import { useCallback, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { apiClient } from '../api/client'
import { useAssessmentStore } from '../store/assessmentStore'
import { useGameStore } from '../store/gameStore'
import { useTimerStore } from '../store/timerStore'
import type { AssessmentResult } from '../types'
import { calculateScore } from '../utils/scoring'

export function useFinishAssessment() {
  const navigate = useNavigate()
  const assessment = useAssessmentStore()
  const seconds = useTimerStore((state) => state.seconds)
  const pause = useTimerStore((state) => state.pause)
  const mistakes = useGameStore((state) => state.mistakes)
  const finishing = useRef(false)

  return useCallback(async ({ answers, correct, total, reason, completed }: {
    answers: unknown; correct: number; total: number; reason: string; completed: boolean
  }) => {
    if (finishing.current || !assessment.game || !assessment.difficulty) return
    finishing.current = true; pause()
    const localResult: AssessmentResult = {
      id: assessment.sessionId ?? crypto.randomUUID(), game: assessment.game,
      difficulty: assessment.difficulty,
      score: calculateScore(assessment.game, assessment.difficulty, correct, total, seconds),
      completionPercentage: total > 0 ? (correct / total) * 100 : 0,
      elapsedSeconds: seconds, completed, endReason: reason, mistakes,
    }
    try {
      const result = await apiClient.submitPuzzle({
        game: assessment.game, difficulty: assessment.difficulty,
        elapsedSeconds: seconds, answers, endReason: reason,
        securityViolation: reason.startsWith('security_') ? reason.replace('security_', '') : undefined,
      })
      assessment.finish(result)
    } catch {
      assessment.finish(localResult)
    }
    navigate(`/results/${localResult.id}`, { replace: true })
  }, [assessment, mistakes, navigate, pause, seconds])
}

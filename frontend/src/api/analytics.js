import { api } from './client'

export const getTrackedExercises = () => api('GET', '/analytics/exercises')

// params: { date_from, date_to } — ISO-строки; пустые значения в запрос не попадут
export const getExerciseProgress = (id, params) =>
  api('GET', `/analytics/exercises/${id}/progress`, { query: params })
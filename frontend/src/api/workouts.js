import { api } from './client'

export const getWorkouts = (params) => api('GET', '/workouts', { query: params })
export const getWorkout = (id) => api('GET', `/workouts/${id}`)
export const createWorkout = (planId) =>
  api('POST', '/workouts', { body: { plan_id: planId } })
export const updateWorkout = (id, data) =>
  api('PATCH', `/workouts/${id}`, { body: data })
export const deleteWorkout = (id) => api('DELETE', `/workouts/${id}`)

export const addSet = (workoutId, data) =>
  api('POST', `/workouts/${workoutId}/sets`, { body: data })
export const updateSet = (workoutId, setId, data) =>
  api('PATCH', `/workouts/${workoutId}/sets/${setId}`, { body: data })
export const deleteSet = (workoutId, setId) =>
  api('DELETE', `/workouts/${workoutId}/sets/${setId}`)
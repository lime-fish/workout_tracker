import { api } from './client'

export const getMuscleGroups = () => api('GET', '/muscle-groups')

// params: { search, muscle_group_id }, пустые значения в запрос не попадут
export const getExercises = (params) => api('GET', '/exercises', { query: params })

export const getFavorites = () => api('GET', '/favorites')
export const addFavorite = (exerciseId) => api('POST', `/favorites/${exerciseId}`)
export const removeFavorite = (exerciseId) => api('DELETE', `/favorites/${exerciseId}`)
import { api } from './client'

export const getAchievements = () => api('GET', '/achievements')
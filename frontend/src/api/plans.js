import { api } from './client'

export const getPlans = () => api('GET', '/plans')
export const createPlan = (data) => api('POST', '/plans', { body: data })
export const updatePlan = (id, data) => api('PUT', `/plans/${id}`, { body: data })
export const deletePlan = (id) => api('DELETE', `/plans/${id}`)
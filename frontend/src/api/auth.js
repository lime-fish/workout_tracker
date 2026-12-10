import { api } from './client'

export const register = (data) => api('POST', '/auth/register', { body: data })
export const login = (data) => api('POST', '/auth/login', { body: data })
export const getMe = () => api('GET', '/users/me')
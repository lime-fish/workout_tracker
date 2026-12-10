// Единая обёртка над fetch для всех запросов к бэкенду

const TOKEN_KEY = 'access_token'

export const tokenStorage = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

// Что делать, если сервер ответил 401 (токен просрочен или недействителен).
// Обработчик задаётся один раз при старте приложения (см. этап 3).
let onUnauthorized = () => {}
export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler
}

// FastAPI отдаёт detail строкой (400, 404) или списком (422)
function errorMessage(data, status) {
  if (data && typeof data.detail === 'string') return data.detail
  if (data && Array.isArray(data.detail)) {
    return data.detail.map((item) => item.msg).join('; ')
  }
  return `Ошибка запроса (${status})`
}

export async function api(method, path, { body, query } = {}) {
  let url = '/api' + path

  if (query) {
    const params = new URLSearchParams()
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined && value !== null && value !== '') {
        params.append(key, value)
      }
    }
    const queryString = params.toString()
    if (queryString) url += '?' + queryString
  }

  const headers = {}
  const token = tokenStorage.get()
  if (token) headers['Authorization'] = 'Bearer ' + token
  if (body !== undefined) headers['Content-Type'] = 'application/json'

  let response
  try {
    response = await fetch(url, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError(0, 'Нет связи с сервером')
  }

  if ([502, 503, 504].includes(response.status)) {
    throw new ApiError(0, 'Нет связи с сервером')
  }

  if (response.status === 204) return null

  let data = null
  try {
    data = await response.json()
  } catch {
    // тела нет или это не JSON
  }

  if (!response.ok) {
    // 401 при отправленном токене значит, что сессия закончилась.
    // Неверный пароль при входе (токена ещё нет) сюда не попадает.
    if (response.status === 401 && token) {
      tokenStorage.clear()
      onUnauthorized()
    }
    throw new ApiError(response.status, errorMessage(data, response.status))
  }
  return data
}
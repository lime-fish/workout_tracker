// Бэкенд отдаёт время в UTC, иногда без «Z» на конце.
// Без неё браузер сочтёт время местным и покажет его со сдвигом.
export function parseUtc(value) {
  const hasZone = /[zZ]$|[+-]\d{2}:?\d{2}$/.test(value)
  return new Date(hasZone ? value : value + 'Z')
}

export function formatDateTime(value) {
  return parseUtc(value).toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}
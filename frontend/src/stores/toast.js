import { ref } from 'vue'

// Общий список уведомлений на всё приложение
const toasts = ref([])
let nextId = 1

export function useToast() {
  function remove(id) {
    toasts.value = toasts.value.filter((toast) => toast.id !== id)
  }

  function show(text, type, duration) {
    // Если такое же сообщение уже на экране, второй раз его не показываем
    if (toasts.value.some((toast) => toast.text === text && toast.type === type)) {
      return
    }
    const id = nextId++
    toasts.value.push({ id, text, type })
    setTimeout(() => remove(id), duration)
  }

  return {
    toasts,
    remove,
    showError: (text) => show(text, 'error', 6000),
    showSuccess: (text) => show(text, 'success', 3000),
  }
}
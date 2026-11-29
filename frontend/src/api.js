import axios from 'axios'

const USER_KEY = 'splitbill_user'

export function getStoredUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || 'null')
  } catch {
    return null
  }
}

export function storeSession(payload) {
  const session = { ...payload.user, token: payload.token }
  localStorage.setItem(USER_KEY, JSON.stringify(session))
  return session
}

const GROUP_KEY = 'splitbill_group'

export function getActiveGroupId() {
  const id = parseInt(localStorage.getItem(GROUP_KEY) || '1', 10)
  return Number.isNaN(id) ? 1 : id
}

export function setActiveGroupId(id) {
  localStorage.setItem(GROUP_KEY, String(id))
}

export function updateStoredUser(user) {
  const session = { ...getStoredUser(), ...user }
  localStorage.setItem(USER_KEY, JSON.stringify(session))
  return session
}

export function clearSession() {
  localStorage.removeItem(USER_KEY)
}

// US37: fetch a file with the auth header and hand it to the browser as a download.
export async function downloadFile(url, params = {}, fallbackName = 'download') {
  const res = await axios.get(url, { params, responseType: 'blob' })
  const match = /filename="?([^";]+)"?/.exec(res.headers['content-disposition'] || '')
  const link = document.createElement('a')
  link.href = URL.createObjectURL(res.data)
  link.download = match ? match[1] : fallbackName
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
  return link.download
}

axios.interceptors.request.use((config) => {
  const session = getStoredUser()
  if (session?.token) {
    config.headers.Authorization = `Bearer ${session.token}`
  }
  return config
})

export default axios

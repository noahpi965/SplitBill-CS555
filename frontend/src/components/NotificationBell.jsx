import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios, { setActiveGroupId } from '../api'

const POLL_MS = 8000

export function describeTarget(n) {
  if (n.kind?.startsWith('payment_')) return '/balance'
  return n.bill_id ? '/bills' : '/'
}

// US34: bell with an unread badge. Polls the API and, if the user allows it,
// also raises native browser notifications for new activity.
export default function NotificationBell() {
  const navigate = useNavigate()
  const [items, setItems] = useState([])
  const [unread, setUnread] = useState(0)
  const [open, setOpen] = useState(false)
  const [permission, setPermission] = useState(
    typeof Notification === 'undefined' ? 'unsupported' : Notification.permission,
  )
  const lastSeen = useRef(null)
  const wrapper = useRef(null)

  const load = async () => {
    try {
      const { data } = await axios.get('/api/notifications')
      const newest = data.notifications[0]?.id || 0
      if (lastSeen.current !== null && permission === 'granted') {
        data.notifications
          .filter(n => n.id > lastSeen.current && !n.read)
          .reverse()
          .forEach(n => new Notification('SplitBill', { body: n.message, tag: `splitbill-${n.id}` }))
      }
      lastSeen.current = Math.max(lastSeen.current || 0, newest)
      setItems(data.notifications)
      setUnread(data.unread_count)
    } catch {
      /* signed out or offline — keep the last state */
    }
  }

  useEffect(() => {
    load()
    const timer = setInterval(load, POLL_MS)
    return () => clearInterval(timer)
  }, [permission])

  useEffect(() => {
    const close = (e) => { if (wrapper.current && !wrapper.current.contains(e.target)) setOpen(false) }
    document.addEventListener('mousedown', close)
    return () => document.removeEventListener('mousedown', close)
  }, [])

  const openItem = async (n) => {
    if (!n.read) await axios.post(`/api/notifications/${n.id}/read`).catch(() => {})
    if (n.group_id) setActiveGroupId(n.group_id)
    setOpen(false)
    navigate(describeTarget(n))
    load()
  }

  const markAll = async () => {
    await axios.post('/api/notifications/read-all').catch(() => {})
    load()
  }

  const enableDesktop = async () => setPermission(await Notification.requestPermission())

  return (
    <div className="bell" ref={wrapper}>
      <button type="button" className="nav-link nav-button bell-button" aria-label={`Notifications (${unread} unread)`} onClick={() => setOpen(!open)}>
        🔔{unread > 0 && <span className="bell-badge" data-testid="bell-badge">{unread > 99 ? '99+' : unread}</span>}
      </button>
      {open && (
        <div className="bell-panel" role="dialog" aria-label="Notifications">
          <div className="bell-head">
            <strong>Notifications</strong>
            {unread > 0 && <button type="button" className="btn btn-secondary btn-sm" onClick={markAll}>Mark all read</button>}
          </div>
          {items.length === 0 && <p className="muted bell-empty">Nothing yet. Bill activity shows up here.</p>}
          {items.map(n => (
            <button type="button" key={n.id} className={`bell-item${n.read ? '' : ' unread'}`} onClick={() => openItem(n)}>
              <span>{n.message}</span>
              <span className="muted">{new Date(n.created_at + 'Z').toLocaleString()}</span>
            </button>
          ))}
          {permission === 'default' && (
            <button type="button" className="btn btn-secondary btn-sm bell-desktop" onClick={enableDesktop}>
              Enable desktop alerts
            </button>
          )}
          {permission === 'denied' && <p className="muted">Desktop alerts are blocked in your browser settings.</p>}
        </div>
      )}
    </div>
  )
}

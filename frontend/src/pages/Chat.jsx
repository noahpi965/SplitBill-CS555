import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import axios, { getActiveGroupId, getStoredUser } from '../api'
import Avatar from '../components/Avatar'

const POLL_MS = 3000

// US32: In-App Group Chat Room (polls for new messages every few seconds)
export default function Chat() {
  const params = useParams()
  const groupId = params.id ? Number(params.id) : getActiveGroupId()
  const signedIn = !!getStoredUser()?.token
  const [group, setGroup] = useState(null)
  const [messages, setMessages] = useState([])
  const [text, setText] = useState('')
  const [error, setError] = useState('')
  const lastId = useRef(0)
  const bottom = useRef(null)

  const fetchMessages = async (initial = false) => {
    try {
      const { data } = await axios.get(`/api/groups/${groupId}/messages`, {
        params: initial ? {} : { after: lastId.current },
      })
      if (initial) {
        setMessages(data.messages)
      } else if (data.messages.length) {
        setMessages(current => [...current, ...data.messages.filter(m => !current.some(c => c.id === m.id))])
      }
      if (data.messages.length) lastId.current = data.messages[data.messages.length - 1].id
      setError('')
    } catch (err) {
      setError(err.response?.data?.error || 'Could not load the chat.')
    }
  }

  useEffect(() => {
    if (!signedIn) return undefined
    lastId.current = 0
    setMessages([])
    axios.get(`/api/groups/${groupId}`).then(({ data }) => setGroup(data.group)).catch(() => {})
    fetchMessages(true)
    const timer = setInterval(() => fetchMessages(false), POLL_MS)
    return () => clearInterval(timer)
  }, [groupId, signedIn])

  useEffect(() => { bottom.current?.scrollIntoView?.({ behavior: 'smooth' }) }, [messages.length])

  const send = async (e) => {
    e.preventDefault()
    const body = text.trim()
    if (!body) return
    setError('')
    try {
      const { data } = await axios.post(`/api/groups/${groupId}/messages`, { text: body })
      setText('')
      setMessages(current => (current.some(m => m.id === data.message.id) ? current : [...current, data.message]))
      lastId.current = Math.max(lastId.current, data.message.id)
    } catch (err) {
      setError(err.response?.data?.error || 'Could not send the message.')
    }
  }

  if (!signedIn) {
    return (
      <div className="card empty">
        <span className="emoji">💬</span>
        <Link to="/login">Log in</Link> to chat with your group.
      </div>
    )
  }

  return (
    <div>
      <div className="page-header">
        <span className="tag">US32</span>
        <h2>{group ? `${group.name} chat` : 'Group chat'}</h2>
        <p>Talk about plans and payments with everyone in the group.{' '}
          <Link to={`/groups/${groupId}`}>Group details</Link></p>
      </div>
      <div className="card chat">
        <div className="chat-log" aria-live="polite">
          {messages.length === 0 && !error && <div className="empty">No messages yet. Say hi 👋</div>}
          {messages.map(m => (
            <div key={m.id} className={`chat-msg${m.mine ? ' mine' : ''}`}>
              {!m.mine && <Avatar name={m.name} src={m.avatar} />}
              <div className="chat-bubble">
                {!m.mine && <div className="chat-author">{m.name}</div>}
                <div className="chat-text">{m.text}</div>
                <div className="chat-time">{new Date(m.created_at + 'Z').toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</div>
              </div>
            </div>
          ))}
          <div ref={bottom} />
        </div>
        {error && <div className="alert alert-error" role="alert">{error}</div>}
        <form onSubmit={send} className="inline-form chat-form">
          <input
            aria-label="Message"
            placeholder="Type a message…"
            maxLength={1000}
            value={text}
            onChange={e => setText(e.target.value)}
            style={{ flex: 1 }}
          />
          <button type="submit" className="btn" disabled={!text.trim()}>Send</button>
        </form>
      </div>
    </div>
  )
}

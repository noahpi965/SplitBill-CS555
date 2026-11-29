import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import axios, { getStoredUser } from '../api'
import Avatar from './Avatar'

// US33: the comment thread under one bill card.
export default function BillComments({ billId, onCountChange }) {
  const [comments, setComments] = useState(null)
  const [text, setText] = useState('')
  const [error, setError] = useState('')
  const signedIn = !!getStoredUser()?.token

  const load = () => {
    axios.get(`/api/bills/${billId}/comments`)
      .then(({ data }) => { setComments(data.comments); onCountChange?.(data.comments.length) })
      .catch((err) => {
        setComments([])
        setError(err.response?.data?.error || 'Could not load comments.')
      })
  }

  useEffect(() => { if (signedIn) load(); else setComments([]) }, [billId])

  const submit = async (e) => {
    e.preventDefault()
    if (!text.trim()) return
    setError('')
    try {
      await axios.post(`/api/bills/${billId}/comments`, { text })
      setText('')
      load()
    } catch (err) {
      setError(err.response?.data?.error || 'Could not post the comment.')
    }
  }

  const remove = async (c) => {
    setError('')
    try {
      await axios.delete(`/api/bills/${billId}/comments/${c.id}`)
      load()
    } catch (err) {
      setError(err.response?.data?.error || 'Could not delete the comment.')
    }
  }

  if (!signedIn) {
    return <div className="comments"><p className="muted"><Link to="/login">Log in</Link> to read and write comments.</p></div>
  }

  return (
    <div className="comments">
      {comments === null && <p className="muted">Loading…</p>}
      {comments?.length === 0 && !error && <p className="muted">No comments yet — start the conversation.</p>}
      {comments?.map(c => (
        <div key={c.id} className="comment">
          <Avatar name={c.name} src={c.avatar} />
          <div className="comment-body">
            <div className="comment-head">
              <strong>{c.name}</strong>
              <span className="muted">{new Date(c.created_at + 'Z').toLocaleString()}</span>
              {c.mine && <button type="button" className="chip-x" aria-label="Delete comment" onClick={() => remove(c)}>×</button>}
            </div>
            <div className="comment-text">{c.text}</div>
          </div>
        </div>
      ))}
      <form onSubmit={submit} className="inline-form comment-form">
        <input
          aria-label="Add a comment"
          placeholder="Write a comment…"
          maxLength={500}
          value={text}
          onChange={e => setText(e.target.value)}
          style={{ flex: 1 }}
        />
        <button type="submit" className="btn btn-sm" disabled={!text.trim()}>Post</button>
      </form>
      {error && <div className="alert alert-error" role="alert">{error}</div>}
    </div>
  )
}

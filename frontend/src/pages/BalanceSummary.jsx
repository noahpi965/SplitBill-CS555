import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import axios, { getActiveGroupId, getStoredUser } from '../api'
import Avatar from '../components/Avatar'

const STATUS_LABEL = { approved: '✅ Approved', rejected: '❌ Rejected', cancelled: 'Cancelled' }

// US05 / US08 / US03 / US27: balances, mark settled, send reminder, simplify debts
// US30: debtors report a payment, creditors approve or reject it
export default function BalanceSummary() {
  const me = getStoredUser()?.name
  const [balances, setBalances] = useState([])
  const [history, setHistory] = useState([])
  const [avatars, setAvatars] = useState({})
  const [payments, setPayments] = useState([])
  const [simplify, setSimplify] = useState(null)
  const [info, setInfo] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const loadPayments = () => {
    if (!me) return
    axios.get('/api/payments', { params: { group_id: getActiveGroupId() } })
      .then(({ data }) => setPayments(data.payments))
      .catch(() => setPayments([]))
  }

  const load = () => {
    const params = { group_id: getActiveGroupId() }
    if (simplify !== null) params.simplify = simplify
    axios.get('/api/balance', { params })
      .then(({ data }) => {
        setBalances(data.balances)
        setHistory(data.settled_history || [])
        setAvatars(data.avatars || {})
        setInfo({ simplified: data.simplified, original: data.original_transfer_count })
      })
      .catch(() => setError('Could not load balances.'))
    loadPayments()
  }

  useEffect(load, [simplify])

  const markSettled = async (row) => {
    setError('')
    setMessage('')
    try {
      const { data } = await axios.post('/api/settlements', {
        group_id: getActiveGroupId(),
        from: row.from,
        to: row.to,
        simplify: !!info?.simplified,
      })
      setBalances(data.balances)
      setHistory(data.settled_history || [])
      setMessage(`${row.from} → ${row.to} moved to settled history.`)
    } catch (err) {
      setError(err.response?.data?.error || 'Could not mark this debt as settled.')
    }
  }

  const remind = async (row) => {
    setError('')
    setMessage('')
    try {
      const { data } = await axios.post('/api/reminders', {
        group_id: getActiveGroupId(),
        from: row.to,
        to: row.from,
      })
      setMessage(`${data.notification.to} was notified: ${data.notification.details}`)
    } catch (err) {
      setError(err.response?.data?.error || 'Could not send the reminder.')
    }
  }

  // US30
  const reportPaid = async (row) => {
    setError('')
    setMessage('')
    try {
      await axios.post('/api/payments', {
        group_id: getActiveGroupId(),
        to: row.to,
        simplify: !!info?.simplified,
      })
      setMessage(`Sent to ${row.to} for approval. The debt stays open until they confirm.`)
      loadPayments()
    } catch (err) {
      setError(err.response?.data?.error || 'Could not submit the payment.')
    }
  }

  const decide = async (payment, action) => {
    setError('')
    setMessage('')
    try {
      const { data } = await axios.post(`/api/payments/${payment.id}/${action}`)
      setMessage(data.message)
      load()
    } catch (err) {
      setError(err.response?.data?.error || `Could not ${action} this payment.`)
    }
  }

  const pending = payments.filter(p => p.status === 'pending')
  const resolved = payments.filter(p => p.status !== 'pending').slice(0, 5)
  const hasPendingFor = (row) => pending.some(p => p.from === row.from && p.to === row.to)

  return (
    <div>
      <div className="page-header">
        <span className="tag">US05 · US08 · US03 · US30</span>
        <h2>Balance Summary</h2>
        <p>Tracks who owes whom across all group bills. Pay a debt, then the person you paid approves it.</p>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {message && <div className="alert alert-success">{message}</div>}
      {!me && <div className="alert alert-warn"><Link to="/login">Log in</Link> to pay or settle debts.</div>}
      <label className="toggle-row">
        <input
          type="checkbox"
          checked={!!info?.simplified}
          onChange={e => setSimplify(e.target.checked)}
        />
        Simplify Debts
        {info?.simplified && info.original > balances.length &&
          <span className="muted">— {info.original} payments reduced to {balances.length}</span>}
      </label>
      {balances.length === 0
        ? <div className="settled">🎉 All settled up! 🎉</div>
        : (
          <div className="balance-list">
            {balances.map((b, i) => (
              <div key={i} className="balance-row">
                <div className="who">
                  <Avatar name={b.from} src={avatars[b.from]} />
                  <strong>{b.from}</strong>
                  <span className="arrow">owes →</span>
                  <Avatar name={b.to} src={avatars[b.to]} />
                  <strong>{b.to}</strong>
                </div>
                <div className="row-actions">
                  <span className="amount">${b.amount.toFixed(2)}</span>
                  {me === b.from && (
                    hasPendingFor(b)
                      ? <span className="status-pill pending">⏳ Awaiting {b.to}</span>
                      : <button type="button" className="btn btn-sm" onClick={() => reportPaid(b)}>I've paid</button>
                  )}
                  {me === b.to && (
                    <button type="button" className="btn btn-sm" onClick={() => markSettled(b)}>Mark as Settled</button>
                  )}
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => remind(b)}>Remind</button>
                </div>
              </div>
            ))}
          </div>
        )
      }

      {me && (
        <div className="card" style={{ marginTop: 24 }}>
          <h3>Payments awaiting approval</h3>
          {pending.length === 0
            ? <div className="empty">Nothing waiting for approval.</div>
            : pending.map(p => (
              <div key={p.id} className="item-row payment-row">
                <span>
                  <strong>{p.from}</strong> says they paid <strong>{p.to}</strong>
                  {p.note ? <span className="muted"> — “{p.note}”</span> : null}
                </span>
                <span className="row-actions">
                  <span className="amount">${p.amount.toFixed(2)}</span>
                  {p.can_approve && <button type="button" className="btn btn-sm" onClick={() => decide(p, 'approve')}>Approve</button>}
                  {p.can_approve && <button type="button" className="btn btn-danger btn-sm" onClick={() => decide(p, 'reject')}>Reject</button>}
                  {p.can_cancel && <button type="button" className="btn btn-secondary btn-sm" onClick={() => decide(p, 'cancel')}>Cancel</button>}
                  {!p.can_approve && !p.can_cancel && <span className="status-pill pending">⏳ Waiting for {p.to}</span>}
                </span>
              </div>
            ))
          }
          {resolved.length > 0 && (
            <>
              <h3 style={{ marginTop: 20 }}>Recent decisions</h3>
              {resolved.map(p => (
                <div key={p.id} className="item-row">
                  <span>{p.from} → {p.to}</span>
                  <span><span className="amount">${p.amount.toFixed(2)}</span> <span className="muted">{STATUS_LABEL[p.status] || p.status}</span></span>
                </div>
              ))}
            </>
          )}
        </div>
      )}

      <div className="card" style={{ marginTop: 24 }}>
        <h3>Settled history</h3>
        {history.length === 0
          ? <div className="empty">No settled debts yet.</div>
          : history.map((row) => (
            <div key={row.id} className="item-row">
              <span>{row.from} paid {row.to}</span>
              <span className="amount">${row.amount.toFixed(2)}</span>
            </div>
          ))
        }
      </div>
    </div>
  )
}

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Avatar from '../components/Avatar'
import BillComments from '../components/BillComments'
import { CategoryBadge, DEFAULT_CATEGORIES, useCategories } from '../components/categories'
import axios, { getActiveGroupId } from '../api'

// US04 / US09: View Group Bills + delete with confirmation
// US23: category badges, filter and quick re-categorise · US33: comment thread per bill card
export default function GroupBills() {
  const groupId = getActiveGroupId()
  const [bills, setBills] = useState([])
  const [avatars, setAvatars] = useState({})
  const [counts, setCounts] = useState({})
  const [filter, setFilter] = useState('')
  const [openComments, setOpenComments] = useState(null)
  const [error, setError] = useState('')
  const [pendingDelete, setPendingDelete] = useState(null)
  const [message, setMessage] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  const categories = useCategories(groupId, refreshKey)

  const load = () => {
    const params = { group_id: groupId }
    if (filter) params.category = filter
    axios.get('/api/bills', { params })
      .then(({ data }) => {
        setBills(data.bills)
        setAvatars(data.avatars || {})
        setCounts(data.comment_counts || {})
      })
      .catch(() => setError('Could not load bills.'))
  }

  useEffect(load, [filter])

  const confirmDelete = async () => {
    if (!pendingDelete) return
    try {
      await axios.delete(`/api/bills/${pendingDelete.id}`)
      setMessage(`Deleted "${pendingDelete.title}".`)
      setPendingDelete(null)
      load()
      setRefreshKey(k => k + 1)
    } catch {
      setError('Could not delete the bill.')
      setPendingDelete(null)
    }
  }

  const recategorize = async (bill, category) => {
    setError('')
    setMessage('')
    try {
      await axios.put(`/api/bills/${bill.id}/category`, { category })
      setMessage(`"${bill.title}" moved to ${category}.`)
      load()
      setRefreshKey(k => k + 1)
    } catch (err) {
      setError(err.response?.data?.error || 'Could not change the category.')
    }
  }

  const usedCategories = categories.filter(c => c.bill_count > 0)
  const builtInNames = DEFAULT_CATEGORIES.map(c => c.name)

  return (
    <div>
      <div className="page-header">
        <span className="tag">US04 · US09 · US23 · US33</span>
        <h2>Group Bills</h2>
        <p>All shared expenses recorded for your group. Categorise them and discuss each bill.</p>
      </div>
      <div className="toolbar">
        <label htmlFor="category-filter">Category</label>
        <select id="category-filter" value={filter} onChange={e => setFilter(e.target.value)}>
          <option value="">All categories</option>
          {(usedCategories.length ? usedCategories : categories).map(c => (
            <option key={c.name} value={c.name}>{c.icon} {c.name}{c.bill_count ? ` (${c.bill_count})` : ''}</option>
          ))}
        </select>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {message && <div className="alert alert-success">{message}</div>}

      {bills.length === 0
        ? <div className="card empty"><span className="emoji">🧾</span>{filter ? `No ${filter} bills.` : 'No bills yet. Add one!'}</div>
        : (
          <div className="bill-list">
            {bills.map(b => (
              <div key={b.id} className="card bill-card">
                <div className="bill-card-head">
                  <div>
                    <h3>{b.title}</h3>
                    <div className="bill-meta">
                      <span className="item-date">{b.created_at.slice(0, 10)}</span>
                      <CategoryBadge name={b.category} categories={categories} />
                      <span><Avatar name={b.paid_by} src={avatars[b.paid_by]} /> paid by <strong>{b.paid_by}</strong></span>
                    </div>
                  </div>
                  <div className="amount bill-total">${b.total_amount.toFixed(2)}</div>
                </div>
                <div>
                  {b.participants.map(p => (
                    <span key={p.user_name} className="chip">
                      {p.user_name} · ${p.share.toFixed(2)}
                      {p.settled ? ' · settled' : ''}
                    </span>
                  ))}
                </div>
                <div className="bill-card-actions">
                  <select
                    aria-label={`Category for ${b.title}`}
                    value={builtInNames.includes(b.category) ? b.category : ''}
                    onChange={e => e.target.value && recategorize(b, e.target.value)}
                  >
                    {!builtInNames.includes(b.category) && <option value="">{b.category} (custom)</option>}
                    {DEFAULT_CATEGORIES.map(c => (
                      <option key={c.name} value={c.name}>{c.icon} {c.name}</option>
                    ))}
                  </select>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    aria-expanded={openComments === b.id}
                    onClick={() => setOpenComments(openComments === b.id ? null : b.id)}
                  >
                    💬 Comments{counts[b.id] ? ` (${counts[b.id]})` : ''}
                  </button>
                  <Link to={`/bills/${b.id}/edit`} className="btn btn-secondary btn-sm">Edit</Link>
                  <button type="button" className="btn btn-danger btn-sm" onClick={() => { setError(''); setMessage(''); setPendingDelete(b) }}>Delete</button>
                </div>
                {openComments === b.id && (
                  <BillComments billId={b.id} onCountChange={n => setCounts(c => ({ ...c, [b.id]: n }))} />
                )}
              </div>
            ))}
          </div>
        )
      }

      {pendingDelete && (
        <div className="modal-backdrop" onClick={() => setPendingDelete(null)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <h3>Delete this bill?</h3>
            <p>This permanently removes <strong>{pendingDelete.title}</strong> and recalculates balances.</p>
            <div className="form-actions">
              <button type="button" className="btn btn-secondary" onClick={() => setPendingDelete(null)}>Cancel</button>
              <button type="button" className="btn btn-danger" onClick={confirmDelete}>Confirm delete</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

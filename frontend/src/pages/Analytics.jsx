import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import axios, { getStoredUser } from '../api'
import { categoryIcon } from '../components/categories'

const currentMonth = () => new Date().toISOString().slice(0, 7)
const money = (n) => `$${Number(n).toFixed(2)}`

// US36: Monthly Personal Spending Analytics (your share across all your groups)
export default function Analytics() {
  const signedIn = !!getStoredUser()?.token
  const [period, setPeriod] = useState(currentMonth())
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!signedIn) return
    const [year, month] = period.split('-').map(Number)
    if (!year || !month) return
    setError('')
    axios.get('/api/analytics/monthly', { params: { year, month } })
      .then(({ data: body }) => setData(body))
      .catch((err) => setError(err.response?.data?.error || 'Could not load your analytics.'))
  }, [period, signedIn])

  if (!signedIn) {
    return (
      <div className="card empty">
        <span className="emoji">📈</span>
        <Link to="/login">Log in</Link> to see your personal spending.
      </div>
    )
  }

  const trendMax = data ? Math.max(...data.trend.map(t => t.total), 1) : 1
  const change = data?.change_percent

  return (
    <div>
      <div className="page-header">
        <span className="tag">US36</span>
        <h2>My Spending</h2>
        <p>Your own share of every bill across all your groups — not the group totals.</p>
      </div>
      <div className="toolbar">
        <label htmlFor="period">Month</label>
        <input id="period" type="month" value={period} onChange={e => setPeriod(e.target.value)} />
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {data && (
        <div>
          <div className="stats stats-4">
            <div className="card">
              <div className="stat-label">Your spending</div>
              <div className="stat-value" data-testid="personal-total">{money(data.total)}</div>
              <div className={`delta ${change == null ? '' : change > 0 ? 'up' : change < 0 ? 'down' : ''}`}>
                {change == null
                  ? 'No data for last month'
                  : `${change > 0 ? '▲' : change < 0 ? '▼' : '='} ${Math.abs(change)}% vs last month (${money(data.previous_total)})`}
              </div>
            </div>
            <div className="card">
              <div className="stat-label">Bills you're in</div>
              <div className="stat-value">{data.bill_count}</div>
            </div>
            <div className="card">
              <div className="stat-label">You fronted</div>
              <div className="stat-value">{money(data.paid_total)}</div>
            </div>
            <div className="card">
              <div className="stat-label">Top category</div>
              <div className="stat-value stat-small">{data.top_category ? `${categoryIcon(data.top_category)} ${data.top_category}` : '—'}</div>
            </div>
          </div>

          {data.bill_count === 0 && (
            <div className="card empty"><span className="emoji">📭</span>{data.message}</div>
          )}

          {data.bill_count > 0 && (
            <>
              <div className="card">
                <h3>By category</h3>
                {data.categories.map(c => (
                  <div key={c.category} className="category-row">
                    <div className="top">
                      <span>{categoryIcon(c.category)} {c.category}</span>
                      <span><span className="amount">{money(c.amount)}</span> <span className="muted">{c.percent}%</span></span>
                    </div>
                    <div className="bar"><div className="bar-fill" style={{ width: `${c.percent}%` }} /></div>
                  </div>
                ))}
              </div>
              {data.biggest_expense && (
                <div className="card">
                  <h3>Biggest expense</h3>
                  <div className="item-row">
                    <span><span className="item-date">{data.biggest_expense.date}</span>{data.biggest_expense.title}</span>
                    <span className="amount">{money(data.biggest_expense.amount)}</span>
                  </div>
                </div>
              )}
              {data.by_group.length > 1 && (
                <div className="card">
                  <h3>By group</h3>
                  {data.by_group.map(g => (
                    <div key={g.group_id} className="item-row"><span>{g.group}</span><span className="amount">{money(g.amount)}</span></div>
                  ))}
                </div>
              )}
            </>
          )}

          <div className="card">
            <h3>Last 6 months</h3>
            <div className="trend" role="img" aria-label="Spending trend for the last six months">
              {data.trend.map(t => (
                <div key={t.label} className="trend-col">
                  <span className="trend-amount">{t.total ? money(t.total) : ''}</span>
                  <div className="trend-bar-wrap">
                    <div
                      className={`trend-bar${t.year === data.year && t.month === data.month ? ' current' : ''}`}
                      style={{ height: `${(t.total / trendMax) * 100}%` }}
                    />
                  </div>
                  <span className="trend-label">{t.label}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

import { useEffect, useState } from 'react'
import axios from '../api'

// Mirrors the backend's built-in list so the UI works even if /api/categories is slow.
export const DEFAULT_CATEGORIES = [
  { name: 'Food', icon: '🍔' },
  { name: 'Groceries', icon: '🛒' },
  { name: 'Transport', icon: '🚗' },
  { name: 'Rent', icon: '🏠' },
  { name: 'Utilities', icon: '💡' },
  { name: 'Entertainment', icon: '🎬' },
  { name: 'Shopping', icon: '🛍️' },
  { name: 'Travel', icon: '✈️' },
  { name: 'Health', icon: '💊' },
  { name: 'General', icon: '🧾' },
]

export function categoryIcon(name, categories = DEFAULT_CATEGORIES) {
  return categories.find(c => c.name === name)?.icon || '🏷️'
}

// US23: load categories (with per-group counts when a group id is given).
export function useCategories(groupId, refreshKey = 0) {
  const [categories, setCategories] = useState(DEFAULT_CATEGORIES)
  useEffect(() => {
    let cancelled = false
    axios.get('/api/categories', { params: groupId ? { group_id: groupId } : {} })
      .then(({ data }) => { if (!cancelled) setCategories(data.categories) })
      .catch(() => {})
    return () => { cancelled = true }
  }, [groupId, refreshKey])
  return categories
}

export function CategoryBadge({ name, categories }) {
  return <span className="cat-badge">{categoryIcon(name, categories)} {name}</span>
}

const CUSTOM = '__custom__'

// US23: pick a built-in category or type your own.
export function CategorySelect({ id = 'category', value, onChange, categories = DEFAULT_CATEGORIES }) {
  const builtIn = DEFAULT_CATEGORIES.some(c => c.name === value)
  const [custom, setCustom] = useState(!builtIn && !!value)

  // If the parent resets the form to a built-in category, drop the custom input.
  useEffect(() => { if (builtIn) setCustom(false) }, [builtIn])

  const handleSelect = (e) => {
    if (e.target.value === CUSTOM) {
      setCustom(true)
      onChange('')
    } else {
      setCustom(false)
      onChange(e.target.value)
    }
  }

  const builtIns = categories.filter(c => DEFAULT_CATEGORIES.some(d => d.name === c.name))
  return (
    <>
      <select id={id} value={custom ? CUSTOM : value} onChange={handleSelect}>
        {builtIns.map(c => <option key={c.name} value={c.name}>{c.icon} {c.name}</option>)}
        <option value={CUSTOM}>🏷️ Custom…</option>
      </select>
      {custom && (
        <input
          aria-label="Custom category"
          placeholder="e.g. Pets"
          maxLength={40}
          value={value}
          onChange={e => onChange(e.target.value)}
        />
      )}
    </>
  )
}

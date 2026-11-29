// US23: category picker + badge
import { useState } from 'react'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

vi.mock('../api', () => ({ default: { get: vi.fn() } }))

import { CategoryBadge, CategorySelect, DEFAULT_CATEGORIES, categoryIcon } from '../components/categories'

describe('categories (US23)', () => {
  it('offers every built-in category with its icon', () => {
    render(<CategorySelect value="Food" onChange={vi.fn()} />)

    const options = screen.getAllByRole('option').map(o => o.textContent)
    expect(options).toHaveLength(DEFAULT_CATEGORIES.length + 1) // + Custom…
    expect(options).toContain('🚗 Transport')
  })

  it('reports the chosen built-in category', async () => {
    const onChange = vi.fn()
    render(<CategorySelect value="General" onChange={onChange} />)

    await userEvent.selectOptions(screen.getByRole('combobox'), 'Rent')

    expect(onChange).toHaveBeenCalledWith('Rent')
  })

  it('lets the user type a custom category', async () => {
    const onChange = vi.fn()
    function Harness() {
      const [value, setValue] = useState('General')
      return <CategorySelect value={value} onChange={(v) => { onChange(v); setValue(v) }} />
    }
    render(<Harness />)

    await userEvent.selectOptions(screen.getByRole('combobox'), '__custom__')
    await userEvent.type(await screen.findByLabelText('Custom category'), 'Pets')

    expect(onChange).toHaveBeenCalledWith('')   // switching to custom clears the value
    expect(onChange).toHaveBeenLastCalledWith('Pets')
  })

  it('shows an existing custom category in the text box', () => {
    render(<CategorySelect value="Pets" onChange={vi.fn()} />)

    expect(screen.getByLabelText('Custom category').value).toBe('Pets')
  })

  it('badge shows icon and falls back to a tag for custom categories', () => {
    render(<><CategoryBadge name="Food" /><CategoryBadge name="Pets" /></>)

    expect(screen.getByText('🍔 Food')).toBeTruthy()
    expect(screen.getByText('🏷️ Pets')).toBeTruthy()
    expect(categoryIcon('Nope')).toBe('🏷️')
  })
})

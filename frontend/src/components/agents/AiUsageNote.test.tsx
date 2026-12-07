import { render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { AiUsage } from '../../api/agents'
import { getAiUsage } from '../../api/agents'
import { AiUsageNote } from './AiUsageNote'

vi.mock('../../api/agents', () => ({ getAiUsage: vi.fn() })) // no real server call

const USAGE: AiUsage = {
  limited: true,
  today: { plans: 1, edits: 3, cost: 0.0412 },
  hour: { plans: 1, edits: 3 },
  limits: { plans_per_hour: 10, edits_per_hour: 30, daily_budget: 1 },
}

describe('AiUsageNote', () => {
  beforeEach(() => vi.mocked(getAiUsage).mockReset())

  it('shows the allowance and the plans left this hour', async () => {
    vi.mocked(getAiUsage).mockResolvedValue(USAGE)
    render(<AiUsageNote kind="plan" />)
    expect(await screen.findByText('AI allowance today: $0.04 of $1.00 · 9 of 10 plans left this hour')).toBeInTheDocument()
  })

  it('counts edits separately and never goes below zero', async () => {
    vi.mocked(getAiUsage).mockResolvedValue({ ...USAGE, hour: { plans: 1, edits: 31 } })
    render(<AiUsageNote kind="edit" />)
    expect(await screen.findByText(/0 of 30 edits left this hour/)).toBeInTheDocument()
  })

  it('is hidden for users without limits (staff, stub mode)', async () => {
    vi.mocked(getAiUsage).mockResolvedValue({ ...USAGE, limited: false })
    const { container } = render(<AiUsageNote kind="plan" />)
    await vi.waitFor(() => expect(getAiUsage).toHaveBeenCalled())
    expect(container).toBeEmptyDOMElement()
  })
})

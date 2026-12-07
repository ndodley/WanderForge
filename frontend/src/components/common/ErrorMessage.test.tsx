import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { ErrorMessage } from './ErrorMessage'

describe('ErrorMessage', () => {
  it('shows nothing without a message', () => {
    const { container } = render(<ErrorMessage message="" />)
    expect(container).toBeEmptyDOMElement()
  })

  it('is red by default (e.g. a usage limit)', () => {
    render(<ErrorMessage message="You've made 2 edits in the last hour." />)
    expect(screen.getByText(/2 edits/)).toHaveClass('text-red-700')
  })

  it('is yellow for a warning you can fix and try again', () => {
    render(<ErrorMessage message="I can only change this trip." tone="warning" />)
    expect(screen.getByText(/only change this trip/)).toHaveClass('text-amber-800')
  })
})

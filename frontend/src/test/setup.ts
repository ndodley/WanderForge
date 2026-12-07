// Runs before every test file (vite.config.ts > test.setupFiles).
import '@testing-library/jest-dom/vitest' // adds matchers like expect(element).toHaveClass('...')
import { cleanup } from '@testing-library/react'
import { afterEach } from 'vitest'

afterEach(() => cleanup()) // remove what each test rendered

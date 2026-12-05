import '@testing-library/jest-dom/vitest'
import { describe, expect, it, vi } from 'vitest'

const { mockGet, mockPost } = vi.hoisted(() => ({
  mockGet: vi.fn((url) => Promise.resolve({ data: { ok: true, url } })),
  mockPost: vi.fn((url, body) => Promise.resolve({ data: { ok: true, url, body } })),
}))

vi.mock('axios', () => ({
  default: {
    create: () => ({
      get: mockGet,
      post: mockPost,
      patch: vi.fn(),
      delete: vi.fn(),
      interceptors: {
        request: { use: vi.fn() },
        response: { use: vi.fn() },
      },
    }),
  },
}))

import {
  analyzeClientRequest,
  checkHealth,
  fetchAnalyses,
  fetchCurrentUser,
} from '../services/api'

describe('PR-005: Concurrent GET deduplication without mutation deduplication', () => {
  it('deduplicates concurrent identical GET calls into a single HTTP request', async () => {
    mockGet.mockClear()

    const [rh1, rh2, ru1, ru2, ra1, ra2] = await Promise.all([
      checkHealth(),
      checkHealth(),
      fetchCurrentUser(),
      fetchCurrentUser(),
      fetchAnalyses({ limit: 20, offset: 0 }),
      fetchAnalyses({ limit: 20, offset: 0 }),
    ])
    expect(rh1).toEqual(rh2)
    expect(ru1).toEqual(ru2)
    expect(ra1).toEqual(ra2)
    expect(mockGet).toHaveBeenCalledTimes(3)
  })

  it('never deduplicates POST mutation calls', async () => {
    mockPost.mockClear()

    await Promise.all([
      analyzeClientRequest('Client request 1 with enough length', 'standard'),
      analyzeClientRequest('Client request 1 with enough length', 'standard'),
    ])
    expect(mockPost).toHaveBeenCalledTimes(2)
  })
})

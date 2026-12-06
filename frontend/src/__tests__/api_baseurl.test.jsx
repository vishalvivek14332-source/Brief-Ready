import { describe, it, expect, vi, afterEach } from 'vitest';
import axios from 'axios';

describe('API baseURL configuration', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllEnvs();
    vi.resetModules();
  });

  it('uses same-origin /api when VITE_API_BASE_URL is unset', async () => {
    vi.stubEnv('VITE_API_BASE_URL', '');
    vi.resetModules();
    const createSpy = vi.spyOn(axios, 'create');
    await import('../services/api');
    expect(createSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        baseURL: '/api',
        withCredentials: true,
      })
    );
  });

  it('normalizes VITE_API_BASE_URL when configured without /api suffix', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.com/');
    vi.resetModules();
    const createSpy = vi.spyOn(axios, 'create');
    await import('../services/api');
    expect(createSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        baseURL: 'https://api.example.com/api',
        withCredentials: true,
      })
    );
  });
});

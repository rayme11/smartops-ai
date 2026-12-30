import { expect, test } from '@playwright/test';

test('health endpoint reports the Python agent as up', async ({ request }) => {
  const response = await request.get('/health');

  expect(response.status()).toBe(200);
  expect(await response.json()).toEqual({
    status: 'UP',
    service: 'smartops-python-agent',
  });
});
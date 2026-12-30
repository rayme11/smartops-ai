import { expect, test, type APIRequestContext } from '@playwright/test';

test(
  'ask reports an unknown incident returned by MCP',
  async ({ request }: { request: APIRequestContext }) => {
    const response = await request.post('/ask', {
      data: {
        question: 'Summarize incident INC-9999.',
      },
    });

    expect(response.status()).toBe(502);
    const body = await response.json();
    expect(body.detail).toContain('No incident found for INC-9999');
  },
);
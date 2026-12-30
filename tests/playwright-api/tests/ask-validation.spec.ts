import { expect, test, type APIRequestContext } from '@playwright/test';

test(
  'ask rejects an empty question',
  async ({ request }: { request: APIRequestContext }) => {
    const response = await request.post('/ask', {
      data: { question: '' },
    });

    expect(response.status()).toBe(422);
    const body = await response.json();
    expect(body.detail).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          loc: ['body', 'question'],
        }),
      ]),
    );
  },
);
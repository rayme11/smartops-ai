export default {
  testDir: './tests',
  fullyParallel: true,
  timeout: 15_000,
  expect: {
    timeout: 5_000,
  },
  reporter: 'list',
  use: {
    baseURL: 'http://127.0.0.1:8000',
  },
};
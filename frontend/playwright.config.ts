import {defineConfig} from '@playwright/test'

export default defineConfig({
  testMatch: 'care.spec.ts',
  workers: 1,
  timeout: 60000,
  expect: {timeout: 12000},
  use: {
    baseURL: 'http://127.0.0.1:5173',
    channel: 'chrome',
    viewport: {width: 1440, height: 960},
    screenshot: 'only-on-failure',
  }
})

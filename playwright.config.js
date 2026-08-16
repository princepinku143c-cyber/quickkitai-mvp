const { defineConfig } = require('@playwright/test');

module.exports = defineConfig({
  testDir: '/opt/data/quickkitai_mvp',
  testMatch: /e2e-tests\.spec\.js$/,
  testIgnore: ['**/backup_*/**', '**/node_modules/**'],
  timeout: 30000,
  use: {
    headless: true,
    launchOptions: {
      executablePath: process.env.CHROME_PATH || '/opt/data/profiles/swarm/home/chrome/opt/google/chrome/chrome',
      args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--disable-gpu'],
    },
  },
  reporter: [['line']],
});

// Test cases written as steps: an action and the result you expect.
// Copy into your Playwright test folder. The steps show up in Playwright's own
// report, and `flow proof` collects them for `flow page`.
import { appendFileSync } from 'node:fs'
import { test, type Page } from '@playwright/test'

type Act = () => unknown
type Step = (action: string, act: Act, expected: string, check?: Act) => Promise<void>

export function testCase(
  name: string,
  info: { objective?: string },
  body: (tools: { page: Page; step: Step }) => Promise<void>,
) {
  test(name, async ({ page }) => {
    let count = 0
    const step: Step = async (action, act, expected, check) => {
      let result = 'failed'
      try {
        await test.step(`${++count}. ${action}`, async () => { await act() })
        await test.step(`   Expected: ${expected}`, async () => { await check?.() })
        result = 'passed'
      } finally {
        const file = process.env.POWERFLOW_STEPS
        const row = { test: name, objective: info.objective ?? '', action, expected, result }
        if (file) appendFileSync(file, JSON.stringify(row) + '\n')
      }
    }
    await body({ page, step })
  })
}

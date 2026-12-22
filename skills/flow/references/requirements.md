# Requirements and test cases

## Columns

| Column | Write | Checked by `flow req` |
|---|---|---|
| ID | `SRS-<FEAT>-NNN`, next number in the file, never reused | unique |
| Requirement | one *shall*, no design unless it is a constraint | exactly one *shall*, no vague words |
| Type | functional, interface, performance, safety, security, usability, constraint, data | from the list |
| Source | the request `INT-…`, a parent requirement, a decision | present |
| Priority | must, should, could | from the list |
| Verification criterion | situation, observation, expected result | at least four words |
| Method | Test, Analysis, Review, Demo | from the list |
| Status | draft, agreed, rejected, `superseded by SRS-…` | from the list |
| Evidence | nothing. The engine writes it | |

A changed requirement is a new row. The old row stays and is marked superseded.
Add a `Change history` section when a table has been released before.

This follows what Automotive SPICE 4.0 SWE.1 asks for, in one table: stated
characteristics, structure and priority, analysis, impact, traceability in both
directions, agreement. It is ASPICE-like. It is not evidence of conformity.

## Analysis section

- **Consistent:** does a row contradict another row or an earlier decision?
- **Feasible:** what makes you sure? A prototype, an existing pattern, a document.
- **Affects:** which other features, platforms, files or users?

## Test cases

A test case has a setup and steps. Each step is an action and the result you
expect. Put the requirement ID in the test name, so the engine can trace it.

Python, with `extras/testcase/testcase.py` copied into the test folder:

```python
def test_srs_exp_001_visible_rows(app, step):
    step("Filter the list to 2 of 5 records", lambda: app.filter("open"),
         "The list shows 2 records", lambda: app.count() == 2)
    step("Export", lambda: app.export("out.csv"),
         "The file has a header and 2 rows", lambda: len(read("out.csv")) == 3)
```

Playwright, with `extras/testcase/testcase.ts`:

```ts
testCase('SRS-EXP-001 visible rows only', { objective: 'Export respects the filter' }, async ({ page, step }) => {
  await step('Filter to "open"', () => page.getByLabel('Filter').fill('open'),
             'Two records are listed', () => expect(page.getByRole('row')).toHaveCount(2))
})
```

Both write each step and its result where `flow proof` picks it up, so
`flow page` shows the test report without anyone writing one. Any other
framework works as long as it writes JUnit XML and the ID is in the name.

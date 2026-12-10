# Accessibility verification

Target: WCAG 2.2 AA. This is a target, not a certification.

- Semantic navigation, headings, forms, labels, tables, buttons and a skip link.
- Visible keyboard focus; native modal dialog supports Escape, focus containment and return to its opener.
- Async results use a polite status region; errors remain visible with a retry action.
- Chart data has a table alternative. Dashed benchmark line and text labels avoid color-only meaning.
- Responsive layouts, 44px controls, text wrapping, reduced-motion CSS and no chart animation.
- English/Hindi/Telugu explanation regions have the correct `lang`. Audio is optional; the complete text remains visible.
- No automatic speech, video, navigation or timed dismissal.

`frontend/tests/e2e/research.spec.ts` tests the research flow, dialog/Escape, context changes, exports, all three shock fixtures, mobile overflow and axe WCAG A/AA rules. Screenshots are generated into ignored `frontend/test-results/`; they are not committed to keep history small.

Manual inspection must supplement axe: keyboard order, dialog focus, table scrolling, 200% zoom, 375px mobile and tablet layouts, readable long text, and reduced motion. Automated checks do not establish screen-reader usability or translation accuracy. Browser speech availability and pronunciation vary by OS.

Reproduce with both local services running:

```sh
cd frontend
npx playwright install chromium
npm run test:e2e
```

Windows may use the installed Edge browser: `$env:PLAYWRIGHT_CHANNEL='msedge'` before running the tests. This creates an isolated automation profile and does not reuse a signed-in browser.

The 10 December revision adds an accessible judge-event form with named controls, a fieldset of affected companies, status/error feedback and a keyboard-focusable scenario comparison region. `tests/e2e/live-data.spec.ts` scans the resulting arbitrary fake/poisoned event flow with axe; the detected scroll-region keyboard defect was fixed without suppressing the rule.

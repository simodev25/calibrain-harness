# Symbol popup type filter

Approved short design: the user accepted the proposed dropdown with “go”.

## Intent

Make the existing “MT5 broker symbols” popup easier to browse by asset type.
The verified broker catalogue has 1,758 rows with useful folder paths.

## Approach

Use one compact dropdown alongside the existing search rather than multiple
separate lists or wide category tabs. Classify display categories from broker
folder segments, not guessed symbol names. Keep this entirely client-side.

Types: All, Forex, Crypto, Indices, Metals, Energy, Commodities, Stocks, ETFs,
Selected. Keep an Other fallback so unknown broker folders remain discoverable.
Labels follow the existing English application; the conversation is French.

Known folders: `Forex`, `Crypto`, `PRO/FX`, `PRO/Indices`, `PRO/Noble`,
`PRO/Energy`, `PRO/Commodities`, `Equities_CFD`, `ETF_CFD`. Support broker
backslash paths and slash-normalized fixtures, case-insensitively.

## Behavior and constraints

- Search and type filters intersect; Selected reflects the current draft.
- Changing a filter never adds/removes/reorders selected symbols or writes data.
- Preserve individual checkboxes, unavailable rows, maximum 30 selections,
  exact broker identifiers, budget warnings, Reset, Cancel and Apply behavior.
- Apply submits the complete draft, including symbols hidden by filters.
- Show an explicit empty result when no symbols match.
- Keep compact/wrapping controls on mobile, with an accessible Type label.
- No select-all, watchlist rewrite, broker classification/trading-rule change,
  new dependency or new API request per filter interaction.
- Build the existing static frontend; no backend restart should be necessary.
  Verify the connected demo and preserve settings, Auto-trade and positions.

## Verification

Pure classification/filter tests plus real browser interaction with draft
checkboxes across categories, search, Selected, Reset and Cancel. Verify Apply
payload in an isolated/intercepted browser request, never by changing the live
watchlist. Run frontend/Python/desktop regression tests, TypeScript/build and a
fresh focused review. Keep commits local, with no push or merge.

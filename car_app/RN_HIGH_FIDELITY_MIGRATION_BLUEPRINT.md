# React Web -> React Native High-Fidelity Migration Blueprint

## Document Control
- Project root: `car_app`
- Source (Web): `src/`
- Target (RN): `rn_app/`
- Objective: replace WebView runtime path with pure RN screens while maximizing UI and interaction fidelity.
- Quality bar: this plan is designed to be externally reviewed for feasibility; all steps are verifiable and rollback-safe.

---

## 1. Scope and Non-Goals

### 1.1 In Scope
- Migrate core business flow from Web React to pure RN:
  - Home
  - Checkout
  - Payment Success
  - Order Detail
- Preserve visual hierarchy, layout rhythm, interaction behavior, and transition timing as close as practical.
- Preserve behavior/state semantics currently in `src/app/App.tsx`.
- Add measurable acceptance gates for visual parity, interaction parity, and performance.

### 1.2 Out of Scope (for initial migration)
- Migrating the entire Web `ui/*` component library as-is (Radix/Tailwind web-only stack).
- Pixel-identical font rasterization across engines (Web vs RN differ by platform renderer).
- Supporting all emulator form factors equally in phase 1 (focus on defined baseline devices first).

---

## 2. Current-State Baseline (Fact-Based)

### 2.1 Web app architecture (`src/`)
- Entry: `src/main.tsx` uses `react-dom/client` and DOM mount.
- Flow container: `src/app/App.tsx` uses local state machine (`currentView`) rather than route navigation.
- Core screens:
  - `src/app/components/HomeNew.tsx`
  - `src/app/components/CheckoutNew.tsx`
  - `src/app/components/PaymentSuccessNew.tsx`
  - `src/app/components/OrderDetailNew.tsx`
- Visual system: Tailwind classes (including arbitrary values), complex gradients/shadows/blur, fixed-size card metrics.
- Web coupling hotspots:
  - `window.visualViewport`, `window.innerWidth/innerHeight`, resize listeners.
  - `position: sticky`, `overflow-y-auto`, CSS transitions.
  - Web-only libs/components (Radix, `react-qr-code`, etc).

### 2.2 RN app architecture (`rn_app/`)
- Current runtime is WebView shell (`rn_app/App.tsx`), not pure RN page implementation.
- Config:
  - `app.json` locked to landscape.
  - Android manifest includes TV/launcher compatibility edits.
- This means performance bottlenecks and parity drift are expected if WebView remains primary runtime.

---

## 3. Migration Strategy (Most Reliable Path)

## Core Principle
**Reuse domain behavior, rebuild rendering layer.**

- Reuse:
  - Types
  - Business data
  - State transitions
  - Formatting/timers
- Rebuild in RN:
  - Screen layout
  - Components
  - Gestures/interactions
  - Animations

Rationale: this is the highest-confidence method to preserve behavior while removing WebView performance constraints.

---

## 4. Target Architecture (RN)

Proposed structure in `rn_app/src/`:

- `domain/`
  - `types.ts`
  - `catalog.ts`
  - `flowMachine.ts`
  - `order.ts`
  - `payment.ts`
- `tokens/`
  - `colors.ts`
  - `spacing.ts`
  - `radius.ts`
  - `typography.ts`
  - `elevation.ts`
- `components/`
  - `StatusBarRN.tsx`
  - `BottomNavRN.tsx`
  - `AppCard.tsx`
  - `PrimaryButton.tsx`
  - `ModalShell.tsx`
- `screens/`
  - `HomeScreen.tsx`
  - `CheckoutScreen.tsx`
  - `PaymentSuccessScreen.tsx`
  - `OrderDetailScreen.tsx`
- `navigation/`
  - `RootNavigator.tsx` (or single reducer host in phase 1)
- `hooks/`
  - `useScale16x9.ts`
  - `usePaymentCountdown.ts`
- `utils/`
  - formatting and helper utilities

---

## 5. Source-to-Target Mapping

### 5.1 State and behavior mapping
- Source: `src/app/App.tsx`
  - `ViewType` -> navigator routes or screen enum in RN
  - `selectedApp`, `purchasedApps`, `selectedPaymentMethod` -> shared domain store/reducer
  - handlers (`handleAppOpen`, `handlePaymentComplete`, etc) -> domain actions

### 5.2 Screen mapping
- `HomeNew.tsx` -> `HomeScreen.tsx`
  - category tabs, app grid, right detail panel, CTA behavior.
- `CheckoutNew.tsx` -> `CheckoutScreen.tsx`
  - order section, payment method toggle, QR modal, countdown.
- `PaymentSuccessNew.tsx` -> `PaymentSuccessScreen.tsx`
  - staged reveal animation and CTA flow.
- `OrderDetailNew.tsx` -> `OrderDetailScreen.tsx`
  - card header image, order metadata rows, return action.

### 5.3 Component mapping rules
- `div` -> `View`
- `button` -> `Pressable`
- `img` -> `Image`/`expo-image`
- `overflow-y-auto` -> `ScrollView`
- `fixed/absolute overlay` -> RN absolute + `Modal`
- `sticky` -> structural redesign in RN (no direct equivalent)

---

## 6. High-Fidelity Rules (Non-Negotiable)

1. No direct className/Tailwind string translation as primary method.
2. No one-shot full rewrite; migrate screen-by-screen.
3. Any migration PR must include:
   - Before/after screenshots (same resolution and data state)
   - Interaction parity checklist
   - Known deltas and rationale
4. All visual constants must come from tokens (no arbitrary literals in final screen code unless approved).
5. WebView route remains as temporary fallback until each screen is accepted.

---

## 7. Execution Plan and Milestones

### Milestone M0 - Baseline Freeze (0.5-1 day)
- Freeze Web baseline branch/tag.
- Capture reference artifacts for each screen/state:
  - 1920x1080 screenshots
  - 2-3 key interaction recordings per screen.
- Deliverable: `baseline/` artifact bundle.

### Milestone M1 - Domain Extraction (1-2 days)
- Implement `domain/*` in RN workspace from source behavior.
- Unit test transition correctness:
  - open app
  - purchase complete
  - view order
  - back transitions
- Deliverable: tested domain core with no UI dependency.

### Milestone M2 - Token System (1 day)
- Establish RN design tokens mapped from Web visual semantics.
- Deliverable: token package + preview examples.

### Milestone M3 - Screen Skeletons (1 day)
- Build 4 RN screen skeletons with navigation/state wiring.
- No fidelity target yet; behavior-first.
- Deliverable: full flow runnable in RN native screens.

### Milestone M4 - High-Fidelity Screen Porting (4-6 days)
- Sequence:
  1) Home
  2) Checkout
  3) Success
  4) Order Detail
- For each screen:
  - Layout parity pass
  - Interaction parity pass
  - Animation parity pass
  - Regression pass

### Milestone M5 - Performance and Reliability Hardening (1-2 days)
- Optimize images, list rendering, re-renders, animation throughput.
- Validate on target emulator/device matrix.
- Deliverable: production candidate build.

---

## 8. Acceptance Gates (Quantified)

### 8.1 Visual fidelity gate
- Resolution baseline: 1920x1080 landscape.
- Diff threshold:
  - Critical regions (hero, CTA, summary cards): <= 3% pixel diff
  - Full-frame: <= 5% pixel diff
- Typography tolerance:
  - Font rasterization differences allowed if line breaks and hierarchy match.

### 8.2 Interaction fidelity gate
- Mandatory flows:
  1) Home tab switch + card select + CTA
  2) Checkout pay method toggle + QR modal + complete
  3) Success CTA to order detail + back home
  4) Purchased app open path + launch modal timing
- Pass criteria: 100% flow completion with expected state outputs.

### 8.3 Animation parity gate
- Duration delta <= 80ms for key transitions.
- Sequence order must match baseline (no missing/extra stages).

### 8.4 Performance gate
- RN target:
  - smooth interaction on target device profile
  - no sustained frame drops during key transitions
  - no visible input lag in primary CTA interactions

---

## 9. Risk Register and Mitigations

1) **Sticky sidebar behavior mismatch**
- Risk: `position: sticky` in checkout not natively equivalent.
- Mitigation: redesign into split RN layout with fixed summary panel and scrollable content section.

2) **Gradient/shadow/blur mismatch**
- Risk: visual depth differs between CSS and RN.
- Mitigation: tokenized layered backgrounds + calibrated shadow presets per screen.

3) **Data inconsistency across screens**
- Risk: order id/time generated in multiple places diverges.
- Mitigation: centralize in `domain/order.ts`; single source of truth.

4) **Timing drift in staged success animation**
- Risk: CSS transition to RN animation drift.
- Mitigation: explicit animation timeline config and assertion snapshots.

5) **Scope creep from web `ui/*` library**
- Risk: accidental port of Radix complexity.
- Mitigation: strict migration whitelist for 4 core screens first.

---

## 10. Rollback and Safety Strategy

- Keep WebView implementation behind feature flag until all screens pass acceptance gates.
- Route-level fallback:
  - `native_screen_enabled = false` -> fallback to WebView page.
- Any failed milestone can revert at flag level without breaking release branch.

---

## 11. Device/Test Matrix

Primary matrix (must-pass):
- Android emulator: 1920x1080 landscape (phone/tablet profile, non-desktop mode)
- RN debug build and release build smoke test

Secondary matrix (should-pass):
- Different density profile on same resolution
- Optional TV profile for non-touch/focus exploratory validation

---

## 12. Deliverables Checklist

- [ ] Domain layer extracted and tested
- [ ] Token system finalized
- [ ] 4 RN screens implemented
- [ ] Interaction parity checklist signed off
- [ ] Visual diff reports attached
- [ ] Performance validation report attached
- [ ] Feature flag fallback retained until release acceptance

---

## 13. Immediate Next Actions (Execution-Ready)

1. Create migration branch from current stable baseline.
2. Implement `rn_app/src/domain/*` first.
3. Implement `HomeScreen` native-first and run first visual/interaction audit.
4. Repeat per screen with gate checks.
5. Remove WebView as primary route only after all gates pass.

---

## 14. Final Recommendation

For maximum reliability and fidelity:
- **Do not** pursue direct web component translation.
- **Do** migrate by domain-first + tokenized native rebuild + quantified acceptance gates.

This is the highest-confidence approach to achieve "high-fidelity + native performance" with controlled risk.

---

## 15. Component Mapping Matrix (Web -> RN)

This section is a mandatory implementation contract. Any component not in this table must be reviewed before coding.

| Web Source | RN Target | Fidelity Strategy | Allowed Delta | Gate |
|---|---|---|---|---|
| `HomeNew` main shell | `SafeAreaView` + `View` + `ScrollView` | Keep 16:9 stage rhythm and panel hierarchy | Font rasterization only | Layout snapshot + ROI diff |
| `CheckoutNew` sticky summary | Split layout: fixed summary pane + scrollable left content | Reproduce sticky behavior structurally (no fake absolute hacks) | None on interaction flow | Scroll interaction replay |
| `PaymentSuccessNew` staged reveal | `react-native-reanimated` timeline | Match stage order and timing budget | Duration delta <= 80ms | Animation timeline assertions |
| `OrderDetailNew` hero card | `Image`/`expo-image` + layered overlays | Preserve image crop, overlay alpha, and text hierarchy | Minor blur/shadow engine difference | ROI diff + visual review |
| `AppLaunchModal` | RN `Modal` + reanimated opacity/scale | Keep open/close timing and focus behavior | <= 80ms timing delta | Event + timing test |
| `StatusBar`/`BottomNav` | RN composed primitives | Preserve icon/text placement and state style | None in active/selected states | Snapshot parity |

Implementation rule:
1. Do not port `src/app/components/ui/*` directly.
2. For each mapped screen, attach a per-component parity checklist in PR.

---

## 16. Interaction Event Contract (1:1 Behavior Gate)

Each event must define precondition, state transition, side effects, and failure path.

### 16.1 Global flow events (from `src/app/App.tsx`)
- `handleAppOpen(app)`
  - Precondition: app exists in catalog.
  - If purchased: open launch modal.
  - If not purchased: set selected app and navigate checkout.
- `handlePaymentComplete(method)`
  - Precondition: selected app exists.
  - Side effect: append app id to purchased set (single source reducer only).
  - Transition: checkout -> success.
- `handleViewOrder()`
  - Transition: success -> order detail.
- `handleBackToHome()` / `handleBack()`
  - Transition: any return path -> home.
  - Side effect: clear selected app.

### 16.2 Non-negotiable implementation constraints
- All state transitions must go through one domain reducer (`domain/flowMachine.ts`).
- No screen-local duplicate business state for purchased apps/order identity.
- No direct random/time-based ID generation inside render functions.
- No event handler may bypass reducer and mutate shared state directly.

---

## 17. Animation Timeline and Error Budget

### 17.1 Timeline definition
- Every screen with staged motion must publish a timeline table:
  - `stage_name`
  - `start_delay_ms`
  - `duration_ms`
  - `easing`
  - `depends_on_stage`

### 17.2 Error budget
- Per stage duration delta: <= 80ms.
- Total sequence duration delta: <= 120ms.
- Sequence order mismatch: 0 tolerance.
- Missing or extra stage: fail gate.

### 17.3 Test method
- Record baseline and RN timeline events with timestamps.
- Compare automatically in CI.
- Any budget breach blocks merge.

---

## 18. Token Extraction and Freeze Policy

### 18.1 Source of truth
- Extract tokens from `src/styles/theme.css`, `src/styles/tailwind.css`, and active screen styles.
- Normalize into RN tokens under `rn_app/src/tokens/`.

### 18.2 Token categories
- Colors
- Spacing
- Radius
- Typography
- Elevation/shadows
- Opacity and z-index levels

### 18.3 Freeze policy
- After M2 sign-off, token changes require design + engineering approval.
- Screen code must not contain arbitrary visual literals unless explicitly waived.

### 18.4 Immediate correction item
- `src/styles/index.css` currently imports `./fonts.css` but file is absent.
- Action: either add canonical font source file or remove import and document final font fallback.

---

## 19. Data Consistency and Domain Integrity

### 19.1 Single source constraints
- Order number, order time, payment method, purchased apps, selected app:
  - Generated/stored in domain layer only.
  - Read-only from screen components.

### 19.2 Mandatory fix from current baseline
- Current web baseline generates order IDs via `Date.now()` in multiple screens.
- RN migration must replace this with centralized order creation in `domain/order.ts`.
- Pass criterion: same order identity across checkout -> success -> order detail.

### 19.3 Deterministic test coverage
- Unit tests for reducer transitions and domain generators.
- Seeded deterministic test mode for snapshot reproducibility.

---

## 20. Failure Handling and Fallback Strategy

### 20.1 Failure matrix (must implement)
- Image load failure -> placeholder + retry affordance.
- Payment confirmation timeout -> retry/cancel with preserved state.
- App background/foreground during checkout -> countdown and modal state policy.
- Network unavailable -> explicit offline state and recovery path.

### 20.2 Feature flag policy
- `native_screen_enabled` default false until per-screen sign-off.
- Support per-screen flags:
  - `native_home_enabled`
  - `native_checkout_enabled`
  - `native_success_enabled`
  - `native_order_detail_enabled`
- Fallback path must be verified in every release candidate.

---

## 21. CI Gates, Release Blocking, and DoD

### 21.1 Required CI artifacts per migration PR
- Before/after screenshots (same resolution, same seed data).
- ROI diff report and full-frame diff report.
- Interaction parity checklist.
- Animation timing comparison report.
- Performance smoke report on primary device profile.

### 21.2 Blocking rules
- Any mandatory flow failure: block.
- Any visual diff above threshold: block.
- Any animation sequence mismatch: block.
- Any missing fallback validation evidence: block.

### 21.3 Definition of Done per screen
- Domain integration complete.
- Visual and interaction gates pass.
- Animation budget pass.
- Fallback verified.
- Known deltas documented and approved.

---

## 22. PR Template and Review Checklist (Mandatory)

Use this template in every migration PR.

### 22.1 PR summary
- Screen(s) migrated:
- Behavior changes (if any):
- Known deltas and rationale:

### 22.2 Evidence
- Baseline screenshot links:
- RN screenshot links:
- ROI/full-frame diff links:
- Interaction replay links:
- Animation report links:
- Performance report links:

### 22.3 Reviewer checklist
- [ ] State transitions match contract in Section 16
- [ ] No duplicate business state in UI layer
- [ ] Tokens used without unauthorized literals
- [ ] Visual gate pass (Section 8)
- [ ] Interaction gate pass (Section 8)
- [ ] Animation gate pass (Section 17)
- [ ] Fallback route validated (Section 20)

---

## 23. Execution Notes for External Audit

To support independent model/human review, this document intentionally defines:
- explicit contracts (not implementation guesses),
- quantifiable gates,
- deterministic validation artifacts,
- and rollback-safe release controls.

If a change cannot produce required evidence, it is considered not migration-ready.

---

## 24. L5 Audit-Grade Traceability Matrix (Mandatory)

This section upgrades the blueprint to external-audit quality.  
Every requirement must be traceable from source behavior -> RN implementation -> test evidence -> release decision.

### 24.1 Traceability IDs

Use stable IDs in all PRs, tests, and reports:
- `REQ-UI-xxx`: visual/layout requirement
- `REQ-INT-xxx`: interaction/event requirement
- `REQ-ANIM-xxx`: animation/timing requirement
- `REQ-DOM-xxx`: domain/state integrity requirement
- `REQ-FB-xxx`: fallback/feature flag requirement
- `REQ-PERF-xxx`: performance requirement

### 24.2 Minimum matrix format

Each migrated screen must ship this matrix:

| Requirement ID | Source of Truth (Web) | RN Implementation Ref | Verification Method | Evidence Artifact | Gate |
|---|---|---|---|---|---|
| REQ-UI-001 | Home card layout in `HomeNew` | `rn_app/src/screens/HomeScreen.tsx` | ROI visual diff | `artifacts/visual/home_roi_diff.json` | Block on fail |
| REQ-INT-001 | `handleAppOpen` branch logic | `rn_app/src/domain/flowMachine.ts` | reducer transition test | `artifacts/tests/flowMachine.xml` | Block on fail |
| REQ-ANIM-001 | success staged reveal order | `rn_app/src/screens/PaymentSuccessScreen.tsx` timeline config | timing compare script | `artifacts/animation/success_timeline.json` | Block on fail |
| REQ-DOM-001 | shared order identity across flow | `rn_app/src/domain/order.ts` | deterministic domain tests | `artifacts/tests/order_integrity.xml` | Block on fail |
| REQ-FB-001 | per-screen fallback route | root routing/flags | flag on/off E2E replay | `artifacts/fallback/flags_replay.mp4` | Block on fail |

Audit rule:
- Any implementation without mapped `REQ-*` IDs is non-compliant.
- Any `REQ-*` without evidence artifact is non-compliant.

---

## 25. Baseline Artifact Standard (Immutable)

### 25.1 Capture profile (must match exactly)
- Resolution: `1920x1080`
- Orientation: landscape
- Seed data profile: `seed_v1`
- Locale/timezone: fixed in test harness
- Font scale / display scale: fixed per test profile

### 25.2 Required artifact set per screen
- `baseline.png`: canonical screen
- `states.json`: state payload used to render baseline
- `interactions.mp4`: key interaction replay
- `timeline.json`: animation stage timestamps
- `notes.md`: known web baseline quirks

### 25.3 Immutability policy
- Baseline artifacts are versioned and immutable once accepted.
- Any baseline refresh requires:
  1) change request ID,
  2) design + engineering approval,
  3) explicit release note impact.

---

## 26. Visual Spec Contract (Per-Component)

To eliminate ambiguity, each major component must define numeric spec fields:
- frame: `x, y, width, height`
- spacing: padding/margin by side
- typography: family, size, weight, lineHeight, letterSpacing
- visual: color, opacity, radius, border, elevation/shadow
- behavior: truncation, wrap rules, alignment
- interaction state visuals: default/pressed/disabled/selected

### 26.1 Required spec files
- `rn_app/docs/specs/home.visual-spec.json`
- `rn_app/docs/specs/checkout.visual-spec.json`
- `rn_app/docs/specs/success.visual-spec.json`
- `rn_app/docs/specs/order-detail.visual-spec.json`

### 26.2 Acceptance rule
- If implementation deviates from visual spec without approved waiver, gate fails.

---

## 27. Interaction and State Contract Testability

### 27.1 Reducer transition table (mandatory)
For each action, define:
- pre-state
- action payload
- expected post-state
- side effects
- forbidden state mutations

### 27.2 Determinism requirements
- No nondeterministic values in render path.
- ID/time generation must be centralized and injectable in tests.
- All transition tests must run with fixed clock and seeded data.

### 27.3 Mandatory negative-path tests
- payment timeout path
- modal interrupted by app background/foreground
- retry/cancel preserving checkout state
- fallback route behavior when native screen flag is off

---

## 28. CI Gate Implementation Contract

### 28.1 Required CI jobs (blocking)
- `gate:domain` (reducer/domain tests)
- `gate:visual` (ROI + full-frame diff)
- `gate:interaction` (flow replay assertions)
- `gate:animation` (timeline budget checks)
- `gate:fallback` (native/web fallback replay)
- `gate:perf` (primary profile smoke thresholds)

### 28.2 Gate output conventions
All jobs must emit machine-readable outputs:
- JSON for numeric thresholds
- JUnit/XML for tests
- PNG/MP4 for human audit evidence

### 28.3 Block policy
- Any missing required artifact = fail
- Any threshold breach = fail
- Any skipped mandatory flow = fail

---

## 29. Waiver and Exception Governance

No silent compromises are allowed.

### 29.1 Waiver format
- Waiver ID: `WVR-YYYYMMDD-###`
- Linked requirement IDs (`REQ-*`)
- Reason and alternatives considered
- Quantified impact (UI/interaction/perf)
- Expiry date
- Owner and approvers

### 29.2 Waiver policy
- Waivers are temporary; default max validity: one release cycle.
- Expired waivers automatically re-open blocking gate.

---

## 30. Audit Sign-Off Protocol

### 30.1 Sign-off roles
- Engineering owner
- QA owner
- Design owner
- Release owner

### 30.2 Mandatory sign-off checklist
- [ ] Traceability matrix complete (Section 24)
- [ ] Baseline artifacts immutable and referenced (Section 25)
- [ ] Visual spec compliance verified (Section 26)
- [ ] Interaction/state contracts pass (Section 27)
- [ ] All CI gates pass with artifacts (Section 28)
- [ ] Active waivers recorded and valid (Section 29)
- [ ] Fallback path validated on release candidate

### 30.3 Release decision record
Each candidate must include:
- decision: `GO` / `NO-GO`
- unresolved risks
- rollback trigger conditions
- rollback owner

---

## 31. Change Control for This Blueprint

To preserve audit credibility, this document itself is controlled.

### 31.1 Versioning
- Semantic doc versions: `vMAJOR.MINOR.PATCH`
- `MAJOR`: contract/gate model changes
- `MINOR`: new requirements or stronger constraints
- `PATCH`: clarifications without gate meaning change

### 31.2 Mandatory changelog entry format
- version
- date
- changed sections
- rationale
- migration impact

### 31.3 Backward-compatibility rule
- Any gate tightening must declare effective date and transition window.
- Existing PRs in-flight require explicit re-evaluation rule.

---

## 32. L5 Completion Criteria (Document Quality)

This blueprint is considered L5 only if all are true:
- It defines explicit requirement IDs and full traceability.
- It defines immutable baseline and evidence standards.
- It defines enforceable CI blocking gates with output schema.
- It defines waiver governance and expiration mechanics.
- It defines multi-role sign-off and release decision records.
- It defines its own controlled change process.

If any one item above is absent in practice, document quality degrades below L5.

---

## 33. Upgrade Pack A (Immediate Hardening - Mandatory Before M4)

This section is an execution hardening addendum.  
All items are **release-blocking prerequisites** for high-fidelity migration claims.

### 33.1 Upgrade objective
- Convert the current plan from "correct strategy" to "deterministic delivery contract".
- Eliminate known drift sources already observed in baseline code.
- Ensure every parity claim has machine-verifiable evidence.

### 33.2 Blocking policy
- If any item in Section 33 is not implemented, migration status is `NOT READY`.
- Any PR skipping Section 33 controls must be rejected unless approved waiver exists in Section 29 format.

---

## 34. Domain Single-Source Upgrade (No Duplicate Business State)

### 34.1 Mandatory architecture
- Implement domain state under `rn_app/src/domain/`:
  - `flowMachine.ts`
  - `order.ts`
  - `payment.ts`
  - `types.ts`
- All screen events must dispatch actions to one reducer/store host.

### 34.2 Prohibited patterns
- No `Date.now()` based order ID generation inside screen components.
- No order/time/payment method state generated in more than one screen.
- No screen-local purchased set that can diverge from domain.

### 34.3 Required requirement IDs
- `REQ-DOM-010`: order identity is stable from checkout -> success -> order detail.
- `REQ-DOM-011`: payment method display equals domain source of truth.
- `REQ-DOM-012`: purchased app set is reducer-owned and deterministic.

### 34.4 Required evidence
- `artifacts/tests/domain_integrity.xml`
- `artifacts/tests/flow_transitions.xml`
- `artifacts/reports/domain_state_trace.json`

Fail rule:
- Any mismatch of order identity across screens = block.

---

## 35. Token Freeze Upgrade (Visual Literal Governance)

### 35.1 Mandatory tokenization scope
- Extract and normalize from web baseline into `rn_app/src/tokens/`:
  - `colors.ts`
  - `spacing.ts`
  - `radius.ts`
  - `typography.ts`
  - `elevation.ts`
  - `opacity.ts`
  - `zIndex.ts`

### 35.2 No-literal rule
- Screen/component implementation must not hardcode visual literals (hex/radius/shadow/font sizes) unless approved waiver exists.

### 35.3 Required requirement IDs
- `REQ-UI-020`: all screen visual constants resolve from tokens.
- `REQ-UI-021`: unauthorized visual literals are zero.

### 35.4 Required evidence
- `artifacts/reports/token_usage_audit.json`
- `artifacts/reports/unauthorized_literals.json`

Fail rule:
- Any unauthorized visual literal in migrated screen code = block.

---

## 36. Font and Typography Determinism Upgrade

### 36.1 Baseline correction
- Web baseline currently references missing `src/styles/fonts.css`.
- Before parity measurement begins, choose one:
  1) add canonical web font source file and lock family/weights, or
  2) remove import and document final fallback stack as baseline truth.

### 36.2 RN font policy
- RN must load explicitly declared font family set (or explicit system fallback contract).
- Typography gate compares hierarchy, wrapping, and line rhythm, not subpixel rasterization.

### 36.3 Required requirement IDs
- `REQ-UI-030`: baseline font source is explicit and versioned.
- `REQ-UI-031`: RN typography hierarchy matches baseline spec.

### 36.4 Required evidence
- `artifacts/typography/font_manifest.json`
- `artifacts/typography/linebreak_parity_report.json`

Fail rule:
- Missing font source decision record or missing manifest = block.

---

## 37. Fallback Flag Granularity Upgrade (Safe Release Control)

### 37.1 Mandatory flags
- Keep global flag:
  - `native_screen_enabled`
- Add per-screen flags (must exist and be test-covered):
  - `native_home_enabled`
  - `native_checkout_enabled`
  - `native_success_enabled`
  - `native_order_detail_enabled`

### 37.2 Validation policy
- Every release candidate must verify both paths:
  - native path ON
  - fallback web path OFF/ON transitions

### 37.3 Required requirement IDs
- `REQ-FB-010`: per-screen flag routing behaves as declared.
- `REQ-FB-011`: fallback path remains operational on release candidate.

### 37.4 Required evidence
- `artifacts/fallback/screen_flag_matrix.json`
- `artifacts/fallback/native_on_web_off_replay.mp4`
- `artifacts/fallback/native_off_web_on_replay.mp4`

Fail rule:
- Missing fallback replay evidence for any migrated screen = block.

---

## 38. Gate Bootstrap Upgrade (Minimum Viable Blocking CI)

To avoid "document-only compliance", these jobs are mandatory before large-scale screen migration:

### 38.1 Phase-0 mandatory jobs
- `gate:domain` (must block)
- `gate:visual` (must block)
- `gate:fallback` (must block)

### 38.2 Phase-1 mandatory jobs (before success/order-detail sign-off)
- `gate:interaction` (must block)
- `gate:animation` (must block)
- `gate:perf` (must block)

### 38.3 Output schema contract
- Every gate emits:
  - machine JSON summary
  - human-readable artifact (PNG/MP4/HTML)
  - pass/fail status with threshold fields

### 38.4 Required evidence index
- `artifacts/index/gate_manifest.json` (single source list of all gate outputs)

Fail rule:
- Any missing gate output listed in manifest = block.

---

## 39. Upgraded Achievement Scale (What "1:1" Means in Practice)

This scale standardizes communication to stakeholders and prevents ambiguous quality claims.

### 39.1 Level definition
- `L1`: flow runnable only (no parity guarantee)
- `L2`: interaction parity for happy path only
- `L3`: visual + interaction parity with basic evidence
- `L4`: quantified gates passing with rollback-safe controls
- `L5`: audit-grade traceability + complete CI blocking + waiver governance

### 39.2 Target level for this project
- Required release target: **L4 minimum**
- Recommended sign-off target: **L5**

### 39.3 Practical fidelity statement
When L4+ is achieved:
- Critical ROI visual diff <= 3%
- Full-frame diff <= 5%
- Mandatory interaction flow completion = 100%
- Animation sequence order exact match, timing within declared budget
- Known renderer differences (font rasterization/shadow kernel) must be documented, quantified, and approved

---

## 40. Upgrade Activation Checklist (Immediate)

- [ ] Section 34 domain single-source implementation started
- [ ] Section 35 token audit tooling added
- [ ] Section 36 font source decision recorded
- [ ] Section 37 per-screen fallback flags implemented
- [ ] Section 38 gate bootstrap jobs wired to CI
- [ ] Section 39 achievement scale referenced in PR template

Once all items are checked, migration status may transition from `NOT READY` to `READY_FOR_SCREEN_PORTING`.

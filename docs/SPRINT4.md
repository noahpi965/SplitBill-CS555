# Sprint 4 — Polish & Final Delivery

Sprint goal: *a user can sign in with a social account, categorize expenses and review their monthly
spending; group members can chat, comment on bills, get notifications and export the ledger; creditors can
approve the payments they receive.*

## Story ↔ code ↔ tests

| Story | Owner | Backend | Frontend | Tests |
|-------|-------|---------|----------|-------|
| US13 Social Media Login | LennyBoyBoy | `routes/social.py` | `components/GoogleSignIn.jsx`, `Login.jsx`, `Register.jsx` | `tests/test_us13_social_login.py` · `__tests__/GoogleSignIn.test.jsx` |
| US36 Personal Analytics | LennyBoyBoy | `routes/analytics.py` | `pages/Analytics.jsx` | `tests/test_us36_personal_analytics.py` · `__tests__/Analytics.test.jsx` |
| US23 Categorize Expenses | noahpi965 | `categories.py`, `routes/bills.py` | `components/categories.jsx`, `AddBill`, `EditBill`, `GroupBills` | `tests/test_us23_categorize_expenses.py` · `__tests__/categories.test.jsx` |
| US30 Payment Approval | noahpi965 | `routes/payments.py` | `pages/BalanceSummary.jsx` | `tests/test_us30_payment_approval.py` |
| US32 Group Chat | Theodore-Genius | `routes/chat.py` | `pages/Chat.jsx` | `tests/test_us32_group_chat.py` |
| US33 Bill Comments | Theodore-Genius | `routes/comments.py` | `components/BillComments.jsx`, `GroupBills.jsx` | `tests/test_us33_bill_comments.py` · `__tests__/BillComments.test.jsx` |
| US34 Notifications | Mike-Prez351 | `notify.py`, `routes/notifications.py` | `components/NotificationBell.jsx` | `tests/test_us34_bill_notifications.py` · `__tests__/NotificationBell.test.jsx` |
| US37 CSV Export | Mike-Prez351 | `routes/export.py` | `pages/GroupDetail.jsx` | `tests/test_us37_export_ledger_csv.py` |
| Integration | team | all | – | `tests/test_sprint4_integration.py` |

Suggested PR split (one PR per member, two stories each, as agreed in planning):
`feature/us13-us36-login-analytics`, `feature/us23-us30-categories-approval`,
`feature/us32-us33-chat-comments`, `feature/us34-us37-notifications-export`.
Merge order: US23 → US30 → US33 → US34 (notifications are emitted from bills, comments and payments) → the rest.

## Definition of done checklist
- [x] Feature works end to end (API + UI), including error / empty / unauthorised states
- [x] ≥ 2 automated tests per story, plus an integration test and UI tests
- [x] CI green: `ruff` lint, `pytest`, `vitest`, `vite build`
- [x] README updated: description, team, setup, screenshots
- [ ] Reviewed and approved by a teammate through a GitHub PR

## Final demo script (8–10 min)

Prep: `seed_demo.py` data (see README), two browser windows (Alice and Bob), `GOOGLE_CLIENT_ID` set.

1. **US13 (1 min)** Log out → *Continue with Google* → lands signed in. Mention: first login creates the account, same verified email links to an existing one.
2. **US23 (1.5 min)** Add Bill → pick *Food* from the category list (also show *Custom…*). Group Bills → filter by category, change a bill's category from its card.
3. **US33 (1 min)** Open *Comments* on a bill card as Bob, write a comment; show the count update.
4. **US34 (1 min)** Alice's 🔔 badge lights up; open it, click the notification (jumps to the bills). Optionally *Enable desktop alerts*.
5. **US32 (1 min)** Chat page: Alice and Bob exchange messages live (≈3 s polling).
6. **US30 (2 min)** Balance → Bob clicks **I've paid**; balance unchanged, status *Awaiting Alice*. Alice sees it under *Payments awaiting approval* → **Approve** → debt settled, Bob is notified. Show **Reject** on another request.
7. **US36 (1 min)** My Spending: totals, category split, vs-last-month, 6-month trend — Alice's *share*, not the group total.
8. **US37 (1 min)** Group page → *Download CSV*; open in a spreadsheet.
9. **Engineering (30 s)** Green CI badge, test counts (`pytest`: 115, `vitest`: 21).

## Retrospective — whole project journey (DRAFT: team to edit before submitting)

**What went well**
- One file of tests per story and green CI on every PR kept merges safe; by Sprint 4 adding a feature rarely broke an old one (all Sprint 1–3 tests still pass unchanged).
- Small vertical slices (API → UI → tests) per story made demos easy.
- Rotating roles (Scrum Master / Tech Lead / Product Owner) meant every member ran a ceremony.

**What didn't**
- Bills identify people by *display name*, not account ID, and bills are not restricted to group members. Sprint 4 features (payments, analytics, notifications) therefore match on the signed-in user's name — fragile if two members share a name or someone renames themselves.
- Chat and notifications use polling, not WebSockets / Web Push: simple and testable, but not instant and not delivered when the tab is closed.
- Real email delivery (password reset) and real Google login were only verified with mocks / local config.

**Biggest lesson**
- Writing the acceptance criteria and tests *before* the UI is what kept scope under control; the stories that slipped in earlier sprints were the ones without clear criteria.

**Concrete improvement actions (for the next iteration / any future work)**
1. Migrate `Bill.paid_by` / `BillParticipant.user_name` to `user_id` foreign keys and enforce group membership on bill endpoints (owner: Tech Lead).
2. Replace polling with Server-Sent Events or WebSockets for chat, and add Web Push with a service worker (owner: whoever picks up US32/US34).
3. Add a Playwright smoke test of the login → bill → approval flow to CI (owner: Scrum Master).

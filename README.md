# SplitBill — CS555 Agile Project

[![CI](https://github.com/noahpi965/SplitBill-CS555/actions/workflows/ci.yml/badge.svg)](https://github.com/noahpi965/SplitBill-CS555/actions/workflows/ci.yml)

**SplitBill** is a shared-expense app for roommates, trips and couples. Create a group, add bills, split them
equally or by custom percentages, see who owes whom, and settle up — with group chat, bill comments,
notifications, spending analytics and CSV export to keep everyone on the same page.

Built with **React** (frontend) + **Flask** (backend) + **SQLite** (database).

## Team

| Member | GitHub | Role (Sprint 4) | Sprint 4 stories |
|--------|--------|-----------------|------------------|
| Tianyi Pi | [@noahpi965](https://github.com/noahpi965) | Developer | US23 Categorize Expense Items · US30 Creditor Payment Approval |
| Michael Lamaze | [@Theodore-Genius](https://github.com/Theodore-Genius) | Technical Lead | US32 In-App Group Chat Room · US33 Comment on Specific Bill Cards |
| Michael Preziosi | [@Mike-Prez351](https://github.com/Mike-Prez351) | Scrum Master | US34 Bill Activity Push Notifications · US37 Export Group Ledger to CSV |
| Leonard Weber | [@LennyBoyBoy](https://github.com/LennyBoyBoy) | Product Owner | US13 Social Media Third-Party Login · US36 Monthly Personal Spending Analytics |

Story board: <https://github.com/users/noahpi965/projects/1>

## Screenshots

| | |
|---|---|
| **Sign in with Google (US13)** ![Login](docs/screenshots/login.png) | **Categories + bill comments (US23, US33)** ![Group bills](docs/screenshots/group-bills.png) |
| **Creditor approves payments (US30)** ![Balance](docs/screenshots/balance-approval.png) | **Group chat (US32)** ![Chat](docs/screenshots/chat.png) |
| **Notifications (US34)** ![Notifications](docs/screenshots/notifications.png) | **My spending analytics (US36)** ![My spending](docs/screenshots/my-spending.png) |
| **Export ledger to CSV (US37)** ![Export](docs/screenshots/group-detail-export.png) | **Category picker when adding a bill (US23)** ![Add bill](docs/screenshots/add-bill-category.png) |

## Quick Start

### 1. Backend (Flask, port 5001)
```bash
cd backend
python3 -m venv venv && source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

### 2. Frontend (Vite, port 3000)
```bash
cd frontend
npm install
npm run dev          # then open http://localhost:3000
```

### 3. Optional: demo data
```bash
cd backend && source venv/bin/activate
DATABASE_URL=sqlite:////tmp/splitbill-demo.db python seed_demo.py      # create the demo database
DATABASE_URL=sqlite:////tmp/splitbill-demo.db python app.py            # run the API against it
```
Then log in as `alice@example.com`, `bob@example.com` or `carol@example.com` with password `Secret123`.
(Without `DATABASE_URL` the app uses `backend/instance/splitbill.db`.)

### 4. Optional: enable "Continue with Google" (US13)
Google login needs a free OAuth **client ID** (no client secret is required — the server just validates the ID token with Google):

1. Open [Google Cloud Console → APIs & Services → Credentials](https://console.cloud.google.com/apis/credentials) and create an **OAuth client ID** of type **Web application**.
2. Add `http://localhost:3000` under **Authorized JavaScript origins**.
3. Start the backend with the client ID: `GOOGLE_CLIENT_ID=1234-abc.apps.googleusercontent.com python app.py`.

The frontend asks the backend (`GET /api/auth/providers`) for the client ID, so it needs no config. Without
`GOOGLE_CLIENT_ID` the Google button is replaced by a short hint and password login works as before.
A first-time Google user gets an account automatically; a Google user whose verified email already has a
SplitBill account is linked to it.

### Other environment variables
| Variable | Purpose |
|----------|---------|
| `GOOGLE_CLIENT_ID` | Enables Google login (above) |
| `DATABASE_URL` | SQLAlchemy URL, default `sqlite:///splitbill.db` |
| `FRONTEND_URL` | Base URL used in password-reset emails (default `http://localhost:3000`) |
| `SMTP_HOST` `SMTP_PORT` `SMTP_USER` `SMTP_PASSWORD` `SMTP_FROM` | Send real emails (otherwise they only go to the in-process outbox) |

## Running the tests

```bash
# Backend: unit + integration tests (pytest)
cd backend && source venv/bin/activate
pytest tests/ -v

# Frontend: UI component tests (vitest + Testing Library)
cd frontend
npm test
```

Every user story has its own test file (`backend/tests/test_usNN_*.py`); `test_sprint4_integration.py` walks
one trip through every Sprint 4 feature (Google sign-in → bill → notification → comment → chat → payment
approval → analytics → CSV export). UI tests live in `frontend/src/__tests__/`.

## CI

GitHub Actions ([`ci.yml`](.github/workflows/ci.yml)) runs on every push and pull request to `main`:

- **Backend Tests**: install deps, lint with `ruff`, run `pytest`
- **Frontend Build**: install deps, run `vitest`, run `npm run build`

## Project Structure

```
SplitBill-CS555/
├── backend/
│   ├── app.py              # App factory, config, blueprint registration
│   ├── models.py           # SQLAlchemy models
│   ├── categories.py       # Built-in expense categories (US23)
│   ├── notify.py           # Notification fan-out helpers (US34)
│   ├── mailer.py           # Email helper (password reset)
│   ├── simplify.py         # Debt simplification (US27)
│   ├── seed_demo.py        # Demo data
│   ├── routes/
│   │   ├── bills.py        # Bills, balances, settlements, reminders, categories
│   │   ├── auth.py         # Register, login, reset password, profile
│   │   ├── social.py       # Google login (US13)
│   │   ├── groups.py       # Groups, members, invites
│   │   ├── payments.py     # Payment requests + creditor approval (US30)
│   │   ├── chat.py         # Group chat (US32)
│   │   ├── comments.py     # Bill comments (US33)
│   │   ├── notifications.py# Notifications (US34)
│   │   ├── analytics.py    # Personal spending analytics (US36)
│   │   ├── export.py       # Ledger CSV export (US37)
│   │   └── reports.py      # Group monthly report (US06)
│   └── tests/              # One test file per story + integration test
├── frontend/
│   └── src/
│       ├── App.jsx, api.js
│       ├── components/     # Avatar, GoogleSignIn, BillComments, NotificationBell, categories
│       ├── pages/          # One page per feature (Chat, Analytics, GroupBills, ...)
│       └── __tests__/      # vitest UI tests
└── docs/                   # Screenshots and Sprint 4 notes
```

## User stories

### Sprint 1
| # | Story | Endpoint |
|---|-------|----------|
| US01 | Add a Shared Bill | `POST /api/bills` |
| US04 | View Group Bills | `GET  /api/bills` |
| US05 | View Balance Summary | `GET  /api/balance` |
| US06 | View Monthly Report | `GET  /api/reports/monthly` |

### Sprint 2
| # | Story | Owner | Endpoint |
|---|-------|-------|----------|
| US02 | Custom Split Rule | noahpi965 | `POST /api/bills` (`split_type=custom`) |
| US03 | Send Payment Reminder | Mike-Prez351 | `POST /api/reminders` |
| US07 | Edit Existing Bill | Theodore-Genius | `PUT /api/bills/<id>` |
| US08 | Mark Debt as Settled | Mike-Prez351 | `POST /api/settlements` |
| US09 | Delete Erroneous Bill | Theodore-Genius | `DELETE /api/bills/<id>` |
| US10 | Remove Participant from Bill | noahpi965 | `PUT /api/bills/<id>` |
| US11 | User Account Registration | LennyBoyBoy | `POST /api/auth/register` |
| US12 | User Login | LennyBoyBoy | `POST /api/auth/login` |

### Sprint 3
| # | Story | Endpoint |
|---|-------|----------|
| US14 | Password Reset via Email | `POST /api/auth/forgot-password`, `/api/auth/reset-password` |
| US15 | Update Profile & Avatar | `PUT /api/auth/profile` |
| US16 | Create Expense Group | `POST /api/groups` |
| US17 | Join Group via Invite Link / QR | `GET /api/invites/<code>`, `POST /api/invites/<code>/join` |
| US18 | View Group Members and Roles | `GET /api/groups/<id>/members` |
| US19 | Remove Member from Group | `DELETE /api/groups/<id>/members/<member_id>` |
| US27 | Simplify Debts | `GET /api/balance?simplify=true`, `PUT /api/groups/<id>` |
| US31 | Settlement Transaction History | `GET /api/settlements` |

### Sprint 4 — Polish & final delivery
| # | Story | Owner | Endpoints | UI |
|---|-------|-------|-----------|----|
| US13 | Social Media Third-Party Login (Google) | LennyBoyBoy | `GET /api/auth/providers`, `POST /api/auth/social/google` | Login / Register pages |
| US23 | Categorize Expense Items | noahpi965 | `GET /api/categories`, `PUT /api/bills/<id>/category`, `GET /api/bills?category=` | Category picker, badges, filter, quick re-categorize |
| US30 | Creditor Payment Approval | noahpi965 | `POST /api/payments`, `GET /api/payments`, `POST /api/payments/<id>/approve\|reject\|cancel` | Balance page |
| US32 | In-App Group Chat Room | Theodore-Genius | `GET/POST /api/groups/<id>/messages` | Chat page (polls every 3 s) |
| US33 | Comment on Specific Bill Cards | Theodore-Genius | `GET/POST /api/bills/<id>/comments`, `DELETE /api/bills/<id>/comments/<cid>` | Comment thread on each bill card |
| US34 | Bill Activity Push Notifications | Mike-Prez351 | `GET /api/notifications`, `POST /api/notifications/<id>/read`, `POST /api/notifications/read-all` | Navbar bell + optional browser (desktop) notifications |
| US36 | Monthly Personal Spending Analytics | LennyBoyBoy | `GET /api/analytics/monthly?year=&month=` | My Spending page |
| US37 | Export Group Ledger to CSV | Mike-Prez351 | `GET /api/groups/<id>/export?start=&end=` | Group page → Download CSV |

Design notes
- **Payments (US30):** "I've paid" creates a *pending* request; the balance only changes when the creditor approves (which writes the settlement). Partial payments are allowed; only one pending request per debtor/creditor pair; the debtor can cancel.
- **Notifications (US34):** the API stores a notification for every group member except the person who acted (bill added/edited/deleted, comment posted, payment requested/approved/rejected). The browser polls and, if you click *Enable desktop alerts*, raises native browser notifications. Real Web Push (service worker + VAPID keys) was deliberately left out to keep the app self-hosted and simple.
- **Chat / comments / export / analytics** require login and group membership; non-members get `403`.
- **CSV export** neutralises spreadsheet formulas (a title like `=HYPERLINK(...)` is exported as text) and includes a UTF-8 BOM so Excel shows names correctly.
- **Known limitation:** bills still identify people by display name (as in earlier sprints); analytics, payments and notifications match on the signed-in user's display name.

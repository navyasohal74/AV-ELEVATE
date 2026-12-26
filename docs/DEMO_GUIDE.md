# NEXORA 90 — Three-Persona Demo Guide

> Security note: Actual passwords are **never** stored in documentation or source control. Before running the walkthrough, provision your own local development password via `python -m app.db.provision_demo_users`.

## Seeded Demo Accounts (`@nexora90.local`)

### New Joiners (Employee Role)
| Name | Email | Department | Progress | Scenario |
| --- | --- | --- | --- | --- |
| Dev Malhotra | `dev.malhotra@nexora90.local` | Technology | 75% | Technical training completed; manager feedback pending (`watch`) |
| Isha Khanna | `isha.khanna@nexora90.local` | Technology | 45% | Job-specific training & role shadowing in progress |
| Karan Bedi | `karan.bedi@nexora90.local` | HR | 90% | 90-day milestone review approaching |
| Meera Sethi | `meera.sethi@nexora90.local` | HR | 35% | Mandatory POSH training & orientation pending (`at_risk`) |
| Arjun Rao | `arjun.rao@nexora90.local` | Customer Success | 60% | Customer/product training done; business overview pending |

### Hiring Managers & HR Lead
| Name | Email | Role | Assigned Direct Reports |
| --- | --- | --- | --- |
| Aditya Mehra | `aditya.mehra@nexora90.local` | Manager | Dev Malhotra |
| Rhea Kapoor | `rhea.kapoor@nexora90.local` | Manager | Isha Khanna |
| Manav Khanna | `manav.khanna@nexora90.local` | Manager | Arjun Rao |
| Sonal Arora | `sonal.arora@nexora90.local` | HR (+ Manages 2) | Karan Bedi, Meera Sethi |

---

## Walkthrough Script

### Persona 1: New Joiner (`dev.malhotra@nexora90.local`)
1. Open `/login` and sign in with your provisioned password. Confirm redirect to `/employee`.
2. Review overall progress (75%), current phase, upcoming milestones, and recommendations.
3. Open **My Journey** (`/employee/timeline`) — inspect the 3 phases and note that manager-owned tasks are locked.
4. Open **Document Centre** (`/employee/documents`), **Learning Centre** (`/employee/resources`), and **Development** (`/employee/development`).
5. Open **Notifications** (`/employee/notifications`) — confirm only employee-owned alerts appear (not Aditya's manager-feedback alert).
6. Open **AI Copilot** (`/employee/copilot`) and ask: *"What should I focus on this week?"* or *"Explain the leave policy."* Observe live RAG citations.
7. Sign out. Confirm visiting `/employee` redirects back to `/login`.

### Persona 2: Hiring Manager (`aditya.mehra@nexora90.local`)
1. Sign in as Aditya Mehra. Confirm **Assigned Employees** shows only `Dev Malhotra`.
2. Open **Smart Nudges** (`/manager/nudges`) — confirm `MISSING_MANAGER_FEEDBACK` attributes ownership to **Aditya Mehra**, not Dev.
3. Open **Approval Centre** (`/manager/approvals`) — inspect evidence, propose an intervention from a nudge (optionally using Gemini), approve it, and execute it once. Verify audit history logs every action and duplicate execution is blocked.
4. Open **AI Manager Copilot** (`/manager/copilot`) and ask: *"Which onboarding blockers require my attention?"*
5. Sign in briefly as Dev Malhotra again and open **Support Actions** (`/employee/support`) to confirm Dev sees the approved support update without internal root-cause hypotheses or audit notes.

### Persona 3: HR Operations (`sonal.arora@nexora90.local`)
1. Sign in as Sonal Arora. Confirm `/hr` shows organisation-wide KPIs (5 joiners), department/phase Recharts analytics, and directory filters.
2. Open **Health & Feedback** (`/hr/health`) — note small-cohort suppression for single-employee departments.
3. Open **Friction & Nudges** (`/hr/friction`) — inspect severity breakdown, blocker rules, and manual evaluation / scheduler controls.
4. Open **Interventions** (`/hr/interventions`) — inspect org-wide approval queue and outcome metrics (note correlation vs. causation disclosure).
5. Open **Onboarding Memory** (`/hr/memory`) — verify `Customer Success` (`n=1`) is suppressed while recurring patterns across larger cohorts appear with evidence levels.
6. Open **AI HR Copilot** (`/hr/copilot`) and ask: *"What onboarding issues keep recurring?"*
7. Use the sidebar **My Direct Reports (2)** toggle to inspect Sonal's dual-hat manager view for Karan Bedi and Meera Sethi.

# NWAA Training Academy · 22 December 2026

The integrated package supersedes standalone Files 1–11. The code is prepared for review. GitHub, third-party services, DNS and deployment are unmodified. This is a local review build.

## Implemented

Application-only HEMS Doctor accounts, local recovery and revocation, roster CSV preview, private single-use invitations, role checks, dashboard, slide viewing, module tests, draft and submission history, theory and practical marking, review context, mail hook, manual scenario templates, assigned sessions, timed event logs, manual observations, spoken-only display and exports, optional AI preview and fact matching.

## Checks

Python 3.12 and temporary SQLite fixtures. The tests cover invitation issue, concurrent use, replay, status revocation, CSRF rejection, 11 modules, passing and failing quiz attempts, draft conflicts, submission replay, cross-account restrictions, manual grading, 79% and 80% thresholds, resit, practical pass, reference access, simulator access and spoken export. Browser checks in headless Chromium included the public page at 390, 768 and 1280 px and login, dashboard, modules, lesson, staff, simulator and theory views at phone and desktop widths. A browser quiz submission reached 10/10. The Windows launcher was not run on Windows.

## Review before launch

The actual course and question bank, Google Form, mail provider, AI endpoint, host, restored backups and domain remain unverified. Google Slides and roster imports are manual. There is no live Google sync, automated authorship detection, archived full-course reset, migration of old drafts or automatic retention process. No clinical advice is supplied. The simulator uses instructor-entered observations, with no physiological model or waveform generator. It supports manual results, not automated practical scoring. AI suggestions require optional provider setup and instructor review. The practice cases and demo questions are synthetic. End-to-end live tests, privacy review, independent access checks and deployment configuration are still needed before accepting real members.

## Next steps

Review local behaviour and styling, make adjustments, create the application form, configure it, verify content and accounts, then choose hosting and test before connecting the domain. See README.md for the operator guide.

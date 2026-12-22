# NWAA Training Academy

Independent NORTHWEST Merseyside RP project. Fictional training only. No clinical qualification, affiliation or real patient data.

## 1. Review on Windows

Extract the ZIP first. Open the folder containing app.py in VS Code. Install Python 3.12 with the Windows py launcher if needed. Double-click preview.bat. It creates a local environment, installs dependencies, initialises the isolated instance/preview folder and loads 11 synthetic modules. Create your preview owner at the prompt. Password entry is hidden. Use a unique test password of at least 12 characters. Visit http://127.0.0.1:5000 and sign in. Stop with Ctrl+C.

Open Staff centre and approve a fictional trainee, supplying a made-up numeric Discord ID of 15–24 digits. Open their record and issue a link. Paste that link into a private browser window on the same PC. The preview address is local. The invitation expires in 24 hours and reissuing invalidates the previous link. Never post it in a channel. Use the trainee account for theory and the owner account for marking. Demo content checks the interface only. It must never be used to qualify members.

## 2. Copy into GitHub

Keep a backup and work on a new branch of your private repository. Use one root. app.py, config.py, course.py, requirements.txt, .gitignore, .env.example, data/, database/, routes/, templates/, static/ and tests/ must be siblings. The screenshot shows a separate nwaa-training folder. Compare your own changes before removing any duplicates. Copy the extracted files themselves, including dotfiles. Never upload .env, instance/, .venv/ or the ZIP. The accompanying HTML code browser lets you copy one file at a time. Review the diff before merging. Do not mix older individual files with this release.

Suggested commit — Integrate NWAA academy, training, assessment, staff and simulation workflows

## 3. Clean installation without demo data

Run in a new PowerShell window from the root. Skip copying .env if you already have one.

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    Copy-Item .env.example .env
    .\.venv\Scripts\python.exe -m flask --app app init-db
    .\.venv\Scripts\python.exe -m flask --app app create-owner
    .\.venv\Scripts\python.exe -m flask --app app run

Default storage is instance/nwaa_training.db. Leave SECRET_KEY empty only for development, which signs everyone out on restart. Tests use temporary databases. Run them with the following command.

    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

For authorised recovery verify identity separately. The local operator can use flask --app app reset-password USERNAME to reset an active account and invalidate its sessions. Enter passwords only at the local prompt. Status changes also revoke sessions. Disable departing members, then apply a documented retention and deletion policy. No automatic deletion is configured.

## 4. Course content

The public data/questions.json is deliberately empty. Keep the real bank in instance/course.json. Place each verified PNG export at instance/slides/GOOGLE_SLIDE_ID.png, using the stable Google object ID from that slide. Use only authorised material. Compare the exported text, captions, images and ordering with the original. No live Slides synchronisation is performed. A browser user can still save displayed material. Create a JSON object with modules and theory arrays as shown by data/format-example.json. Replace the example with verified content. The example is intentionally too short to publish.

- Each module needs number 1–11, published true or false, ordered slides with id and title, and exactly ten objective questions. Use distinct text choices with an exact matching answer. Keep the correct answers in varied positions. Titles are seeded from data/modules.json on first initialisation.
- Each enabled final objective contributes one mark. Each written scenario has a positive integer marks value and a private rubric. The final paper uses all enabled theory questions. The final number and weighting are your decision. Check all 11 modules are represented before enabling the bank.
- Import offline while no one is taking a quiz. Rerunning the same bank preserves records. Omitted modules stay unchanged. An empty theory list leaves the existing paper in place. Changed questions replace enabled versions while earlier records remain. Do not rearrange active slide sequences. Use a new course version for structural changes.

    .\.venv\Scripts\python.exe -m flask --app app import-course instance/course.json

## 5. Applications and instruction

When your Google Form is ready, set APPLICATION_FORM_URL in the private .env or host settings to its full HTTPS link and restart. Blank keeps applications closed. Review responses separately. Maintain a separate approved roster using data/roster.csv. Preserve Discord IDs as text. Import only approved new rows. Duplicate IDs or names block the batch. Missing rows never remove accounts. This is a manual CSV workflow. No public registration or automatic Discord messages.

Issue an invitation manually from the trainee record. Staff access starts as a trainee account. After activation, only the owner can change a role to instructor or admin. Assign trainees from their staff records. Instructors can mark assigned candidates. Staff centre shows outstanding submissions and the owner or admins can see the wider queue. Save incomplete marks or release only after all marks and feedback are present. A failed paper allows a separate resit. No automatic AI authorship judgement. Read explanations before deciding.

Use Scenario simulator to adapt the supplied fictional example, save a template and start a practice or assigned session. Choose a finding and edit the proposed spoken line. Show only that line to the candidate. Private views contain answers. The spoken JSON export includes whatever you recorded as spoken, so inspect it before sharing. Monitor values and simulated time change manually. End a session to lock it. Record an official outcome from the assigned trainee's record after theory passes. The practical decision is manual and has no inferred score threshold.

## 6. Optional services

MAIL_ENABLED requires the mail settings in .env.example and a STARTTLS SMTP provider. Submission is saved before attempting delivery. Check the queue if mail fails. AI_URL accepts a full HTTPS chat-completions-compatible POST endpoint with AI_MODEL and AI_KEY. The optional provider receives fictional generator inputs or a typed question for matching. It may charge for requests. Review terms, community consent, provider retention, responses and spending limits before enabling it. Keep all provider credentials outside Git. No external service is required for the manual simulator.

## 7. Hosting and domain later

Choose a Python WSGI host with a persistent private volume. Keep SQLite and slides on that volume using an absolute NWAA_INSTANCE path. Use a single app instance and worker for the current in-memory limits. A Linux command is gunicorn --workers 1 --threads 4 --bind 0.0.0.0:$PORT 'app:create_app()'. Initialise the clean database and owner on that same volume. Use APP_ENV=production, FLASK_DEBUG=0, WEBSITE_URL set to the actual HTTPS origin and a unique stable SECRET_KEY generated privately with Python secrets.token_urlsafe(48). Configure HTTPS at the host. Confirm forwarded client addresses and rate limits with the host before opening access. Never expose the development server.

Back up the whole private instance with writes stopped. Restore into a separate test folder and verify logins, slide assets and records. init-db adds missing tables and modules only. It does not alter tables or convert legacy schemas. The old preview database is incompatible. For prior modular data use a copy, back up first and check schema and old attempts. Existing drafts without Paper snapshots need case-by-case migration. Do not run it on a live database without checking.

Only after review, test /health, login, invitations, persistence on restart, staff limits, mobile and backups on staging. Verify ownership and spelling of nwaa-nrwp.co.uk at one.com before using host-specific DNS. Preserve email records. Verify root, www, redirects and TLS. No hosting or domain changes have been made.

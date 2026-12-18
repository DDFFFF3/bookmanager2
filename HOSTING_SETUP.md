# Book Manager API — Render + Neon deployment

This build uses Neon PostgreSQL for accounts, sessions, and books. It uses password-based accounts and **does not use Gmail, SMTP, email verification, or email password reset**. The email field is only the account sign-in identifier; it does not send mail.

## 1. Create Neon database

1. Create a PostgreSQL project at https://neon.tech.
2. Copy its connection string and keep it private.

## 2. Deploy to Render

1. Push this folder to a private GitHub repository.
2. In Render, create a Blueprint from that repository.
3. Set `DATABASE_URL` to the Neon connection string. No Gmail variables are needed.
4. Deploy and open `/health`. Expected response: `{"status":"ok","db":true}`.

Tables are created automatically. The server migrates existing account rows to active status because email verification is disabled.

## 3. Run the desktop app

Set `API_BASE_URL` to the HTTPS URL Render assigned, then run `python main.py`. The app stores a server-issued session token locally and sends it for private library operations.

## Accounts and passwords

- Register with email (account ID), username, and password.
- Password must be at least 8 characters. Signup activates the account immediately.
- Passwords are stored as PBKDF2 hashes, not plaintext.
- Change a password from the app's settings while logged in, using the current password.
- There is no email-based forgotten-password flow in this build. If a password is lost, account recovery must be handled by an administrator through a separately designed secure process.

## Data migration

The hosted Neon database is separate from old local SQLite files. Existing local books are not automatically copied. Export/import them before switching, and keep backups.

## Privacy

Private book operations are scoped to the logged-in account. Books are private by default. Public sharing exposes only bibliographic fields and the sharer's username, not private notes or reading progress.

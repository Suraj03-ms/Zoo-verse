# Render deployment

Zoo-Verse uses the existing Render API service and a Render static site for the React app. Neon provides PostgreSQL. Keep database and administrator passwords in Render's environment settings; do not put them in Git.

## API service

For the existing `Zoo-verse` web service, use the repository's `master` branch and Docker deployment. Add or set these environment variables:

| Name | Value |
| --- | --- |
| `ENVIRONMENT` | `production` |
| `DATABASE_URL` | The pooled Neon PostgreSQL connection string, including its SSL parameters |
| `JWT_SECRET_KEY` | Generate a fresh secret in Render |
| `ENABLE_DEMO_ADMIN` | `false` |
| `CORS_ORIGINS` | A JSON list containing the deployed frontend origin, such as `["https://zoo-verse-web.onrender.com"]` |

Render should deploy after the variables are saved. Check `/health` and `/docs` on the API service.

## Frontend static site

Create a static site from the same repository and branch with:

- Root directory: `frontend`
- Build command: `npm ci && npm run build`
- Publish directory: `dist`
- Environment variable: `VITE_API_URL=https://zoo-verse.onrender.com/api`

After Render assigns the static-site URL, set the API's `CORS_ORIGINS` to that exact origin and redeploy the API.

## First administrator account

Production disables the public demo administrator login. To create the first real administrator, temporarily add `INITIAL_ADMIN_EMAIL` and `INITIAL_ADMIN_PASSWORD` to the API service's environment. Use an email that is not `demo-admin@zooverse.com` and a password with at least 12 characters. The API creates the administrator if the email is unused; it never promotes an existing visitor account. After the first successful deploy, remove both bootstrap variables. The administrator account remains in PostgreSQL and can sign in through the normal login page.

The demo visitor remains available for walkthroughs and has only ordinary user access. Do not use public demo accounts to store real visitor information.

## Local checks

Run `..\\venv\\Scripts\\python.exe -m pytest -q` from the repository root and `npm run build` from `frontend`. The PostgreSQL-only concurrency test needs a separate `TEST_DATABASE_URL`; it is skipped otherwise.

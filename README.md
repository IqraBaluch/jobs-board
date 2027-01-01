# Jobs board

A private job tracker that fills itself. Every morning a Python script collects data engineering jobs from public feeds, removes duplicates, scores each one against rules, and saves the matches to Postgres. A small web page shows them and tracks each application.

| Part | Runs on | Files |
|---|---|---|
| Daily search | GitHub Actions | `search/` |
| Database and login | Supabase | `supabase/schema.sql` |
| Page | Vercel | `web/` |

## Setup

The code is public. The data is not: jobs, notes and messages live in Supabase behind a login, and the `private` folder is never uploaded.

1. **Supabase project.** Create one on the Free plan at supabase.com.
2. **Your login.** In *Authentication > Users*, add a user with your email and a strong password, and confirm it automatically. Do this before step 3. The first user owns the board.
3. **Block new sign-ups.** In the *Authentication* sign-in settings, turn off new user sign-ups. Even if someone did sign up, the database rules only let the owner in.
4. **Tables.** In *SQL Editor*, paste all of `supabase/schema.sql` and run it. To load saved jobs, run your own insert file the same way.
5. **Page settings.** From *Project Settings > API Keys*, copy the project URL and the **publishable** key into `web/config.js`.
6. **Put the page online.** In a terminal inside the `web` folder, run `npx vercel --prod`, choose *Create a new project*, and name it `iqra-jobs-board`.
7. **GitHub.** Create a repository named `jobs-board` and push this folder to it.
8. **Secrets.** In the repository, open *Settings > Secrets and variables > Actions* and add:
   - `SUPABASE_URL`: the project URL
   - `SUPABASE_SECRET_KEY`: the **secret** key. Never put it in `config.js`, in a chat, or anywhere else.
   - `JOB_MESSAGE` and `STARTUP_MESSAGE` (optional): your own application wording. Use `{title}`, `{company}` and `{portfolio}` where they should be filled in.
9. **First search.** Open *Actions > Daily job search > Run workflow*. It then runs by itself every day at about 9:23 am Pakistan time.

## Everyday use

- **Search now** on the board opens the GitHub page where you press *Run workflow*.
- Change job titles, companies, the experience limit or the message in `search/config.json`.
- To see what the search would find without saving: `python search/search.py --dry-run`
- To run the tests: `python -m unittest discover -s search`

## Good to know

- Fit is scored by rules, not by reading the post the way a person would. Read each post before applying.
- Jobs from Himalayas and Arbeitnow keep a link back to the site they came from, and expired jobs you have not touched move to Closed.
- Funded startups come from news headlines only. Check each one's careers page yourself.

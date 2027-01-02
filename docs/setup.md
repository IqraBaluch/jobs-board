# Setup guide

About 30 minutes, all on free plans.

## 1. Database (Supabase)

1. Create a project at [supabase.com](https://supabase.com) on the Free plan.
2. **Authentication > Users > Add user**: create your own login and confirm it automatically. Do this before step 4, because the first user becomes the owner of the board.
3. In the **Authentication** sign-in settings, turn off new user sign-ups.
4. **SQL Editor**: paste all of [`supabase/schema.sql`](../supabase/schema.sql) and run it. A warning about a destructive query is expected, because the file replaces old access rules.

## 2. Page (Vercel)

1. From **Project Settings > API Keys**, copy the **publishable** key. **Connect**, at the top of the page, shows the project URL.
2. Put both in `web/config.js`, and change `SEARCH_URL` to your own repo.
3. In a terminal inside `web/`:

```bash
npx vercel --prod
```

4. Open the link and sign in with the login from part 1.

## 3. Daily search (GitHub Actions)

In your repo, open **Settings > Secrets and variables > Actions** and add:

| Secret | Value |
|---|---|
| `SUPABASE_URL` | the project URL |
| `SUPABASE_SECRET_KEY` | the **secret** key (`sb_secret_...`) |
| `JOB_MESSAGE` | optional: your own application message |
| `STARTUP_MESSAGE` | optional: your own message to startups |

In the messages, `{title}`, `{company}` and `{portfolio}` are filled in for you.

If you forked this repo, GitHub keeps its workflows off. Open the **Actions** tab, allow workflows, then open **Daily job search** and click **Enable workflow**.

Then open **Actions > Daily job search > Run workflow**. After that it is scheduled three times a day, at 04:23, 09:47 and 15:17 UTC (9:23 am, 2:47 pm and 8:17 pm in Pakistan). GitHub can start a run late or skip it when it is busy, and a new repo may wait a while for its first one. Running more than once adds no duplicates. Change the `cron` lines in `.github/workflows/search.yml` for other times.

## Keep it safe

- The **secret** key belongs only in GitHub secrets. Never put it in `config.js`, in a commit or in a message.
- The **publishable** key is fine in the page. Row Level Security means it gives nothing without your login.
- Never grant table access to `anon`, even if an error message suggests it.

## If something goes wrong

| You see | Fix |
|---|---|
| `permission denied for table seen`, role `anon` | `SUPABASE_SECRET_KEY` holds the publishable key. Replace it with the secret one. |
| "Could not read: ..." on the board | That source was down or changed. The others still ran. The Actions log has the reason. |
| "No search has run yet" | Run the workflow once by hand. |
| A fix had no effect | Use **Run workflow**, not **Re-run all jobs**. A re-run uses the old code. |
| The daily search stopped | GitHub pauses schedules in public repos after 60 days without activity. Turn it back on in the Actions tab. |

## Another country

The search is set for Pakistan. To change it, edit the `PAKISTAN` pattern and the `"country": "PK"` value in `search/search.py`, and the "Pakistan" labels in `web/index.html`.

# Views · AI and technology documentaries

## Gemini studio

[Open the frontend](https://views-script-studio-7869.vercel.app) ·
[Deploy Render preview](https://render.com/deploy?repo=https://github.com/7869-dot/shorts-and-reels)

### Render backend

1. Sign into Render, choose **New → Blueprint**, connect the GitHub repository
   on main, and review render.yaml. It requests a free preview and generates a
   STUDIO_PASSWORD. Keep this password private. Confirm the plan before applying.
2. Check your service's public HTTPS address plus /healthz returns ok.
   Copy the public URL and the generated STUDIO_PASSWORD from Render's Environment
   page into the Vercel login dialog. Never enter a model key in this dialog.
   Expect the sample script. A free preview cannot generate billable drafts.
3. Only after checking recurring charges, use a paid single-instance Render web
   service with a persistent disk at /var/data for generation. Review any
   Blueprint updates before applying so the preview plan does not replace paid
   settings. Keep one worker. On Render, add GEMINI_API_KEY in Environment and
   redeploy. Never set that variable on Vercel. Generation refuses to start
   without persistent storage when a key is set. The remote limit is 10 approved
   attempts per UTC month. Failed attempts count. Download important drafts.
4. Verify the status reads Gemini configured. Only paid or free model calls can
   confirm actual project access. Each Generate click requires confirmation.
   A key with billing enabled may incur costs for both text and retrieved pages.
   The attempt counter cannot enforce a dollar limit. Use a free-tier project
   with billing disabled if available. No automatic retries.

### Vercel frontend

Static site only. Use frontend as the Vercel project root, Other framework,
node build.mjs as build command, dist as output directory. The public service
URL can optionally be pinned using RENDER_API_URL at build time. Otherwise the
login asks for it and remembers only the URL. The password stays in tab memory.
Close the tab to sign out. If the Vercel production origin changes, set
FRONTEND_ORIGIN to that exact HTTPS origin on Render. Previews are excluded.
No secret is needed for the frontend. The deployment uses Vercel CLI, so
redeploy with vercel deploy --cwd frontend --prod after frontend changes.
The backend does not auto-deploy on push.

### Local option without hosting charges

Run python desk.py --key in Command Prompt from Views. Use the hidden Gemini
key prompt, then visit http://127.0.0.1:8000. The key is held in memory.
Alternatively use GEMINI_API_KEY in the server environment. For a sample
without a key run python desk.py. The local limit is 40 approved attempts per
UTC month, separate from Render. The databases do not sync. Use one live
environment at a time. Python 3.11+ and requirements.txt are required.

### Research coverage and privacy

Submit only public topics. Keywords go to the Hacker News Algolia search API.
The backend also checks publisher feeds. Gemini 3.5 Flash-Lite reads up to
six article URLs with URL Context. Only successful retrievals are eligible for
citation. A second Gemini request drafts narration from the brief. No Google
Search grounding is used. This is limited discovery, not exhaustive coverage.
Verify dates, source quality, competing views and individual claims. Archived
drafts live in SQLite. Checkmarks stay in the browser. The local project may sync
through OneDrive. Export produces Markdown for editing.

## Alternative manual CLI workflow

Open Command Prompt in Views. Python 3.11 or later is sufficient.

1. Run `python newsroom.py research` for up to ten recent links per feed.
   Add a keyword such as `chips` to filter titles. Read the dated Markdown
   output in runtime/newsroom. Feed coverage is limited to the latest
   available entries within 14 days. Cross-check company announcements
   against independent reporting and look for actual measurements.
2. Run `python newsroom.py writer "What changed in AI chips this month?"`.
   This creates a writing brief with an example JSON structure. Paste the
   brief and your verified public reporting notes in a writing chat. No API
   account is connected. Ask for an independent source review in a fresh
   chat and verify the citations yourself before recording.
3. Save the resulting JSON as runtime/newsroom/episode.json without Markdown
   fences. See [pilot.json](pilot.json) for the complete structure. Use
   ISO dates for checked and one source ID per claim. Do not reuse example
   evidence unless it actually supports the new story.
4. Run `python newsroom.py build runtime/newsroom/episode.json`. Open the
   new build file for titles, thumbnail direction, description, estimated
   chapters, narration, visuals, evidence and release checks. Running
   `python newsroom.py build` uses the included pilot instead.
5. Record a timed read. Update chapter markers against the final edit and
   include the source links in the published description. The checker
   validates structure, not truth, publisher independence or licensing.

Run `python -m unittest -v` to verify the project offline. Tests use simulated
API responses. Generated files stay out of Git. The separate newsroom.py CLI
only uses the network to fetch public RSS feeds. Neither workflow uploads videos.

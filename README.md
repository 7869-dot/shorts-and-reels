# Views · AI and technology documentaries

## Optional private Render web service

The local setup below needs no hosting subscription. For remote access,
connect this repository to a new **Web Service** in Render. Select main,
Python 3, root directory left blank, and disable automatic deploys to keep
control over what code can access your API key. Use these settings:

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn render_app:build --factory --host 0.0.0.0 --port $PORT` |
| Health check | `/healthz` |
| Environment | `STUDIO_PASSWORD` set to a unique random 32-character ASCII password |

First deploy a preview without an OpenAI key. Use the HTTPS onrender.com
address, username `owner` and the password saved in the Render dashboard.
An incognito window should require login before displaying the sample.
Only the health check is public. The preview uses temporary storage.
Do not use the local desk:app entry point as the public start command.

For live generation, first review recurring costs and choose a paid web
instance with a disk mounted at `/var/data`. Then set `OPENAI_API_KEY`
as a secret environment variable on the service and redeploy. The service
refuses to start with a key unless the mount is present. Use one instance
and one worker. Hosting has a separate SQLite database and 10 attempts per
UTC month. The local quota is independent. Use one live environment at a
time. Neither counter tracks actual charges or limits your provider bill.
Do not share the password or add secrets to Git. The browser caches HTTP
Basic credentials, so use a private window and close it after use.

## Script studio

From Command Prompt in Views, run `python desk.py --key`. Paste an OpenAI
project API key at the hidden terminal prompt. Keep the window open and visit
http://127.0.0.1:8000/ in your browser. Use Ctrl+C to stop the server.
For sample-only mode, run `python desk.py` without OPENAI_API_KEY set.
The server requires Python 3.11+ and the packages in requirements.txt.

Type a public topic, click Generate script and review the paid request prompt.
GPT-5.4 mini uses web search and a second structured writing request.
The application sends the topic and research notes to OpenAI, sets store=false
and never sends your key to the browser. API billing is separate from ChatGPT.
Do not enter private information. Only run on a trusted single-user computer.

Each approved attempt counts against 40 slots per UTC calendar month,
including failures. The $0.50 per slot is a conservative local planning
allowance, not a charge or a guaranteed billing cap. The app does not check
your available credits. Check platform.openai.com billing before generating.
The counter is local to runtime/newsroom/desk.db. Other applications, deleting
the database, rate changes or billing taxes can affect total spending.

Review the cited links alongside each chapter. A citation shows that the
search returned the URL, not that the claim is true. Dates on source cards
refer to retrieval. The sample was researched December 26, 2026.
Review checkmarks stay in browser storage. My drafts shows up to 100 saved
episodes. Export downloads Markdown. This folder may sync through OneDrive.

Start with [the pilot recording script and edit plan](pilot.md). The working
format is an 8–10 minute, English-language 16:9 explainer. Each episode
answers one concrete question with primary evidence, a worked example,
a counterargument and a conclusion. The pilot models costs as of December
26, 2026. It does not claim that a film was rendered.

## Make the next episode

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

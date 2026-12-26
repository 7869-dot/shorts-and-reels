# Views · AI and technology documentaries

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

Run `python -m unittest -v` to verify the project offline. Generated files
stay out of Git. The only network operation is fetching three public RSS
feeds on request. No software installations, billing, rendering, account
changes, scheduling or uploading are performed.

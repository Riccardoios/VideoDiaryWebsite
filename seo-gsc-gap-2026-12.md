# Search Console content gap, December 2026

Source: Google Search Console, web search, "Last 12 months", exported 2026-12-15. The site launched on 2026-07-14, so the data covers about five months. The raw export is in `data/gsc-2026-12/`, and the indexed-page list is in `data/gsc-2026-12/indexed/`.

Totals: 421 clicks and 14.9k impressions, average position 12.2, across 278 queries and 20 pages. The homepage gets 309 of the 421 clicks.

## 0. Before writing anything: four pages are not indexed

Google has indexed 17 of the 21 URLs in the sitemap. The four it has not are the commercial pages:

| Page | Index status (2026-12-15) |
|---|---|
| `/guides/best-video-journaling-apps` | URL Inspection says "URL is unknown to Google" |
| `/guides/best-video-diary-app-iphone` | not indexed |
| `/guides/apple-journal-video-journaling` | not indexed |
| `/guides/free-video-diary-app-iphone` | not indexed (published 2026-12-07) |

The Page indexing report lists 3 URLs as "Discovered – currently not indexed". The sitemap was last read 2026-12-11 with all 21 URLs, every page returns 200, and canonical tags, robots and inbound links match the indexed guides. Nothing technical blocks them, so Google has chosen not to crawl them yet. ChatGPT's search could not find these pages either (`app.md`, "Which of our pages ChatGPT's search can find").

This matters more than any new page. The "free" cluster below (165 impressions, position 6.8) is landing on the homepage because `free-video-diary-app-iphone` isn't in the index. The buyer-intent roundups get zero impressions.

What to do:
1. Run URL Inspection, then Request indexing, for each of the four URLs. This takes about a minute per URL.
2. Add contextual body links to them from the pages Google crawls most: the homepage, `1-second-everyday-alternatives`, `how-to-start-a-video-diary` and `video-journaling-for-mental-health`. They are linked today, but only from footers and grids.
3. Make the three roundups clearly different from one another. `best-video-journaling-apps`, `best-video-diary-app-iphone` and `free-video-diary-app-iphone` cover overlapping app lists, and Google may be treating them as near-duplicates. Give each a different angle in its first screen: the full comparison, how to choose, and price only.
4. Check again in about two weeks.

**Status 2026-12-16:**
- Indexing was requested in URL Inspection for `best-video-journaling-apps`, `best-video-diary-app-iphone` and `apple-journal-video-journaling`.
- `free-video-diary-app-iphone` turned out to be indexed already; the coverage report had lagged.
- Body links were added from the homepage FAQ, the how-to guide (step 1) and the 1SE alternatives page (Apple Journal section).
- Point 3 (making the roundups different from one another) is not done yet.
- Check index status around 2026-12-30.

## 1. Covered: no action

| Cluster | Impressions | Avg pos | Page |
|---|---|---|---|
| video diary app / video diary / my video diary | ~3,600 | 8–12 | homepage |
| journaling apps without AI | 460 (page) | 6.7 | `journaling-apps-without-ai` |
| 1 Second Everyday alternative | ~60 | 6–14 | `1-second-everyday-alternatives` |
| mood tracker, back up, iPad, talk to camera | small | 10–40 | own guides (recent) |

## 2. Under-served: an existing page should own it (edit, don't add a page)

| Queries | Impressions | Avg pos | Page | Fix |
|---|---|---|---|---|
| how to **make** a video diary (+ on iPhone, for beginners, how to do, paano gumawa…) | 121 | 14 | `how-to-start-a-video-diary` (1,517 impr., pos 32.9) | Searchers say "make" far more than "start". Retitle and re-H1 as "How to Make a Video Diary on iPhone (Beginner's Guide)" and keep the URL. |
| video diary **ideas**, topics, prompts, video reflection questions | 64 | 50 | `video-journal-prompts` (pos 16.8) | Put "video diary ideas" in the title and H1, e.g. "30 Video Diary Ideas and Prompts…". |
| one second a day **app**, second a day app, 1 second app, a second a day | ~200 | 20–50 | `one-second-a-day-video-journal` (880 impr., pos 38) | The title doesn't say "app". Retitle as "One Second a Day App: …" and lead with the app answer. |
| is 1 Second Everyday free, 1SE cost, 1 second everyday app free | ~10 | 40–70 | `1-second-everyday-alternatives` | Add a short "What 1 Second Everyday costs" section. Verify the live price first. |
| memory montage **meaning**, memory montage | 141 | 3–9 | `how-to-make-a-memory-montage` | It already ranks #3 for "meaning" with 1 click. Open with a one-sentence definition so the page wins the snippet. |
| why video diary | 207 | 44 | `benefits-of-video-journaling` (pos 19) | Add the words "video diary" ("Why keep a video diary") to the H1 or first H2. |

**Status 2026-12-16:** all six rows done, except the 1SE cost row. That page already had a pricing section and FAQ (verified 2026-12-07), so it needed nothing. The retitled guides keep their URLs and `ct=` tokens. Card, footer and guides-index labels were updated to match. Sitemap `lastmod` was bumped only for pages whose content changed.

## 3. No page for it: new-page candidates

Scored with the intent test in `.claude/skills/videodiary-seo-article/references/keyword-strategy.md`.

### A. Diary vlog: recommended
- Queries (94 impressions, avg pos 8.7, 15 variants): how to start a diary vlog (35), vlog diary (27, 1 click), what is a diary vlog, vlog journal, how to start a diary vlog for beginners, how to make a diary vlog video, best apps for diary vlogging, diary vlog recording tips, emotional diary vlog.
- No page on the site uses the word "vlog", yet Google already places the site around position 9. A page that targets it should reach the top 3.
- Intent: mixed. Some people want to post on YouTube or TikTok, and they still need a way to film a clip every day. "best apps for diary vlogging" is buyer intent. The honest pitch is that Video Diary is the private daily recorder, and you export the clips you want to post.
- Working title: "How to Start a Diary Vlog (and Film It on Your iPhone)" at `guides/diary-vlog`.

### B. What a video diary is (meaning, examples, why keep one): top-of-funnel, write second if at all
- Queries (467 impressions, avg pos 38): why video diary (207), video diaries (139), diary video (43), what is a video diary, video journals, video diary examples, what is a video journal, video diary meaning, video diaries meaning, what are video diaries, video diary film.
- This is the largest unserved cluster, but it fails intent-test question 2: a definition fits in a snippet. Its value is topical support for the head term "video diary" (2,544 impressions, pos 11.5), where the homepage is on page 2.
- Watch for cannibalization: the page must not compete with the homepage for "video diary app". Keep it to the definition, real examples (Big Brother diary room, reality TV, personal and research diaries) and a link to the how-to.
- Working title: "What Is a Video Diary? Meaning, Examples and Why People Keep One" at `guides/what-is-a-video-diary`.

### Skipped
- **Online video diary / video diary website / software** (107 impressions, 15 clicks): "video diary website" has a 17.6% CTR at position 6.5, so it reads as people looking for this site. Only "online video diary" (13 impressions) is a real gap, and the app is iOS-only.
- **Diary cam / video diary camera** (17 impressions): too small. Look again in the next export.
- **Daily video diary / video a day app** (24 impressions): served by the one-second-a-day retitle above.
- **Video diary research tools** (22 impressions, pos 1–3): UX-research tooling buyers, not our audience.
- **Android** (7 impressions): the app is iOS-only.

## 4. Signal from AI answers

About 50 one-impression queries at positions 1–5 read like follow-up turns in Google's AI answers where the site was cited: "are they free?", "is it free or paid?", "one time payment", "what are their cost?", "android", "for samsung", "pros and cons of each", "comparable apps", "can you give the links", "what's the icon", "which is good for safety". They show what a buyer asks next. Every comparison page should answer these in plain lines: price model (free, subscription or one-time), platforms (Android: yes or no), one pros/cons line per app, and a direct link.

## Recommended order

1. Fix indexing (section 0). The pages already exist and target the highest-intent queries.
2. Make the six under-served edits in section 2. They are small title, H1 and section edits with no new URLs.
3. Write the diary-vlog page (A).
4. Optionally write "What is a video diary" (B).
5. Re-export Search Console in late January 2027 and compare against this file.

## 5. Long questions (8+ words), 2026-12-19

Performance report, 16 months, Query filter "Custom (regex)" `^(?:\S+\s+){7,}\S+$`. It returned 7 queries: 59 impressions, 1 click, average position 5.9. Two are one-impression noise.

| Query | Impr. | Clicks | Pos | Ranking page | Done |
|---|---|---|---|---|---|
| how to make a video diary on iphone | 16 | 1 | 6.4 | homepage (15 impr.), `how-to-start-a-video-diary` (2 impr., the 1 click) | Answered at the top of the guide. The homepage "How it works" intro now says it and links to the guide. |
| how to make a video diary for beginners | 16 | 0 | 8.1 | `how-to-start-a-video-diary` | Five-step H2 right after the quick answer |
| what's the best alternative to 1 second everyday | 11 | 0 | 6.1 | `1-second-everyday-alternatives` | Quick answer moved to the first line and reworded to name one pick per need |
| how to start a diary vlog for beginners | 6 | 0 | 6.0 | `how-to-start-a-video-diary` | Own H2 near the top. Covers "how to start a diary vlog" too (38 impr., pos 11.2). |
| what are the best tools for video diary studies with in-the-moment prompts? | 8 | 0 | 1.0 | `mood-tracker-video-journal`, `video-journal-prompts` | Skipped: UX researchers, not app buyers |

Compare these rows in the late-January export. If the diary-vlog rows climb without clicks, write the separate page (section 3A) and move the vlog section there.

**Generative AI report** (Performance > Generative AI, beta): 265 clicks and 3.11k impressions since launch, CTR 8.5%, rising since September. Top pages: homepage 215 clicks, `1-second-everyday-alternatives` 26, `video-journal-prompts` 5. It doesn't list queries.

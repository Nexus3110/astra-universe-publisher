# Astra Universe — Curiosity Edition

Owner-authorized Instagram publisher for @astraa.universe. Six educational uploads per India calendar day: four 35–60-second Reels and two 4:5 image posts. New editorial launch: 20 December 2026, 11:00 IST. Times are an initial editorial test, not a guarantee of reach.

| IST | Slot | Topic | Format |
|---|---|---|---|
| 11:00 | 7 | Mysteries & history | Reel |
| 13:00 | 8 | Business quotes | Image |
| 16:00 | 9 | Interesting facts | Reel |
| 18:00 | 10 | Earth & nature | Reel |
| 20:00 | 11 | What-if scenarios | Reel |
| 22:00 | 12 | Philosophy & motivation | Image |

Slot IDs 7–12 preserve existing ledger IDs without collisions with the early legacy slots on launch day. The six-entry daily cap includes legacy reservations and published entries. No old tech content is selected. Missed past slots are never caught up once a newer slot is due.

## Editorial
Date-specific briefs are `editorial/YYYY-MM-DD.json` keyed by slot IDs. Each includes a title, Wikipedia article source (exact English Wikipedia article URL, verified), five contextual fields (what, how, why, example, fact), six story beats, and one to three licensed visual references. The four Reel topics require two distinct photographs or illustrations minimum, a seven-key internal English storyboard, a matching seven-key Devanagari Hindi narration (narration_hi), a three-step explanatory flow and optionally a verified licensed Commons video clip. The music excerpts are from public-domain-dedicated tracks, with source credits in captions. Diagrams are conceptual and not to scale. Assets come from Wikimedia Commons; cache filenames use SHA-256 of the exact Commons filename plus .jpg. Credits and license links are in captions. Feed images retain their existing design. Reels use a light minimalist white, warm-beige and grey palette with muted accents and no written explanations or subtitles, with full-frame seven-scene motion illustrations (hook, What, Where, When, How, Why, takeaway), animated process stages and preselected CC0 music at normalized loudness. Specialized Mary Celeste, flamingo, aurora, sea-ice, onion, bioluminescence, lunar and Samudra Manthan scenes use original subject-specific motion graphics. Other subjects use expanded storyboard pictograms and animated transfers, comparisons, reactions, or timelines. Older briefs without motion data use a moving photo reference. The Reel explanation is exclusively spoken in Hindi; no English or Hindi explanatory overlays. Only minimal brand, source and category/disclosure markers appear. The Reel caption contains the title, source, mandatory context/AI/music/visual credits and hashtags rather than an explanation. Use Wikipedia as the credited factual research source for every upload, including supporting concepts behind original quotes; verify cited evidence when needed. Clearly label mythological accounts as traditional stories and hypothetical scenarios as thought experiments; business quotes are original rather than invented attributions. If a brief is missing/invalid, use an unused verified evergreen brief, otherwise skip. Never recycle or fabricate content. The daily editorial task must continue adding fresh briefs.

## Preview and tests
Python 3.12, Pillow, ffmpeg and kokoro-onnx for Reels. Hindi narration uses the native Kokoro Hindi Alpha neural female voice (hf_alpha, hi). English story is retained internally for editorial validation only; it is never displayed or narrated. Each spoken chapter must be natural conversational Hindi in Devanagari, faithful to the corresponding English scene; incomplete or English narration is rejected, not silently substituted. Voice model documentation: https://huggingface.co/hexgrad/Kokoro-82M. The model and voice vectors are downloaded from a fixed upstream release and checksum-verified on demand; set `ASTRA_KOKORO_DIR` to a directory containing those exact files for offline rendering. The seven narration sections determine scene length (35–60 seconds); music is attenuated under speech and the final mix is normalized. Captions disclose AI narration. No paid speech service or voice cloning is used.
```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python publisher.py preview
```
Preview does not publish. Only the scheduled workflow makes reservations and calls Meta. GitHub Actions checks every 20 minutes; the scheduler chooses the most recent eligible current-day slot. GitHub cron can be delayed.

## Safety and recovery
Both `.github/emergency-stop` (exactly false) and `.github/publisher-enabled` (exactly true) must permit publication. The workflow reserves a unique key before calling Meta; all ledger statuses count toward the daily cap and prevent duplicate attempts. The account is verified against the configured expected username. Do not blindly retry uncertain results. A recovery request is a commit to `.github/manual-post.json` containing mode=scheduled_recovery, current IST date, eligible slot and actual requested_at timestamp. The scheduler revalidates current-day eligibility and the ledger before rendering. Keep secrets in GitHub Actions only. See [STOP AUTOASTRA](EMERGENCY_STOP.md) for the emergency procedure.

GitHub-hosted public workflow runners, Wikimedia assets and the official Meta API are used; no paid AI-image/video service is required. Availability and quota depend on those providers.

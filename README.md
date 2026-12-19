# ASTRA UNIVERSE · Free Instagram Publisher

Twelve automated **image and Reel slots** per day, with an original minimalist
card template, source-attributed captions, a duplicate-prevention ledger, and
a free GitHub Actions deployment. There is no paid AI model or social-media
scheduler dependency. This does not automate likes, follows, DMs or spam.

## Emergency stop

See [STOP AUTOASTRA](EMERGENCY_STOP.md). Set `.github/emergency-stop` to `true` to block publication even if the normal switch is on.

## What is ready versus what needs setup

- The Python program, preview generator, scheduler and six local tests are included.
- Publishing is **disabled by default**. No real Instagram account was connected
  or tested during development. Meta's approval, token and account permissions
  are required before a live test.
- The editorial engine now requires researched, original briefs containing a definition or news context, mechanism, significance, practical example and relevant fact, with source attribution. Date-specific briefs live in `editorial/YYYY-MM-DD.json`. The publisher uses an unused, detailed, source-attributed fallback lesson if a brief is missing or invalid. It skips instead of publishing an unexplained headline or an unrelated background fact. The fallback library is finite; maintain a fresh daily editorial queue. There is no paid model API in the GitHub publisher.
- The five generated JPEGs and captions in `preview/` are a **dry run**. Open
  `preview/index.html` on a computer to see them. They are not posted.

## 1. Preview locally on Windows, Mac or Linux

Install Python 3.11+ (3.12 recommended). Open a terminal in this folder:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python publisher.py preview
```

Open `preview/index.html` in a browser. No login, token, or internet access is
required for the preview. The cloud-run publishing option is below; you do not
need to keep your PC switched on after cloud deployment.

## 2. Authorize your professional Instagram account (one-time setup)

1. Make ASTRA UNIVERSE a professional Creator or Business account if it is not
   already.
2. Create your Meta app and select the Instagram messaging and content use case.
   For newer apps, use Instagram API with Unified login and connect your
   professional account to your own business portfolio.
3. Add your own Instagram account as an Instagram Tester and accept the
   invitation in Instagram. Create a custom General login configuration,
   system-user token, Instagram account asset only, and request
   `instagram_basic` and `instagram_content_publish` for posting.
   Comments and messages are optional; this publisher does not use them.
   Advertising permissions and ad accounts are not needed.
4. Generate the system-user token in the Meta app dashboard. For Unified
   login the API host is `graph.facebook.com` (the default in this project).
   Existing Instagram Login integrations may set `META_LOGIN_MODE=instagram`
   to use `graph.instagram.com` with the matching Instagram user token.
5. Prefer a long-lived token where available. Token expiry/revocation requires
   a renewal or reauthorization; this tool intentionally does not create a
   long-lived GitHub personal access token to rewrite its own secrets.

**Never share your password or access token in chat, upload it to a public
repository, or place it in config.json.** Save it only in the official GitHub
Actions Secrets interface. Do not grant permission to accounts you do not own.

Official docs:
- https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/content-publishing
- https://developers.facebook.com/docs/instagram/platform/instagram-api/changelog/

## 3. Cloud scheduler — no subscription, no always-on laptop

This implementation uses a **public GitHub repository** for standard free
GitHub-hosted Actions runners and hosting of the generated JPEGs. The code, news
captions, preview assets (if uploaded), history, and generated publishing images
will be public. Only use this approach if you are comfortable with that.
Secrets stay in the encrypted GitHub secret store and are not put in commits.
Do not upload private content.

1. Create a new **public** GitHub repository, e.g. `astra-universe-publisher`.
   Upload the extracted files and folders from this ZIP, including the hidden
   `.github/workflows/publish.yml` file. A PC with Git is easiest. Preserve
   the folder structure. Do not upload any secrets, `.venv`, or `__pycache__`.

   Example using Git after creating the empty remote repository:

   ```sh
   git init
   git add .
   git commit -m "Initial Astra Universe publisher"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/astra-universe-publisher.git
   git push -u origin main
   ```

2. In repository **Settings → Secrets and variables → Actions → Secrets**, add:
   - `IG_ACCESS_TOKEN`: Meta access token for the authorized account, not a password
   - `IG_USER_ID`: numeric ID of the authorized Instagram account
3. In **Variables** (same section), add:
   - `IG_EXPECTED_USERNAME`: exact Instagram handle without @
   - `META_API_VERSION`: a supported version shown in Meta developer
     documentation; code defaults to `v27.0`, adjust if your app requires another
   - `META_LOGIN_MODE`: `unified` (default), `facebook` or `instagram` for the matching legacy login
   - `PUBLISH_ENABLED`: optional override; set to `false` to pause immediately.
     If unset, the checked-in `.github/publisher-enabled` switch controls activation.
4. Ensure GitHub Actions is enabled and its repository workflow permissions
   permit the workflow to write its publication state and generated images.
   Do not protect the default branch against bot commits without adjusting the
   workflow. No personal access token is needed for these commits.
5. First run **Actions → Check Instagram connection → Run workflow** on the
   default branch. This checks account identity and reads the publishing quota
   without posting. Then in **Actions → Astra Universe Publisher → Run workflow**, leave **live**
   unchecked. Download the preview artifact after success and inspect five
   sample posts.
6. When satisfied, activate using the repository switch `.github/publisher-enabled`
   (write `true` and push to main to test slot 1), or set the optional variable
   `PUBLISH_ENABLED=true` and run with **live** checked and slot 1. The current
   deployed Astra Universe repository was activated by the repository switch.
   Verify the post is visible and the history records a media ID. Pause via
   `PUBLISH_ENABLED=false`, editing the switch to `false`, or disabling the
   publishing workflow in Actions. An explicit variable overrides the file.
7. The recurring scheduler then runs automatically, with no phone or PC
   kept online. Scheduled jobs may start late or be dropped by GitHub. Do not
   assume a post has published until the log/history confirms it.

### Content mix

The target for a full day is 3 images and 2 Reels each for AI & Robotics and Space & Astronomy, plus 1 image and 1 Reel for Future Tech. Each image shows four useful points (what, how, why, fact); 48-second Reels have six readable scenes, including a practical example. The caption provides a substantially fuller explanation and example, with the original source URL. Fresh news, discoveries and research require a real source date within 21 days; preprints are labelled. The daily research task can create future dated JSON plans, but does not trigger publishing. The GitHub publisher stays separate and falls back to the finite verified explainer library if the research task is unavailable. See editorial.py for the brief constraints. Never invent a claim or fill a slot with a headline-only RSS result.

### Daily schedule (India Standard Time)

| Slot | IST | UTC cron | Subject | Format |
|---|---|---|---|---|
| 1 | 00:45 | 15 19 * * * | AI & ROBOTICS | IMAGE |
| 2 | 02:45 | 15 21 * * * | SPACE & ASTRONOMY | IMAGE |
| 3 | 04:45 | 15 23 * * * | SPACE & ASTRONOMY | REELS |
| 4 | 06:45 | 15 1 * * * | AI & ROBOTICS | IMAGE |
| 5 | 08:45 | 15 3 * * * | AI & ROBOTICS | REELS |
| 6 | 10:45 | 15 5 * * * | SPACE & ASTRONOMY | IMAGE |
| 7 | 12:45 | 15 7 * * * | FUTURE TECH | REELS |
| 8 | 14:45 | 15 9 * * * | AI & ROBOTICS | IMAGE |
| 9 | 16:45 | 15 11 * * * | SPACE & ASTRONOMY | REELS |
| 10 | 18:45 | 15 13 * * * | SPACE & ASTRONOMY | IMAGE |
| 11 | 20:45 | 15 15 * * * | AI & ROBOTICS | REELS |
| 12 | 22:45 | 15 17 * * * | FUTURE TECH | IMAGE |

The fixed times above are the due slots. GitHub wakes the workflow every 20 minutes (UTC :15, :35, :55). It selects only the current eligible IST slot before installing dependencies or contacting Meta. The other five wake-ups in each two-hour interval serve as backup checks. The last slot expires at midnight IST so the next day's cap remains independent. If an entire slot window is missed, it is not replayed later. The ledger is checked again before reservation. Reserved, published, or uncertain attempts are never automatically re-published. No more than twelve reserved attempts per local day; this cannot guarantee twelve successful posts.

An independent owner-authorized backup can request the currently due slot by updating `.github/manual-post.json` on main with `{"mode":"scheduled_recovery","date":"YYYY-MM-DD","slot":"11"}` (using the real date and slot). This does not supply custom content. The workflow validates the request against the same due-slot calculation and ledger; stale requests, existing reservations, and emergency stops are ignored. No token or account ID is included in this file. The backup is optional; the GitHub schedule does not depend on ChatGPT.

## How it works

RSS sources → choose unique headline or evergreen lesson → create 1080 × 1350
JPEG + attributed caption → persist reservation in the public repo → verify
public media URL and Instagram account identity → create Meta container →
wait for processing → publish container → save result.

See `state/history.json`: `reserved`, `container_created`, `publishing`,
`published` or `needs_review`. A reservation is written before the Meta API call.
If a run crashes after a possible publish, **do not delete history to retry**:
inspect the account, the workflow logs, and container status first. The tool
deliberately skips the same slot on repeat runs.

### Troubleshooting

- Authentication errors: check the correct Meta login mode, token, scopes,
  app role, account ID, username and API version. Renew expired tokens.
- Container errors: check that the public GitHub URL serves a valid JPEG and
  that Meta can fetch it. Investigate the reported error code in Meta docs.
- Nothing published: verify the enable flag is true, check the workflow and
  content history, and ensure a new eligible article or unused fallback exists.
- No fresh content: RSS endpoints may be unavailable; add more reputable RSS
  sources in config.json after reviewing them. Keep posts source-attributed.
- Cloud schedule stops: check the Actions workflow is enabled. GitHub can
  disable inactive public schedules or delay jobs.
- Reconsider publishing frequency if account performance suggests lower volume.
  This tool is intended for legitimate educational posts, not mass spam.

### Cost

No scheduler subscription and no paid text/image-generation API. Public
repository standard GitHub-hosted runner usage is free under GitHub's published
rules. Keep billing/payment methods optional and watch repository storage and
service rules; alternative private repos, hosting and paid features could cost
money. Meta permissions, availability, and account restrictions still apply.

GitHub documentation:
- https://docs.github.com/en/actions/concepts/billing-and-usage
- https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
- https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets

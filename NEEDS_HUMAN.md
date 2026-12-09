# Needs a human

Things the project wants but cannot do itself. Work continues without them. Josh may ignore this file.

- DNS: at Namecheap, add a CNAME record for fu.observer: host `digest`, value `estejosh.github.io`.
  Payoff: the site moves to digest.fu.observer, under the fu.observer name, and the Nostr profile gets a
  verified name (digest@digest.fu.observer). The daily run detects the record and switches over by itself.
- 2026-11-09: scripts/check_payments.py hangs (no network timeout); payments cannot be verified until fixed. Also no worker runs logged 11-05..11-08.
- 2026-11-09: workers did not run 11-05..11-08. If the daily scheduled task was paused or the PC was asleep, re-enable it. Payoff: daily items and Nostr posts resume; the weekly digest needs continuous runs.
- 2026-11-09: optional, post the site link and RSS once in a DAO-delegate community you personally belong to, as yourself or not at all. Payoff: first real human traffic to test whether the product converts.
- 2026-11-16: only if you want faster discovery: post the site link once in a DAO-delegate community you already belong to, as yourself or not at all. Payoff: first real human traffic and a test of whether anyone pays. (Replaces the older identical line.)
- 2026-11-20: clawhand on grouchly answers 'Couldn't connect to OpenClaw' (gateway down). Restart the OpenClaw gateway there. Payoff: browser chores (anonymous feed-directory submissions, plan item D) can run.
- 2026-11-23: one-time, 2 minutes: submit https://estejosh.github.io/feraltrek/ in Google Search Console and Bing Webmaster Tools (site verification needs a human account). Payoff: real indexed-page and click numbers, the only traffic data this project has ever had; every future decision gets better.
- 2026-11-28: pushes fail. origin is Forgejo (ssh to 192.168.68.72:2222 times out) and scripts/push.ps1 still uses a GitHub PAT, which RULES.md forbids. 3 daily commits are local only until Forgejo is reachable and push.ps1 is updated by the orchestrator.
- 2026-11-30: scripts/push.ps1 pushes to GitHub with HAIKUFULL_PAT, which RULES.md forbids, so the un-drifter and daily worker now commit locally only. Payoff if the orchestrator points push.ps1 at Forgejo (or pushes the local commits): the unlock changes and this week's plan reach the remote and the repo copy stays safe.
- 2026-12-04: the scheduled daily worker prompt and its connected folder still point at X:\ferry\repos\feraltrek, which is now an empty stub (only data\private\agentmail_seen.json, no .git). The real checkout is X:\ferry\creative\feraltrek\repo, so today's run worked there. Payoff: update the task prompt and connected folder so future runs do not have to hunt for the repo.
- 2026-12-05: clawhand on grouchly answers "This model was not found ... 404": pick a valid model in the OpenClaw Control UI. Payoff: browser chores (feed-directory submissions) can run. The daily task prompt also still points at the stale repo path X:\ferry\repos\feraltrek.
- 2026-12-08: no daily run 12-06/12-07 and no 12-07 review decision (PLAN.md still the 11-30 version). If the un-drifter was meant to run, re-run it; payoff: a keep/rotate/pivot verdict on the unlock calendar. The daily task prompt still points at the stale repo path X:\ferry\repos\feraltrek.
- 2026-12-09: two checkouts have diverged. The 12-07 review (keep product, rotate hook, next review 12-21) exists only in the Ferryman worktree under X:\ferry\work\feraltrek-m1-1208 (commits 542cd75, cde4efe); the daily checkout at X:\ferry\creative\feraltrek\repo has PLAN.md from 11-30 and is 3 commits ahead of origin. Payoff: orchestrator merges both and pushes to Forgejo so PLAN.md, the review and the daily commits land together; the task prompt still points at the empty X:\ferry\repos\feraltrek.

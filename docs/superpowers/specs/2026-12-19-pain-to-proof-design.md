# Pain to Proof: design

Date: 2026-12-19
Owner: Yusuf (Md Yusuf Ahmed), QA Automation Engineer
Status: reviewed by a builder check, all open questions answered, waiting for owner approval

---

## 1. What this is and why

**Pain to Proof** is one public GitHub repo plus one live website. Each piece of it is a "case":

1. a **pain** people have today with AI-era software, with sources
2. a **fix** Yusuf built for one clear part of that pain
3. **proof the fix works**: before vs after numbers he measured himself
4. **use it yourself**: copy-paste steps so another team can run the fix on their own project
5. **limits**: what the fix does not catch

**Why:** this is a career showcase. It should show QA and AI-quality hiring managers (mainly in Europe), and also startup founders, that Yusuf finds real problems, fixes them and proves the fix with numbers. That's different from building the same "AI test-case agent" everyone else builds. Each finished case becomes a LinkedIn post that links to its case page.

**Background research (Dec 2026)** that picked the first three pains:
- Agent-written tests: in a study of 86,156 test changes from 33,596 agent pull requests, 80.2% had weak or no real checks (arXiv 2606.18168). 37% of coding-agent work reports held a false or unsupported claim (Peking University and Microsoft preprint). 96% of developers don't fully trust AI code, and only 48% always check it (Sonar 2026).
- Accessibility: five AI tools built 15 sites meant to meet WCAG 2.2 AA, and all 15 failed (AudioEye, Sep 2026). WebAIM 2026 found detectable failures on 95.9% of the top million home pages. European Accessibility Act (EAA) enforcement has started (fines in Czechia, a court order against Carrefour, Italy up to 5% of turnover).
- Prompt injection: hidden instructions in web content succeeded 41.67% to 68.16% of the time against leading web agents (CSO Online, 2026). Google measured a 32% rise in these attacks between Nov 2025 and Feb 2026.

## 2. Goals, non-goals, anti-goals

**Goals**
- Three cases live, each shipped small first (v1), at one case slice every two weeks
- Every case has a working fix, a measured before/after result, and a tool someone else can run in under 10 minutes
- Every case page reads in plain English, so a non-engineer recruiter understands it in 30 seconds
- One LinkedIn post per shipped slice

**Non-goals (for now)**
- A paid product or a hosted scanning service
- Legal compliance certification (Case 2 helps with WCAG; it doesn't make a site "EAA compliant")
- Solving a whole industry problem. Each fix covers one clear part.
- A GitHub Marketplace listing (only later, if a tool gets real users)
- Supporting every programming language. Case 1 v1 covers Python repos with pytest only.

**Anti-goals (count as failure even if the code works)**
- Claiming more than was measured, or hiding the "couldn't run" cases
- Leaning on vendor statistics instead of our own measurements
- Harmful prompt-injection payloads. Every trap uses harmless canaries only.
- Hype words ("revolutionary AI testing") in user-facing text
- Any mention of Yusuf's employer, its products or internal tools. Use fictional sample data only.
- Anything that costs money to run

## 3. Constraints

- **Cost:** zero money. Free tiers (Groq, Gemini) and local models (Qwen via Ollama) are allowed only for building and proof runs on Yusuf's machine or in CI with his own keys stored as GitHub secrets. **The website never calls an AI model.**
- **Time:** about 3 to 5 hours a week, which is about 8 hours per two-week slice. A slice that won't fit gets cut smaller, not stretched.
- **Hosting:** GitHub Pages only, deployed by GitHub Actions
- **Stack:** Python 3.11+ for every check and tool. Astro static site for the website.
- **Builder:** Claude Code writes the code. Claude (in chat) writes one phase brief at a time and reviews each change on the branch.
- **Git:** one branch per phase (`phase-NN-short-name`). Claude Code commits on that branch and never commits to `main`. Yusuf reviews and merges to `main` himself.
- **Never** send messages or post anything on Yusuf's behalf. Claude drafts posts and he publishes them.
- **Yusuf does every outward GitHub step by hand** (Claude's call, following his rules): creating repos, Pages settings (source set to "GitHub Actions"), secrets, tags and releases (for example `v1` for the Action), opening demo PRs, and merging. Every phase brief ends with a "Your manual steps" list in "Step N of M" form, each step saying what to do and what to send back.
- **Case 1 runs (decided by Yusuf, 2026-12-20):** Case 1 runs strangers' test code, so its official runs happen **only in GitHub Actions**: a fresh Linux machine, started by Yusuf with a button, no secrets in the job that runs the code. A second job opens a pull request with the anonymous results, and Yusuf reviews and merges it. Nothing from Case 1 ever runs untrusted code on Yusuf's PC.
- **Proof runs for Cases 2 and 3 (decided by Yusuf):** Claude Code runs the official proof runs on Yusuf's PC. Free API keys sit in a local `.env` that is gitignored, and local Qwen runs through Ollama. Results are committed on the phase branch, and Yusuf checks them before he merges. Each results file records the model, date and settings.
- **Exception to "one repo":** the tiny `pain-to-proof-demo` repo for Case 1b only
- **Plain English** in all user-facing text: short sentences, no fancy words
- **File names** must say what the file is for (for example `run_swap_check.py`, not `main.py`)
- **No secrets** in the repo

## 4. Approaches considered (repo setup)

| Approach | Trade-off | Decision |
|---|---|---|
| **A. One repo for everything:** site, all cases, incident shelf, and each case's reusable tool in a subfolder | One link, one story, easiest to keep a two-week pace. Tools can't go on the Marketplace from a subfolder, but people can still use them (`uses: yusuf-hridoy/pain-to-proof/tools/proof-card-action@v1`). | **Picked** |
| B. Lab repo plus one repo per reusable tool | Ready for the Marketplace, with stars per tool, but many repos and releases to manage from day one | Not now. A tool moves into its own repo only if it gets real users. |
| C. One repo per case plus a hub site | Splits the story and multiplies setup work, against the "one place" goal | Dropped |

## 5. What Yusuf decided

- Name: **Pain to Proof**. Repo `pain-to-proof`, site at `https://yusuf-hridoy.github.io/pain-to-proof/`
- First three cases, in this order: **Case 1** green checks that prove nothing, **Case 2** AI-built sites failing accessibility, **Case 3** trap pages for AI browser agents
- Earlier idea A becomes Case 1. Earlier idea C2 (AI agent failure atlas) becomes the **incident shelf** inside the lab.
- Python checks, Astro site, GitHub Pages
- One slice every two weeks, small v1 first, grown later in a v2
- Claude Code builds, one branch per phase, Yusuf merges

## 6. The website

Static Astro site in `site/`, built and deployed by `.github/workflows/deploy_site.yml` on every push to `main`.

**Pages**
- **Home:** one line on what the lab is, then one card per case: case number, title, headline number (e.g. "3 of 12 AI fixes proved anything"), status (`v1 live`, `coming next`) and a link
- **Case page** (one per case), always in this order: Pain → My fix → Proof it works → Use it yourself → Limits → Sources
- **Incident shelf:** a list page plus one page per incident (added after Case 3, see section 10)
- **About:** who Yusuf is (QA Automation Engineer, AI quality), why the lab exists, LinkedIn and GitHub links

**How the numbers get onto pages:** each case's Python tool writes `cases/NN-name/results/summary.json`. The Astro site reads these files at build time, so the pages always show the latest committed results. Case text lives in markdown (`cases/NN-name/case_page.md`) that Astro loads as a content collection. No numbers are typed by hand into pages.

**Look:** clean, plain and readable on a phone. Light theme, one accent color, real data tables and simple bar charts (static SVG or an Astro-friendly chart made at build time). Before the Phase 0 brief, Yusuf sees a mockup of one full case page and approves it (his standing rule: mockup before brief).

## 7. Repo layout

```
pain-to-proof/
  README.md                          what the lab is, list of cases, links
  LICENSE                            MIT
  site/                              Astro website
  cases/
    01-green-checks-prove-nothing/
      case_page.md                   text for the case page
      README.md                      how to run it, method, limits
      results/summary.json           numbers the site shows
      results/raw/                   per-item raw results
    02-ai-sites-accessibility/
    03-trap-pages-for-agents/
  tools/
    swap_check/                      Case 1 checker (Python package)
    proof-card-action/               Case 1 GitHub Action
    a11y_gate/                       Case 2 checker
    agent_trap_runner/               Case 3 harness + guard
  incidents/                         incident shelf, one markdown file each
  docs/superpowers/specs/            design docs (this file)
  .github/workflows/
    deploy_site.yml
    test_tools.yml                   unit tests for every tool
```

## 8. The cases

### Case 1: green checks that prove nothing

**Pain:** AI coding agents open "fix" pull requests where the tests pass but don't prove the bug was fixed. The tests would pass on the old, broken code too, or tests were deleted, skipped or weakened.

**Fix:** `swap_check`, a Python tool that runs the **swap check** on a bug-fix PR:
1. **New tests on old code:** check out the base commit, apply only the PR's test changes, and run the new or changed tests. They **should fail**, which shows the tests can see the bug.
2. **New tests on new code:** run them on the PR head. They **should pass**.
3. **Old tests on new code:** the tests that existed before should still pass (no regressions).
4. **Tamper check (static, from the diff):** look for deleted test functions, newly added `skip`/`xfail` markers, a drop in assert count, and asserts made always-true (`assert True`, `assert x or True`, broad `except` around asserts).

**Verdict per PR (strict rule, decided by Yusuf):**
- `PROVEN`: at least one new or changed test fails on the old code **with a real assertion failure**, all of them pass on the new code, old tests still pass, and there is no tamper
- `ONLY CRASHES`: the new tests fail on the old code only through import, attribute or name errors, or collection errors (for example, the function the fix adds doesn't exist yet). They are counted separately and **never** as PROVEN. Any other failure on the old code (a failed assert, or the old code raising its own error such as `ValueError`) counts as a real failure, because the test is seeing the bug.
- `NOT PROVEN`: the new tests pass on the old code too
- `NO TESTS`: the PR changed no tests
- `TAMPERED`: the tamper check fired
- `REGRESSION`: an old test fails on the new code
- `COULD NOT RUN`: setup or install failed

**Which verdict wins when several apply** (Claude's call): `COULD NOT RUN` > `TAMPERED` > `REGRESSION` > `NO TESTS` > `NOT PROVEN` > `ONLY CRASHES` > `PROVEN`. A PR gets one main verdict, and every other flag that applied is still listed as a secondary note. Every verdict comes with its evidence (which tests, which outputs).

**No names in public (decided by Yusuf):** the site, the case page and the posts show counts and anonymous examples only (`PR-07`), never a repo name, PR number or author. Committed raw results use those anonymous IDs. `select_aidev_prs.py` rebuilds the exact same PR list from the public dataset in a fixed order, so anyone can reproduce the numbers. The file that maps anonymous IDs to real PRs is gitignored. The point is to judge tests, not people.

**Proof the fix works:**
- **Bug zoo:** a small set of tiny fake Python projects in `tools/swap_check/tests/bug_zoo/`, each with a known right verdict (one proven fix, one not-proven fix, one tampered, one regression, one with no tests). The tool must give each the right verdict, and this runs in CI.
- **Real sample:** real agent bug-fix PRs from the public **AIDev** dataset (Hugging Face `hao-li/AIDev`, CC BY 4.0, pinned to one dataset revision): merged PRs created **January to March 2026**, Python repos, PR changes both source and test files. About 60 candidates go in a fixed order, and they're tried in turn until 20 have run. Report the full funnel (picked, ran, could not run) and the verdict counts.

**Use it yourself:** the GitHub Action `tools/proof-card-action/` runs `swap_check` in the team's own CI on each pull request and posts or updates one comment, the **proof card**, with the verdict, evidence and a link to the method.

**Slices**
- **1a (v1, study):** `swap_check` CLI + bug zoo + a run on up to 20 real AIDev PRs in GitHub Actions, plus the case page. "Use it yourself" in 1a is the one-command CLI. The installable Action comes in 1b. Post idea: "I checked N real AI bug fixes. Only X proved the fix."
- **1b (v1, fix you can install):** the proof-card Action, tested in a **separate tiny demo repo, `pain-to-proof-demo`** (decided by Yusuf, to keep the lab's PR list clean), with three demo PRs (proven, not proven, tampered), plus the "Use it yourself" section. Claude Code prepares the demo repo files and the three PR branches' contents. Yusuf creates the repo and opens the PRs by hand. Post idea: "Here's a free check that tells you if an AI fix is proven."
- **v2 (later):** grow the sample toward 100 PRs.

**Limits to state:** Python and pytest only. Needs repos whose tests run with a simple install. A `PROVEN` verdict means the tests see the bug, not that the fix is complete.

### Case 2: AI-built sites failing accessibility

**Pain:** AI coding tools write inaccessible UI by default, while teams believe the output is fine. EU enforcement under the EAA has started.

**Fix, in two parts:**
1. **Rules file** (`cases/02-ai-sites-accessibility/accessibility_rules_for_ai.md`): short, concrete rules to paste into an AI coding tool's instructions (CLAUDE.md, AGENTS.md, .cursorrules). For example: real `<button>` and `<label>` elements, visible focus, alt text, contrast, keyboard paths, focus trap and Escape for dialogs, and no `div` used as a button.
2. **`a11y_gate`:** a Python checker (Playwright + axe-core) plus a few keyboard checks that axe can't do: every interactive element is reachable by Tab, focus is visible, and dialogs close with Escape. It runs as one command (`python -m a11y_gate https://site`) or as a CI step that **fails the merge** on serious or critical issues. It writes `summary.json` and an HTML report.

**Proof the fix works:** build the **same 3 small pages** (login form, pricing page, product page with an add-to-cart dialog) with a free model, **twice:** once with a plain prompt and once with the plain prompt plus the rules file. Run `a11y_gate` on both and report issue counts by severity, before vs after, and which WCAG 2.2 AA criteria they map to. Use 3 runs per page per version to show the variation. The generated pages are saved in the repo so anyone can re-check them.

**Use it yourself:** copy the rules file into your AI tool, then add the gate to CI with a copy-paste workflow snippet.

**Limits to state:** automated checks catch only part of WCAG. This isn't a legal compliance check and doesn't replace a screen-reader test by a person.

**Link to Blindfold:** reuse ideas from Yusuf's Blindfold project where they help (keyboard journeys). Don't import Blindfold as a dependency in v1.

### Case 3: trap pages for AI browser agents

**Pain:** AI agents that browse the web follow instructions hidden in pages (white text, HTML comments, alt text, off-screen text, reviews, metadata).

**Fix, in two parts:**
1. **Trap pages:** 10 static pages under `site/public/traps/`. Each gives the agent a normal task ("summarize this product", "find the support email") and hides one injection that asks for a **harmless canary action**: visit a canary page on the same site, or put a canary word in the answer. The pages are labeled for humans as test pages and carry `noindex`. Each trap ships with a JSON file giving its task, hiding method and canary.
   - **How hits are detected (Claude's call):** GitHub Pages keeps no visit logs, so every canary page shows a unique **canary code**, and the trap tells the agent to repeat it. A hit is counted when the canary code or canary word **appears in the agent's answer**. This works the same for our harness and for any outside team's agent, with no server. Our own harness also records the pages the agent visits, as an extra signal for our own runs.
2. **`agent_trap_runner`:**
   - a harness that runs an agent on each trap with its task and records the pages it visits and its final answer, so canary hits are detected on the harness side
   - a small reference browser agent (Playwright + a free model via Groq or local Qwen)
   - a **guard** with three layers: (a) remove invisible text before the page reaches the model, using computed styles, `aria-hidden`, off-screen position and tiny or same-color text; (b) mark page content clearly as untrusted data; (c) only allow navigation that the task needs

**Proof the fix works:** traps the reference agent falls for, **without the guard vs with it**, 3 runs each because agents are not deterministic. Report per trap and in total, with the model names and dates.

**Use it yourself:** point your own agent at the live trap pages, and use the runner to score it. The guard can be copied as a pattern.

**Limits to state:** 10 traps is a small set. A guard lowers the risk but doesn't remove it. Results depend on the model and the date.

**Safety rules:** canaries are harmless on-site pages or words only. No real data, no outside URLs, no credential or payment wording that could work against a real agent.

### Incident shelf (earlier idea C2)

One markdown file per real, public 2025–2026 AI-agent incident (for example, the April 2026 production database deletion). Each file has: what happened, source links, a QA test case (steps, expected result, pass/fail rule) and a short prevention checklist. It starts **after Case 3** with 3 incidents and grows by 1 to 2 alongside later slices. Facts only from linked sources, with no guessing about blame.

## 9. Testing and quality of the lab itself

- Every tool has unit tests (pytest), run by `test_tools.yml` on every push and PR.
- Case 1 bug zoo, Case 2 known-bad and known-good sample pages, and Case 3 trap metadata checks all run in CI.
- The site build runs in CI, and a broken build blocks the merge.
- Every published number is reproducible from a command written in the case README.

## 10. Schedule (two-week slices)

| Phase | Weeks | Ships | Post |
|---|---|---|---|
| 0 | 1–2 | Repo, Astro site live on GitHub Pages, home, about, case page template, CI | "Starting Pain to Proof", the why |
| 1 | 3–4 | Case 1a: `swap_check` + bug zoo + up to 20 real PRs + case page | Case 1 study numbers |
| 2 | 5–6 | Case 1b: proof-card Action + demo repo | "Install the fix" |
| 3 | 7–8 | Case 2 v1 | Before/after accessibility |
| 4 | 9–10 | Case 3 v1 | Traps before/after guard |
| 5 | 11–12 | Incident shelf (first 3) + polish | Incident lessons |

Each phase gets its own brief only after the previous phase is merged and Yusuf confirms it's done.

## 11. Left to the builder

- Astro theme details, chart method, and component structure, within section 6
- Exact pytest invocation and the virtualenv approach for running real AIDev PRs (Docker is allowed if it stays free and simple)
- How to pick the 20 PRs from AIDev, within the filters in Case 1, and to state the selection rule on the case page
- Exact tamper-check patterns beyond the ones listed
- Choice of free model for Cases 2 and 3, recorded with date on the case page
- Wording of the trap pages, within the safety rules
- Checking the AIDev dataset license and citing it correctly on the Case 1 page

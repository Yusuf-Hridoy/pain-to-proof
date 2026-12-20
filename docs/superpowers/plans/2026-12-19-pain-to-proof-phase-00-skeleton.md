# Pain to Proof: Phase 0 (lab skeleton) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. If those skills aren't installed in your Claude Code, follow the tasks in order and keep every step's test-first order.

**Goal:** Put the empty-but-real lab live on GitHub Pages: a home page with three case cards, a case page for each case (Pain filled in, other sections "coming next"), an About page, a shared results format that every later case writes into, and CI that guards it all.

**Architecture:** Every case lives in `cases/NN-name/` as `case_page.md` (the text) plus `results/summary.json` (the numbers). A small Python package `tools/lab_common` defines and checks the `summary.json` format and the case page rules. The Astro site in `site/` reads both at build time, so no number is ever typed by hand into a page. Two GitHub workflows test everything and deploy the site.

**Tech Stack:** Python 3.11+, pydantic 2, pytest 8 · Node 22, Astro 5 (content collections with the `glob` loader) · GitHub Actions, GitHub Pages

**Spec:** `docs/superpowers/specs/2026-12-19-pain-to-proof-design.md`

## Global Constraints

- Repo name `pain-to-proof`. Site URL `https://yusuf-hridoy.github.io/pain-to-proof/`, so Astro `site: "https://yusuf-hridoy.github.io"`, `base: "/pain-to-proof"`.
- Work only on branch `phase-00-skeleton`. Commit after each task. **Never commit to `main`, never push, never touch GitHub settings.** Yusuf does those.
- All user-facing text is plain English: short sentences, no fancy words, no hype words ("revolutionary", "game-changing", "cutting-edge").
- Never mention Yusuf's employer, its products or internal tools anywhere in the repo. Enforced by Task 2's forbidden-words check.
- File names say what the file is for. No `main.py`, `utils.py`, `helpers.ts`.
- No secrets in the repo. `.env` is gitignored.
- No AI calls anywhere in this phase. The website never calls AI.
- License: MIT, copyright "Md Yusuf Ahmed".
- Case page section headings, exactly and in this order: `Pain`, `My fix`, `Proof it works`, `Use it yourself`, `Limits`, `Sources`.
- Case status values, exactly: `coming-next`, `in-progress`, `live`.

## Review Focus

1. **Base path:** every internal link and asset must work under `/pain-to-proof/`, not only at `/`. Expectation: no built page contains `href="/` or `src="/` unless it starts with `/pain-to-proof/`. *(Test in Task 3)*
2. **Coming-next numbers:** a case with no results yet must show a clear "Results coming soon" line, never the words `undefined`, `null` or `NaN`. *(Tests in Tasks 1 and 3)*
3. **Missing or broken `summary.json`:** CI must fail with a message that names the file and the field, not a stack trace. A case folder without the file also fails. *(Test in Task 1)*
4. **Case page drift:** a `case_page.md` with a missing, renamed or out-of-order section must fail CI, naming the file and the problem. *(Test in Task 2)*
5. **Employer name leak:** any forbidden word (supplied through the `FORBIDDEN_WORDS` env var, never stored in the repo) found in any tracked text file fails CI, naming the file and line, case-insensitive. *(Test in Task 2)*

---

## Before you start (Claude Code)

Yusuf has already created the GitHub repo with one starter commit on `main` and cloned it (see "Your manual steps", Steps 1–2). Then:

```bash
git checkout -b phase-00-skeleton
mkdir -p docs/superpowers/specs docs/superpowers/plans
```

Copy the design doc and this plan into those two folders (Yusuf gives you both files), then commit:

```bash
git add docs/
git commit -m "docs: add Pain to Proof design and Phase 0 plan"
```

---

### Task 1: Results format and validator (`tools/lab_common`)

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `LICENSE`
- Create: `tools/__init__.py`, `tools/lab_common/__init__.py` (so `python -m tools.lab_common...` works from the repo root)
- Create: `tools/lab_common/summary_schema.py`
- Create: `tools/lab_common/validate_all_summaries.py`
- Test: `tools/lab_common/tests/test_summary_schema.py`, `tools/lab_common/tests/test_validate_all_summaries.py`

**Interfaces:**
- Produces:
  - `class SummaryError(Exception)` with attributes `path: Path`, `message: str`. `str()` gives `"<path>: <message>"`.
  - pydantic models in `summary_schema.py`:
    - `Headline(value: str | None, label: str)`
    - `RunInfo(date: datetime.date | None = None, command: str | None = None, models: list[str] = [], settings: dict[str, str] = {})`
    - `Bar(label: str, value: float, group: Literal["before", "after"] | None = None)`
    - `DataTable(title: str, columns: list[str], rows: list[list[str | int | float]])`
    - `CaseSummary(case_id: str, version: str, status: Literal["coming-next", "in-progress", "live"], headline: Headline, run: RunInfo, bars: list[Bar] = [], tables: list[DataTable] = [])`
  - `load_summary(path: Path) -> CaseSummary`, which raises `SummaryError` on bad JSON or a bad field, with the field name in the message
  - `find_case_folders(cases_dir: Path) -> list[Path]`: folders matching `NN-name`, sorted
  - `validate_all(cases_dir: Path) -> list[str]`: one plain-English error string per problem, or an empty list
  - CLI: `python -m tools.lab_common.validate_all_summaries [cases_dir]` (default `cases`). Prints errors and exits 1 if there are any, else prints `All N case summaries are valid.` and exits 0.

**Rules the model must enforce** (as pydantic validators):
- `status == "live"` requires `headline.value` not None, `run.date` not None, and `run.command` not None.
- Every `DataTable` row has the same length as `columns`.
- `validate_all` also checks: `case_id` equals the folder name, and every case folder has `results/summary.json`.

- [ ] **Step 1: Write the failing tests**

```python
def test_coming_next_summary_allows_empty_headline(tmp_path):
    p = write_json(tmp_path / "s.json", {"case_id": "01-x", "version": "v0", "status": "coming-next",
        "headline": {"value": None, "label": "Results coming soon"}, "run": {}})
    s = load_summary(p)
    assert s.headline.value is None and s.bars == [] and s.tables == []

def test_live_summary_without_date_is_rejected(tmp_path):
    p = write_json(tmp_path / "s.json", {"case_id": "01-x", "version": "v1", "status": "live",
        "headline": {"value": "3 of 12", "label": "AI fixes proved the fix"},
        "run": {"command": "python -m x"}})
    with pytest.raises(SummaryError) as e:
        load_summary(p)
    assert "date" in str(e.value) and "s.json" in str(e.value)

def test_table_row_length_must_match_columns(tmp_path): ...   # row of 2 under 3 columns -> SummaryError mentioning "row"
def test_broken_json_gives_plain_error_not_traceback(tmp_path): ...  # file "{oops" -> SummaryError mentioning "not valid JSON"
def test_validate_all_reports_missing_summary_file(tmp_path): ...    # cases/02-y/ with no results -> one error naming "02-y" and "summary.json"
def test_validate_all_reports_case_id_mismatch(tmp_path): ...        # folder 01-a, case_id "01-b" -> error naming both
def test_validate_all_ok_returns_empty_list(tmp_path): ...           # two good folders -> []
```

(`write_json` is a small helper in the test file.)

- [ ] **Step 2: Run the tests and see them fail**

Run: `pytest tools/lab_common -v`
Expected: FAIL (import errors, because the module doesn't exist yet)

- [ ] **Step 3: Implement**

`pyproject.toml`: project `pain-to-proof-tools`, `requires-python = ">=3.11"`, dependencies `pydantic>=2.6`, optional `dev = ["pytest>=8"]`, packages found under `tools`. `.gitignore`: `.env`, `.venv/`, `__pycache__/`, `node_modules/`, `site/dist/`, `site/.astro/`, `**/private_pr_map*.json`. `LICENSE`: MIT, 2026, Md Yusuf Ahmed. Wrap pydantic's `ValidationError` into `SummaryError`, joining each error as `field.path: message`.

- [ ] **Step 4: Run the tests and see them pass**

Run: `pip install -e ".[dev]" && pytest tools/lab_common -v`
Expected: all PASS

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml .gitignore LICENSE tools/lab_common
git commit -m "feat(lab_common): results format and validator for case summaries"
```

---

### Task 2: Three case folders, case page rules and forbidden-words check

**Files:**
- Create: `tools/lab_common/case_page_rules.py`
- Create: `tools/lab_common/forbidden_words.py`
- Create: `tools/lab_common/check_repo_text.py` (CLI that runs both checks)
- Create: `cases/01-green-checks-prove-nothing/case_page.md` and `results/summary.json`
- Create: `cases/02-ai-sites-accessibility/case_page.md` and `results/summary.json`
- Create: `cases/03-trap-pages-for-agents/case_page.md` and `results/summary.json`
- Test: `tools/lab_common/tests/test_case_page_rules.py`, `tools/lab_common/tests/test_forbidden_words.py`, `tools/lab_common/tests/test_real_cases_are_valid.py`

**Interfaces:**
- Consumes: `validate_all(cases_dir)` from Task 1
- Produces:
  - `REQUIRED_SECTIONS: list[str] = ["Pain", "My fix", "Proof it works", "Use it yourself", "Limits", "Sources"]`
  - `REQUIRED_FRONT_MATTER = {"case_number": int, "title": str, "one_line_pain": str}`
  - `check_case_page(path: Path) -> list[str]`: errors for missing or ill-typed front matter, missing sections, extra H2 sections, or wrong order (H2 = lines starting `## `)
  - `find_forbidden_words(root: Path, words: list[str]) -> list[str]`: scans git-tracked text files (`git ls-files`), case-insensitive, whole-word, and returns `"path:line: found '<word>'"`. If `words` is empty, it returns `[]`.
  - `words_from_env() -> list[str]`: splits the env var `FORBIDDEN_WORDS` on commas, trims spaces and drops empty items
  - CLI `python -m tools.lab_common.check_repo_text`: runs `check_case_page` on every `cases/*/case_page.md`, `validate_all("cases")`, and `find_forbidden_words(".", words_from_env())`. Exits 1 on any error. When `FORBIDDEN_WORDS` is unset it prints `Forbidden-words check skipped: FORBIDDEN_WORDS not set.` (not an error locally; CI always sets it).

- [ ] **Step 1: Write the failing tests**

```python
def test_sections_out_of_order_are_reported(tmp_path):
    p = write_page(tmp_path, sections=["Pain", "Proof it works", "My fix", "Use it yourself", "Limits", "Sources"])
    errors = check_case_page(p)
    assert any("order" in e for e in errors)

def test_missing_section_is_named(tmp_path): ...       # without "Limits" -> error contains "Limits"
def test_missing_front_matter_key_is_named(tmp_path): ...  # without one_line_pain -> error contains "one_line_pain"
def test_good_page_has_no_errors(tmp_path): ...        # -> []

def test_forbidden_word_found_case_insensitive_with_line(tmp_path): ...
    # git-init tmp repo, tracked file line 3 "we use AcmeCorp tools", words ["acmecorp"] -> ["file.md:3: found 'acmecorp'"]
def test_forbidden_word_inside_other_word_is_not_flagged(tmp_path): ...  # "acme" vs "acmeville" -> []
def test_empty_word_list_finds_nothing(tmp_path): ...

def test_the_three_real_cases_pass_all_checks():
    assert validate_all(Path("cases")) == []
    for page in sorted(Path("cases").glob("*/case_page.md")):
        assert check_case_page(page) == [], page
```

- [ ] **Step 2: Run the tests and see them fail**

Run: `pytest tools/lab_common -v`
Expected: the new tests FAIL (missing modules and case files). Task 1's tests still PASS.

- [ ] **Step 3: Implement the two checkers and the CLI**

Parse front matter with a minimal split on the first two `---` lines plus `yaml.safe_load`. Add `pyyaml>=6` to the dependencies.

- [ ] **Step 4: Write the three case folders**

Front matter and "Pain" text for each case are below. Every other section's body is exactly: `Coming in the next slice. Follow along on [LinkedIn](https://www.linkedin.com/in/md-yusuf-ahmed).` Under "Sources", use the listed links as a bullet list.

**01-green-checks-prove-nothing**: `case_number: 1`, `title: "Green checks that prove nothing"`, `one_line_pain: "AI says the fix is done and the tests pass, but the tests don't prove the bug is gone."`
Pain (plain English, 3 to 5 short sentences): AI coding agents now open many bug-fix pull requests. Often the tests pass but would also pass on the old, broken code, or tests were removed or weakened. One study found that 80.2% of test changes in agent pull requests had weak checks or no real checks. A green check mark is not proof.
Sources:
- https://arxiv.org/html/2606.18168v1
- https://www.sonarsource.com/blog/state-of-code-developer-survey-report-the-current-reality-of-ai-coding/
- https://fourweekmba.com/ai-37-of-coding-agents-work-reports-hold-a-false-claim-study/

**02-ai-sites-accessibility**: `case_number: 2`, `title: "AI-built sites that shut people out"`, `one_line_pain: "AI tools build websites that many disabled people can't use, and EU rules now apply."`
Pain: Five AI tools were asked to build 15 websites that meet accessibility rules, and all 15 failed. Most teams still believe their AI code is fine. In Europe, the European Accessibility Act now leads to fines and court cases.
Sources:
- https://venturebeat.com/technology/we-asked-five-ai-tools-to-build-accessible-websites-all-15-sites-failed
- https://smashingmagazine.com/2026/12/accessibility-debt-vibe-coding/
- https://www.levelaccess.com/blog/eaa-compliance-in-2026-how-enforcement-has-evolved-and-what-to-expect-next/

**03-trap-pages-for-agents**: `case_number: 3`, `title: "Hidden text that hijacks AI agents"`, `one_line_pain: "AI agents that browse the web follow orders hidden inside web pages."`
Pain: AI agents now read web pages and act for people. Attackers hide instructions in pages, in white text, comments or reviews. Tests found these hidden orders worked 42% to 68% of the time against leading agents, and attacks found on the open web are rising.
Sources:
- https://www.csoonline.com/article/4184455/prompt-injection-breaks-todays-ai-agents-st.html
- https://decrypt.co/365677/google-prompt-injection-ai-agents-paypal-enterprise
- https://brave.com/blog/unseeable-prompt-injections/

Each `summary.json`: `case_id` = folder name, `version: "v0"`, `status: "coming-next"`, `headline: {"value": null, "label": "Results coming soon"}`, `run: {}`.

- [ ] **Step 5: Run everything and see it pass**

Run: `pytest tools/lab_common -v && FORBIDDEN_WORDS="examplecorp" python -m tools.lab_common.check_repo_text`
Expected: all tests PASS, then `All 3 case summaries are valid.` and exit 0.

- [ ] **Step 6: Commit**

```bash
git add tools/lab_common cases pyproject.toml
git commit -m "feat: three case folders with case page rules and forbidden-words check"
```

---

### Task 3: Astro website (home, case pages, about)

**Files:**
- Create: `site/package.json`, `site/astro.config.mjs`, `site/tsconfig.json`
- Create: `site/src/content.config.ts`
- Create: `site/src/lib/build_url_with_base.ts`
- Create: `site/src/lib/load_case_data.ts`
- Create: `site/src/layouts/SiteLayout.astro`
- Create: `site/src/components/CaseCard.astro`, `HeadlineNumber.astro`, `BeforeAfterBars.astro`, `ResultsTable.astro`
- Create: `site/src/pages/index.astro`, `site/src/pages/about.astro`, `site/src/pages/cases/[slug].astro`
- Create: `site/src/styles/site.css`
- Test: `site/tests/check_built_pages.test.mjs` (Node's built-in `node:test`, run on `dist/`)

**Interfaces:**
- Consumes: case folders and the `summary.json` format from Tasks 1–2 (JSON field names exactly as in `CaseSummary`)
- Produces:
  - `withBase(path: string): string`: returns `/pain-to-proof/` + path without a leading slash. **Every** internal `href` and `src` goes through it.
  - `interface CaseEntry { slug: string; caseNumber: number; title: string; onePain: string; summary: CaseSummary; }`, where `CaseSummary` is a TS type mirroring the Python model
  - `loadAllCases(): Promise<CaseEntry[]>`, sorted by `caseNumber`. It reads front matter and body from the content collection and `summary.json` with `node:fs` from `../cases/<slug>/results/summary.json`. If the JSON is missing it throws `Error("Missing results file: cases/<slug>/results/summary.json")`.
  - content collection `cases`: `glob({ base: "../cases", pattern: "*/case_page.md", generateId: ({ entry }) => entry.split("/")[0] })`, with a zod schema for the three front-matter keys

**Page content (exact copy):**
- **Site title:** `Pain to Proof`
- **Home intro:** `Real problems people have with AI-built software. For each one, I build a small fix and prove it works with real numbers.`
- **Home case card:** `Case 0N` · title · `one_line_pain` · the headline, where a `null` value renders `Results coming soon` · a status badge with text `Coming next`, `In progress` or `Live` · a link `Read the case`
- **Case page:** title, one-line pain, headline block, then the markdown body (which holds the six sections). If `bars` is non-empty, `BeforeAfterBars` renders a static inline SVG under "Proof it works". If `tables` is non-empty, `ResultsTable` renders each table there too. Footer of each case: `Last run: <date> · Command: <command>`, shown only when `status` is `live`.
- **About:** `I'm Md Yusuf Ahmed, a QA Automation Engineer focused on AI quality.` / `I started Pain to Proof to work on real problems in AI-built software, one at a time. Each case shows the problem, my fix, and the numbers that prove it works, including what it can't do yet.` / links: GitHub `https://github.com/Yusuf-Hridoy`, LinkedIn `https://www.linkedin.com/in/md-yusuf-ahmed`
- **Nav on every page:** `Home`, `About`, `GitHub` (to the repo `https://github.com/Yusuf-Hridoy/pain-to-proof`)
- **Look:** light theme, system font stack, one accent color, max content width 760px, readable at 375px wide (cards stack in one column), visible focus outline on links

- [ ] **Step 1: Write the failing page checks**

```js
test("home lists three cases in order", () => {
  const html = read("dist/index.html");
  assert.ok(html.indexOf("Case 01") < html.indexOf("Case 02") && html.indexOf("Case 02") < html.indexOf("Case 03"));
});
test("no page shows undefined, null or NaN as text", () => { /* strip tags from every dist/**/*.html, assert no \b(undefined|null|NaN)\b */ });
test("coming-next case shows 'Results coming soon'", () => { /* dist/cases/01-green-checks-prove-nothing/index.html includes it */ });
test("every internal link and asset uses the base path", () => {
  /* for every href=/src= starting with "/": assert it starts with "/pain-to-proof/" */
});
test("each case page has the six sections in order", () => { /* h2 texts === REQUIRED order */ });
test("about page has LinkedIn and GitHub links", () => {});
```

- [ ] **Step 2: Run them and see them fail**

Run: `cd site && npm install && npm run build; node --test tests/`
Expected: FAIL (no site yet, or `dist/` missing)

- [ ] **Step 3: Build the site to the interfaces and copy above**

`astro.config.mjs`: `site: "https://yusuf-hridoy.github.io"`, `base: "/pain-to-proof"`, `trailingSlash: "always"`, static output. `package.json` scripts: `dev`, `build`, `test` (`node --test tests/`). Pin Astro to `^5`.

- [ ] **Step 4: Run and see the checks pass**

Run: `cd site && npm run build && npm test`
Expected: build succeeds and all page checks PASS. Also open `npm run dev` once, check the home page at 375px wide in the browser's device view, and note the result in the commit message body.

- [ ] **Step 5: Commit**

```bash
git add site
git commit -m "feat(site): Astro site with home, case pages and about, reading case data at build time"
```

---

### Task 4: CI workflows and README

**Files:**
- Create: `.github/workflows/test_tools.yml`
- Create: `.github/workflows/deploy_site.yml`
- Create: `README.md` (replaces the starter README)

**Interfaces:**
- Consumes: `pytest tools`, `python -m tools.lab_common.check_repo_text`, `npm run build`, `npm test` from Tasks 1–3
- Produces: two workflows Yusuf turns on in his manual steps

**`test_tools.yml`:** runs on `push` and `pull_request`. Job `python-checks`: Python 3.11, `pip install -e ".[dev]"`, `pytest tools -v`, then `python -m tools.lab_common.check_repo_text` with `env: FORBIDDEN_WORDS: ${{ secrets.FORBIDDEN_WORDS }}`. If the secret is empty on a push to `main`, the step **fails** with the message `FORBIDDEN_WORDS secret is not set.` (the `--require-words` flag added in Step 3 below; CI always passes it). Job `site-checks`: Node 22, `npm ci` and `npm run build && npm test` in `site/`.

**`deploy_site.yml`:** runs on `push` to `main` and on `workflow_dispatch`. Permissions `contents: read`, `pages: write`, `id-token: write`. Concurrency group `pages`. Build with Node 22 in `site/`, `actions/upload-pages-artifact` with path `site/dist`, then `actions/deploy-pages`.

**README.md** (plain English): what Pain to Proof is (copy the home intro), the case shape (Pain → My fix → Proof it works → Use it yourself → Limits), a table of the three cases with status, a link to the live site, "How to run the checks locally" (the Task 1–3 commands), and License: MIT.

- [ ] **Step 1: Add the failing test for `--require-words`**

```python
def test_require_words_flag_fails_when_env_missing(monkeypatch, capsys):
    monkeypatch.delenv("FORBIDDEN_WORDS", raising=False)
    assert run_cli(["--require-words"]) == 1
    assert "FORBIDDEN_WORDS secret is not set." in capsys.readouterr().out
```

- [ ] **Step 2: Run it and see it fail**

Run: `pytest tools/lab_common -k require_words -v`
Expected: FAIL

- [ ] **Step 3: Add the flag, then write both workflows and the README**

- [ ] **Step 4: Verify**

Run: `pytest tools -v && FORBIDDEN_WORDS="examplecorp" python -m tools.lab_common.check_repo_text --require-words && cd site && npm run build && npm test`
Expected: everything PASS, exit 0. Also run `python -c "import yaml,sys;[yaml.safe_load(open(f)) for f in sys.argv[1:]]" .github/workflows/*.yml`, which should print no error.

- [ ] **Step 5: Commit**

```bash
git add .github README.md tools/lab_common
git commit -m "ci: test and deploy workflows, README"
```

Then stop and tell Yusuf: "Phase 0 is ready on branch phase-00-skeleton." List every commit.

---

## Your manual steps (Yusuf)

Do Steps 1 to 3 **before** giving this plan to Claude Code, and Steps 4 to 8 **after** it says Phase 0 is ready.

1. **Step 1 of 8:** On GitHub, create a **public** repo named `pain-to-proof`. Tick "Add a README file" so `main` has a first commit. No license and no .gitignore (the plan adds both). Send me: the repo link.
2. **Step 2 of 8:** Clone it on your PC and open the folder in Claude Code. Put the design doc and this plan file next to it. Send me: "cloned".
3. **Step 3 of 8:** Give Claude Code this message: "Follow docs/superpowers/plans/2026-12-19-pain-to-proof-phase-00-skeleton.md exactly, task by task, on branch phase-00-skeleton. Never commit to main or push." Send me: nothing. Wait until it says Phase 0 is ready.
4. **Step 4 of 8:** Run `git push -u origin phase-00-skeleton`. Send me: the branch link. I'll review every commit before you merge.
5. **Step 5 of 8:** In the repo, go to Settings → Secrets and variables → Actions → New repository secret. Name it `FORBIDDEN_WORDS`. For the value, type your employer's and its products' names separated by commas. Send me: "secret added" (never send the words themselves).
6. **Step 6 of 8:** Go to Settings → Pages → Build and deployment → Source, and pick **GitHub Actions**. Send me: "pages set".
7. **Step 7 of 8:** After my review says OK, open a pull request from `phase-00-skeleton` to `main`, wait for both checks to go green, then merge. Send me: a screenshot of the green checks.
8. **Step 8 of 8:** Open `https://yusuf-hridoy.github.io/pain-to-proof/` on your phone. Send me: a screenshot of the home page. That's Phase 0 done, and I'll draft the "Starting Pain to Proof" LinkedIn post for you to publish.

---

## Roadmap (later phases get their own detailed plan only after the previous one is merged)

| Phase | Weeks | Ships | Main pieces |
|---|---|---|---|
| 1 | 3–4 | Case 1a | `tools/swap_check` CLI (swap check + tamper check, strict PROVEN, ONLY CRASHES, verdict order), bug zoo of 5 tiny projects, `select_aidev_prs.py`, run on up to 20 AIDev PRs with anonymous IDs, case page sections filled, `summary.json` live |
| 2 | 5–6 | Case 1b | `tools/proof-card-action` (composite action, comment posted from a separate safe workflow, never `pull_request_target` with PR code), files for the `pain-to-proof-demo` repo and its three demo PRs, "Use it yourself" section, `v1` tag (by Yusuf) |
| 3 | 7–8 | Case 2 v1 | `accessibility_rules_for_ai.md`, `tools/a11y_gate` (Playwright + axe + Tab/focus/Escape checks, HTML report), 3 pages × 2 versions × 3 runs with a free model, before/after bars |
| 4 | 9–10 | Case 3 v1 | 10 trap pages with canary codes in `site/public/traps/`, `tools/agent_trap_runner` (harness, reference agent, 3-layer guard), 3 runs each without and with the guard |
| 5 | 11–12 | Incident shelf | `incidents/` with the first 3 incidents, incident pages on the site, polish |

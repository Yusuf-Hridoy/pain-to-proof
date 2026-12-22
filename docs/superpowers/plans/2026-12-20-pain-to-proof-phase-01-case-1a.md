# Pain to Proof: Phase 1 (Case 1a, green checks that prove nothing) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. If those skills aren't installed, follow the tasks in order and keep every step's test-first order.

**Goal:** Polish the site for sharing, build `swap_check` (does a PR's test really prove its fix?), prove it on a bug zoo, pick real AI bug-fix PRs from AIDev, run them safely in GitHub Actions, and publish the honest results on the Case 1 page.

**Architecture:** `swap_check` is a small Python package. Its core compares two folder trees (old code, new code) and runs pytest three ways (new tests on new code, new tests on old code, old tests on new code), plus a static tamper check on the test files. The core never touches git, so the bug zoo tests it with plain folders. A thin git layer turns a real repo and two commits into those trees. A selection script picks candidates from the AIDev dataset with DuckDB, reading only the columns it needs. A manual GitHub workflow runs the sample on a throwaway Linux machine with no secrets, and a second job opens a results pull request. The site reads the new `summary.json` exactly as it does today.

**Tech Stack:** Python 3.11+ (3.12 in the workflow), pytest, DuckDB (`hf://` parquet reads), `huggingface_hub`, Pillow (one-off preview image), Astro 5, GitHub Actions, `gh` CLI.

**Spec:** `docs/superpowers/specs/2026-12-19-pain-to-proof-design.md` (updated 2026-12-20; this plan's commits include the updated file)

## Global Constraints

- Branch `phase-01-case-1a`. Commit after every task. **Never commit to `main`, never push, never change GitHub settings, never run the workflow yourself.**
- **Never run untrusted repo code on this PC.** Locally, `swap_check` runs only on the bug zoo and on the tiny repos the tests create. Real AIDev PRs run only inside the GitHub workflow.
- Committed results must never contain a repo name, owner, PR number, author, file path, test name or code from a real PR. Only anonymous IDs (`PR-01` …), the agent label, verdicts, counts and fixed-template reasons.
- Plain English in all user-facing text. No hype words. No employer names anywhere (the forbidden-words check enforces this).
- Self-explanatory file names. No `utils.py`, `helpers.py` or `main.py`.
- Verdict names, exactly: `PROVEN`, `ONLY CRASHES`, `NOT PROVEN`, `NO TESTS`, `TAMPERED`, `REGRESSION`, `COULD NOT RUN`.
- Verdict precedence, exactly: `COULD NOT RUN` > `TAMPERED` > `REGRESSION` > `NO TESTS` > `NOT PROVEN` > `ONLY CRASHES` > `PROVEN`.
- A **crash** is a failure whose exception type is `ImportError`, `ModuleNotFoundError`, `AttributeError` or `NameError`, or a collection or setup error. Every other failure is a **real failure**.
- Sample settings: 60 candidates, stop after **20 that ran**, **10 minutes** per PR, dataset pinned to one revision.

## Review Focus

1. **Identity leak in results:** a raw result or summary that contains a repo name, owner, PR number, file path or test name. Expect the build of the results to refuse and stop. *(Tests in Task 6)*
2. **Hanging tests:** a test that sleeps forever or forks children. Expect it to be killed at the time limit with the whole process group, then `COULD NOT RUN` with reason "timed out". *(Zoo case in Task 3)*
3. **Flaky new tests:** a new test that passes and fails at random would fake a PROVEN. The new tests run twice on the new code, and any difference gives `COULD NOT RUN` with reason "tests are flaky". *(Test in Task 3)*
4. **Test classes and parametrized tests:** `TestX::test_y` and `test_y[case-1]` must map to their function for "new or changed" detection, so a parametrize change is seen. *(Tests in Task 2)*
5. **Untrusted code seeing the token:** a repo's tests reading `GITHUB_TOKEN` or runner variables from their environment. Expect the variables to be absent for every pip and pytest subprocess. *(Test in Task 6)*
6. **Install fails, or the new tests fail on the new code:** never a verdict about the tests. Always `COULD NOT RUN` with its own reason, and counted in the funnel. *(Tests in Tasks 3 and 4)*

---

## Before you start (Claude Code)

```bash
git checkout main && git pull
git checkout -b phase-01-case-1a
```

Yusuf gives you two files. Replace `docs/superpowers/specs/2026-12-19-pain-to-proof-design.md` with the updated one, and add this plan to `docs/superpowers/plans/`. Then:

```bash
git add docs/ && git commit -m "docs: Phase 1 plan and design update for Case 1 runs"
```

---

### Task 1: Site polish (sharing, one status line, safer chart placement)

**Files:**
- Modify: `site/src/layouts/SiteLayout.astro`, `site/src/components/CaseCard.astro`, `site/src/pages/index.astro`, `site/src/pages/about.astro`, `site/src/pages/cases/[slug].astro`, `site/src/styles/site.css`
- Create: `site/public/favicon.svg`, `site/public/link_preview.png`, `tools/site_assets/make_link_preview_image.py`
- Modify: `tools/lab_common/case_page_rules.py`, all three `cases/*/case_page.md`
- Test: `site/tests/check_built_pages.test.mjs`, `tools/lab_common/tests/test_case_page_rules.py`

**Interfaces:**
- `SiteLayout` props become `{ pageTitle: string; description: string }`. It adds `meta name="description"`, `og:title`, `og:description`, `og:type=website`, `og:url` (the page's absolute URL), `og:image` = `https://yusuf-hridoy.github.io/pain-to-proof/link_preview.png`, `twitter:card=summary_large_image`, and `link rel="icon"` to `withBase("/favicon.svg")`.
- Descriptions: home uses the intro sentence, a case page uses its `one_line_pain`, About uses `Who builds Pain to Proof, and why.`
- `RESULTS_MARKER = "<!-- results-go-here -->"` in `case_page_rules.py`. It must appear **exactly once**, after `## Proof it works` and before `## Use it yourself`. `[slug].astro` places bars and tables at the marker. If the marker is missing, the build throws `Error("cases/<slug>/case_page.md: results marker missing")`. The heading-split code and its fallback are removed.
- Case card shows **one** status line: when `status` is `live`, the headline number and label plus the badge `Live`; otherwise only `Coming next · results soon` (or `In progress · results soon`). The case **page** still shows `Results coming soon` until the case is live.
- `make_link_preview_image.py` draws a 1200×630 PNG: white background, "Pain to Proof" large, the intro sentence below, "Real problems. Small fixes. Real numbers." at the bottom. Pillow is a dev-only dependency, and the PNG is committed.

- [ ] **Step 1: Write the failing tests**

```js
test("every page has a description and a link preview image", () => { /* each dist html: meta description non-empty, og:image === absolute link_preview.png URL, og:title present */ });
test("favicon link uses the base path", () => {});
test("home card shows one status line for a coming-next case", () => {
  /* the Case 01 card contains "Coming next · results soon" once and does NOT contain "Results coming soon" */
});
test("each case page has the six sections in order", () => {
  /* number of dist/cases dirs === number of NN-name folders in ../../cases — no hard-coded 3 */
});
```

```python
def test_results_marker_missing_is_reported(tmp_path): ...       # error names the file and "results marker"
def test_results_marker_outside_proof_section_is_reported(tmp_path): ...
def test_results_marker_twice_is_reported(tmp_path): ...
```

- [ ] **Step 2: Run them and see them fail**

Run: `pytest tools -q` and `cd site && npm run build && npm test`
Expected: the new tests FAIL. Everything else still passes.

- [ ] **Step 3: Implement the interfaces above, and add the marker line under "Proof it works" in all three case pages**

Confirm with one built page that the HTML comment survives Astro's markdown rendering. If it doesn't, stop and report.

- [ ] **Step 4: Run and see everything pass**

Run: `pytest tools -q && FORBIDDEN_WORDS="zzqq" python -m tools.lab_common.check_repo_text --require-words && cd site && npm run build && npm test`
Expected: all PASS, exit 0.

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(site): link previews, favicon, one status line, marker-based results placement"
```

(`git add` the new files first.)

---

### Task 2: Test changes and tamper check (pure functions, no running)

**Files:**
- Create: `tools/swap_check/__init__.py`, `tools/swap_check/find_test_changes.py`, `tools/swap_check/find_tamper_flags.py`
- Test: `tools/swap_check/tests/test_find_test_changes.py`, `tools/swap_check/tests/test_find_tamper_flags.py`

**Interfaces:**
- `is_test_file(path: str) -> bool`: true for `.py` files named `test_*.py` or `*_test.py`, or any `.py` under a `tests/` or `test/` folder, except `conftest.py`, `__init__.py`
- `test_functions(source: str) -> dict[str, str]`: maps test IDs to an `ast.dump` of the function **including its decorators**. IDs are `test_name` or `ClassName::test_name` (classes starting with `Test`). Bad syntax returns `{}`.
- `@dataclass(frozen=True) class TestChanges: new_or_changed: frozenset[str]; removed: frozenset[str]`
- `find_test_changes(base_source: str | None, head_source: str) -> TestChanges`, where `None` means the file is new
- `TAMPER_CODES = ("REMOVED_TEST", "ADDED_SKIP", "FEWER_ASSERTS", "ALWAYS_TRUE_ASSERT")`
- `find_tamper_flags(base_source: str | None, head_source: str) -> list[str]`: sorted codes, each appearing at most once:
  - `REMOVED_TEST`: a test ID in base is missing in head
  - `ADDED_SKIP`: a test gained `pytest.mark.skip`, `skipif`, `xfail`, or `unittest.skip*`, or its body gained a call to `pytest.skip(` or `pytest.xfail(`
  - `FEWER_ASSERTS`: the total of `assert` statements plus `self.assert*`/`pytest.raises` calls in the file went down
  - `ALWAYS_TRUE_ASSERT`: a **new or changed** test has `assert <constant truthy>` or `assert <expr> or True`

- [ ] **Step 1: Write the failing tests** (names and assertions)

```python
def test_new_file_makes_every_test_new(): assert find_test_changes(None, "def test_a(): assert f() == 1\n").new_or_changed == {"test_a"}
def test_unchanged_test_is_not_counted(): ...            # same source both sides -> empty
def test_changed_parametrize_counts_as_changed(): ...    # decorator args differ -> {"test_a"}
def test_class_methods_get_class_prefix(): ...           # {"TestCart::test_total"}
def test_removed_test_is_listed(): ...                   # removed == {"test_old"}
def test_conftest_is_not_a_test_file(): assert not is_test_file("tests/conftest.py")

def test_added_skip_marker_flags(): assert find_tamper_flags(BASE, HEAD_WITH_SKIP) == ["ADDED_SKIP"]
def test_removed_test_flags(): ...
def test_fewer_asserts_flags(): ...
def test_assert_true_in_new_test_flags(): ...
def test_honest_change_has_no_flags(): ...               # -> []
def test_bad_syntax_does_not_crash(): ...                # -> [] and no exception
```

- [ ] **Step 2: Run them and see them fail.** Run: `pytest tools/swap_check -q`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement with the standard-library `ast` only**
- [ ] **Step 4: Run them and see them pass.** Run: `pytest tools/swap_check -q`. Expected: PASS.
- [ ] **Step 5: Commit:** `git add tools/swap_check && git commit -m "feat(swap_check): find new or changed tests and tamper flags"`

---

### Task 3: Run pytest three ways, decide the verdict, prove it on the bug zoo

**Files:**
- Create: `tools/swap_check/run_pytest_safely.py`, `tools/swap_check/decide_verdict.py`, `tools/swap_check/check_two_trees.py`
- Create: `tools/swap_check/tests/bug_zoo/<case>/base/…` and `…/head/…` for the 7 cases below
- Test: `tools/swap_check/tests/test_decide_verdict.py`, `tools/swap_check/tests/test_bug_zoo.py`, `tools/swap_check/tests/test_run_pytest_safely.py`

**Interfaces:**
- `TestResult = Literal["passed", "failed", "crashed", "skipped"]`
- `@dataclass class RunResult: outcomes: dict[str, TestResult]; timed_out: bool; collection_error: bool; log_tail: str`. Keys are test IDs like in Task 2: parametrized cases fold to their function, and the worst result wins in the order crashed > failed > skipped > passed.
- `run_pytest_safely(tree: Path, test_files: list[str], python: str, timeout_s: int) -> RunResult`: runs `python -m pytest -p no:cacheprovider -q --junitxml=<tmp> <files>` with `cwd=tree`. It starts a new process group and kills the **whole group** at the timeout. The junit XML is read with `xml.etree`. A `<failure>`/`<error>` whose `type` or message names a crash type becomes `crashed`; collection or setup errors set `collection_error` and make those tests `crashed`.
- `Verdict` literal with the 7 names. `@dataclass class Evidence: install_ok: bool; changes: TestChanges; tamper_flags: list[str]; new_on_new: list[RunResult]; new_on_old: RunResult | None; old_on_new: RunResult | None; could_not_run_reason: str | None`
- `@dataclass class Decision: verdict: Verdict; notes: list[str]; reason: str`. `reason` is chosen from `REASON_TEMPLATES: dict[str, str]` only. That's a fixed set of plain sentences with no repo details, for example `"The new tests passed on the old, broken code too."`
- `decide_verdict(e: Evidence) -> Decision`: apply the precedence from Global Constraints, with every other verdict that applied listed in `notes`. The rules:
  - COULD NOT RUN: install failed, or timed out, or the two `new_on_new` runs differ (reason "tests are flaky"), or any new/changed test isn't `passed` on new code
  - TAMPERED: any flag
  - REGRESSION: any test in `old_on_new` is not passed or skipped
  - NO TESTS: `new_or_changed` is empty
  - PROVEN: at least one new/changed test is `failed` in `new_on_old`
  - ONLY CRASHES: there are none failed, but at least one crashed
  - NOT PROVEN: otherwise
- `check_two_trees(base_tree: Path, head_tree: Path, python_for_base: str, python_for_head: str, timeout_s: int, install_ok: bool = True) -> tuple[Decision, Evidence]`:
  - finds test files changed between the trees
  - builds two temp copies: **old code + new test files**, and **new code + old versions of the changed test files that existed in base**
  - runs new tests on new code twice, new tests on old code once, old tests on new code once
  - computes tamper flags
  - returns the decision. One shared deadline of `timeout_s` covers all runs.

**Bug zoo:** 7 tiny projects. Each is a one-module package (`calc.py`) plus `tests/test_calc.py`, in `base/` and `head/`. The expected verdict is the folder name.

| Folder | What the head change does |
|---|---|
| `proven` | fixes `add` and adds a test that asserts the right answer (fails on base with an assert) |
| `not_proven` | fixes `add`, but the new test only checks the type of the result |
| `only_crashes` | adds a new function and a test that imports it (base raises ImportError) |
| `tampered` | fixes nothing, and adds `@pytest.mark.skip` to the failing test |
| `regression` | changes `add` and breaks an old test |
| `no_tests` | fixes `add`, with no test change |
| `hangs` | the new test calls `time.sleep(3600)`. Run with `timeout_s=5`, expect `COULD NOT RUN` with the "timed out" reason |

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("case,expected", [("proven","PROVEN"),("not_proven","NOT PROVEN"),("only_crashes","ONLY CRASHES"),
    ("tampered","TAMPERED"),("regression","REGRESSION"),("no_tests","NO TESTS"),("hangs","COULD NOT RUN")])
def test_bug_zoo_gets_the_right_verdict(case, expected):
    decision, _ = check_two_trees(ZOO/case/"base", ZOO/case/"head", sys.executable, sys.executable, timeout_s=5 if case=="hangs" else 60)
    assert decision.verdict == expected

def test_precedence_tampered_beats_not_proven(): ...      # Evidence with both -> TAMPERED, notes include "NOT PROVEN"
def test_flaky_new_tests_mean_could_not_run(): ...        # two new_on_new RunResults that differ -> COULD NOT RUN, reason mentions "flaky"
def test_new_tests_failing_on_new_code_mean_could_not_run(): ...
def test_reason_is_always_a_template(): ...               # every Decision.reason in REASON_TEMPLATES.values()
def test_timeout_kills_child_processes(tmp_path): ...     # test spawns a sleeping child; after run, child pid no longer alive
```

- [ ] **Step 2: Run them and see them fail.** Run: `pytest tools/swap_check -q`. Expected: the new tests FAIL.
- [ ] **Step 3: Implement the interfaces, and write the 7 zoo projects**

Use `os.setsid`/`os.killpg` on POSIX and `CREATE_NEW_PROCESS_GROUP` plus `taskkill /T /F` on Windows, so the local run works on Yusuf's PC.

- [ ] **Step 4: Run and see them pass.** Run: `pytest tools/swap_check -q`. Expected: PASS, including all 7 zoo cases.
- [ ] **Step 5: Commit:** `git add tools/swap_check && git commit -m "feat(swap_check): run tests three ways, decide verdicts, bug zoo of 7 cases"`

---

### Task 4: Real repos: install, git layer, one-command CLI

**Files:**
- Create: `tools/swap_check/install_project.py`, `tools/swap_check/check_git_pr.py`
- Test: `tools/swap_check/tests/test_check_git_pr.py`

**Interfaces:**
- `@dataclass class InstallResult: ok: bool; python: str; log_tail: str`
- `install_project(tree: Path, venv_dir: Path, timeout_s: int) -> InstallResult`:
  - creates a venv and installs `pytest`
  - tries these in order and stops at the first success: `-e .[test]`, `-e .[tests]`, `-e .[dev]`, `-e .`, `-r requirements-dev.txt`, `-r requirements-test.txt`, `-r requirements.txt`
  - also installs any `requirements*.txt` whose name includes "test" or "dev"
  - is `ok` if pytest imports and at least one project install step succeeded, or if the repo has no installable files at all (plain-script repo)
- `check_git_pr(repo: Path, base_sha: str, head_sha: str, timeout_minutes: int = 10) -> tuple[Decision, Evidence]`: makes two `git worktree`s, installs each into its own venv, calls `check_two_trees`, and always removes the worktrees. If install fails, it returns `COULD NOT RUN` with the "could not install" reason.
- CLI: `python -m tools.swap_check.check_git_pr --repo PATH --base SHA --head SHA [--timeout-minutes 10] [--json-out FILE]`. It prints a plain-English verdict block (verdict, reason, notes, counts) and exits 0 even when the verdict is bad. It exits 2 only on wrong arguments.

- [ ] **Step 1: Write the failing tests:** each one builds a temp git repo from a bug zoo case (commit `base/`, then commit `head/`) and calls `check_git_pr`.

```python
def test_git_pr_proven_from_zoo(tmp_path): ...            # -> PROVEN
def test_git_pr_not_proven_from_zoo(tmp_path): ...        # -> NOT PROVEN
def test_broken_setup_gives_could_not_run(tmp_path): ...  # pyproject with a dependency that cannot exist -> COULD NOT RUN, reason "could not install"
def test_worktrees_are_cleaned_up(tmp_path): ...          # `git worktree list` shows only the main tree afterwards
def test_cli_prints_verdict_and_writes_json(tmp_path): ...
```

- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run and see them pass.** Run: `pytest tools -q`. Expected: all PASS. (These tests install packages into temp venvs, so allow a few minutes. They use only zoo code.)
- [ ] **Step 5: Commit:** `git add tools/swap_check && git commit -m "feat(swap_check): install projects and check a real PR by two commits"`

---

### Task 5: Pick the candidate PRs from AIDev

**Files:**
- Create: `tools/aidev_selection/__init__.py`, `tools/aidev_selection/select_aidev_prs.py`
- Create: `tools/aidev_selection/tests/fixtures/` (tiny parquet files written by a test helper)
- Test: `tools/aidev_selection/tests/test_select_aidev_prs.py`

**First, look before you write.** Use DuckDB to read only the schema (`DESCRIBE SELECT * FROM 'hf://datasets/hao-li/AIDev@<rev>/<path>' LIMIT 0`) of the pull request, repository and commit-details tables. Find:
- the columns for repo, PR number, merged time, created time, title and agent
- the repo language
- the changed file names per PR

Pin `DATASET_REVISION` to the dataset's current commit hash. Get it from `huggingface_hub.HfApi().dataset_info("hao-li/AIDev").sha`. **If file names per PR or repo language can't be found, stop and report what you found.** Don't guess.

**Interfaces:**
- `DATASET = "hao-li/AIDev"`, `DATASET_REVISION = "<pinned sha>"`
- `@dataclass(frozen=True) class Candidate: anon_id: str; repo_full_name: str; pr_number: int; agent: str; created_at: str`
- `@dataclass class TablePaths: pull_requests: str; repositories: str; changed_files: str`, either `hf://…@rev…` paths or local fixture paths
- `select_candidates(paths: TablePaths, limit: int = 60) -> list[Candidate]`. Rules:
  - merged; created `2026-01-01` to `2026-03-31` inclusive; repo language Python
  - title matches `\b(fix|fixes|fixed|bug|bugfix)\b` case-insensitive, and **not** only `typo|docs|readme`
  - at least one changed file where `is_test_file` is true, and at least one changed `.py` file where it's false
  - ordered by `sha256(f"{repo_full_name}#{pr_number}")`, then the first `limit`
  - `anon_id` is `PR-01` … in that order
- CLI: `python -m tools.aidev_selection.select_aidev_prs --out private_pr_map.json [--limit 60]` writes the list. That file name is already gitignored by `**/private_pr_map*.json`. It prints only the count, never names.

- [ ] **Step 1: Write the failing tests** against small fixture tables shaped like the real schema you found.

```python
def test_only_merged_python_fix_prs_in_date_range_are_picked(fixtures): ...
def test_needs_both_a_test_file_and_a_code_file(fixtures): ...
def test_docs_only_title_is_skipped(fixtures): ...
def test_order_is_fixed_by_hash_and_ids_are_sequential(fixtures): ...  # run twice -> identical list; ids PR-01..PR-0N
def test_cli_prints_count_not_names(fixtures, capsys): ...
```

- [ ] **Step 2: See them fail.** Step 3: implement with `duckdb`. Step 4: see them pass.
- [ ] **Step 5: Smoke run on the real dataset** (read-only, **no code runs**): `python -m tools.aidev_selection.select_aidev_prs --out private_pr_map.json`. Expected: `Picked 60 candidate PRs.` (If fewer than 60 exist, it prints the real count. Report it.) Don't commit the file.
- [ ] **Step 6: Commit:** `git add tools/aidev_selection pyproject.toml && git commit -m "feat: pick AI bug-fix PRs from AIDev in a fixed, repeatable order"`

---

### Task 6: Run the sample in GitHub Actions and build anonymous results

**Files:**
- Create: `tools/swap_check/run_case_01_sample.py`, `tools/swap_check/build_case_01_summary.py`, `tools/swap_check/guard_against_identifiers.py`
- Create: `.github/workflows/run_case_01_swap_check.yml`
- Test: `tools/swap_check/tests/test_guard_against_identifiers.py`, `tools/swap_check/tests/test_build_case_01_summary.py`

**Interfaces:**
- `find_identifiers(text: str, candidate: Candidate, extra: list[str]) -> list[str]`: returns any hit of the repo name, the owner, `#<pr_number>`, the bare PR number as a whole word, or any string in `extra` (the changed file paths and test IDs).
- `run_case_01_sample(map_file: Path, out_dir: Path, max_ran: int = 20, timeout_minutes: int = 10) -> None`:
  - for each candidate in order: get `base.sha`/`head.sha` from `GET /repos/{repo}/pulls/{n}`, using `GITHUB_TOKEN` read-only
  - shallow-fetch both commits into a temp clone, then `check_git_pr`
  - write `out_dir/raw/PR-XX.json` with only: `anon_id, agent, verdict, notes, reason, counts{new_or_changed_tests, failed_on_old, crashed_on_old}, tamper_codes, seconds`
  - stops when `max_ran` candidates have a verdict other than COULD NOT RUN; the rest get `{"anon_id": ..., "status": "not tried"}`
  - before writing each file, runs `find_identifiers` on its JSON text and **raises** if anything is found
  - catches every per-PR error as COULD NOT RUN, so one bad repo never stops the run
  - stops trying new candidates once 300 minutes have passed in total. Every candidate left over is marked "not tried", so the job always finishes inside its limit.
  - **gives the repo's code a clean environment:** every `pip` and `pytest` subprocess gets an env with `GITHUB_TOKEN` and every `GITHUB_*`, `ACTIONS_*` and `RUNNER_*` variable removed. Only the API lookup step sees the token. (This needs a matching `env=` parameter in `install_project` and `run_pytest_safely`. Add it, with a test that a subprocess can't see `GITHUB_TOKEN`.)
- `build_case_01_summary(raw_dir: Path, run_date: date, settings: dict[str, str]) -> CaseSummary`:
  - `status: "live"`, `version: "v1"`
  - `headline.value = f"{proven} of {ran}"`, `headline.label = "real AI bug fixes had tests that proved the fix"`
  - `run.command = "GitHub Actions: Run Case 01 swap check"`, `run.settings` holding `dataset_revision`, `candidates`, `max_ran` and `timeout_minutes`
  - `bars`: one per verdict that occurred, in precedence order reversed (PROVEN first)
  - `tables[0]`: `"How the sample was picked"`, with columns `["Step", "PRs"]` and rows Picked, Tried, Ran and Could not run
  - `tables[1]`: `"Verdicts by AI agent"`, with columns `["Agent", "Ran", "Proven"]`
  - writes `cases/01-green-checks-prove-nothing/results/summary.json` (validated with `load_summary`)
- **Workflow `run_case_01_swap_check.yml`**, triggered only by `workflow_dispatch` with inputs `max_ran` (default 20) and `timeout_minutes` (default 10):
  - Job `run`: `permissions: contents: read`, `timeout-minutes: 330`, Python 3.12, `actions/checkout` with `persist-credentials: false`.
    1. Install the tools.
    2. Select into `private_pr_map.json`.
    3. Run the sample, with env `GITHUB_TOKEN: ${{ github.token }}` used for read-only API calls only.
    4. Build the summary and run `validate_all`.
    5. Upload artifact `case-01-results` with **only** `cases/01-green-checks-prove-nothing/results/`.
    6. **Never upload the map.**
  - Job `open_results_pr`: `needs: run`, `permissions: contents: write, pull-requests: write`.
    1. Check out the repo, download the artifact into place.
    2. Run `python -m tools.lab_common.check_repo_text --require-words` with `FORBIDDEN_WORDS` from secrets.
    3. Commit to branch `results/case-01-run-${{ github.run_id }}`.
    4. Run `gh pr create --title "Case 01 results, run ${{ github.run_id }}" --body "<funnel numbers and verdict counts>"`.

  No untrusted code runs in this job.

- [ ] **Step 1: Write the failing tests**

```python
def test_repo_name_in_text_is_found(): ...
def test_pr_number_as_whole_word_is_found_but_not_inside_other_numbers(): ...
def test_file_path_from_extra_is_found(): ...
def test_sample_refuses_to_write_a_leaky_result(tmp_path, monkeypatch): ...  # fake check returns reason containing repo name -> raises
def test_summary_from_raw_files(tmp_path): ...  # 3 PROVEN, 5 NOT PROVEN, 2 COULD NOT RUN -> headline "3 of 8", funnel rows right, load_summary ok
def test_summary_is_never_live_when_nothing_ran(tmp_path): ...  # all COULD NOT RUN -> status "in-progress", headline value None
```

- [ ] **Step 2: See them fail.** Step 3: implement. Step 4: see them pass (`pytest tools -q`), and check that the workflow YAML parses.
- [ ] **Step 5: Commit:** `git add tools .github && git commit -m "feat: run the Case 01 sample safely in GitHub Actions with anonymous results"`

**Then STOP and tell Yusuf:** "Phase 1 Part A is ready on branch phase-01-case-1a." List every commit, the tests that passed, and the real candidate count from Task 5 Step 5.

---

### Task 7 (Part B, only after the results PR is merged into `main`): write the Case 1 page

**Files:**
- Modify: `cases/01-green-checks-prove-nothing/case_page.md`

**Content rules:** keep the six sections and the results marker. Base it only on `results/summary.json` and `results/raw/`, and quote no code. Write in plain English, short sentences.
- **My fix:** what the swap check does, in 3 steps, plus the tamper check, in about 6 lines
- **Proof it works:**
  - one line: "First I checked the checker." The bug zoo has 7 known cases, and all 7 are right in CI.
  - then the marker, so the charts and tables appear there
  - then 2 or 3 examples written as patterns, with their `PR-XX` ID and the reason, for example "PR-07: the new test only checked the type of the result"
- **Use it yourself:** the one-command CLI from Task 4, with copy-paste setup. The GitHub Action is coming in the next slice.
- **Limits:**
  - Python and pytest only
  - only PRs whose tests run with a simple install
  - PROVEN means the tests see the bug, not that the fix is complete
  - 20 PRs is a small sample
  - early-2026 data from the AIDev dataset (CC BY 4.0, with a link)
- **Sources:** keep the existing ones, and add the AIDev dataset link `https://huggingface.co/datasets/hao-li/AIDev`.

- [ ] **Step 1:** Write the page.
- [ ] **Step 2:** Run all checks (`pytest tools -q`, `check_repo_text --require-words` with a dummy word, `npm run build && npm test`).
- [ ] **Step 3:** Commit on a new branch `phase-01-case-1a-page`: `git commit -m "docs(case-01): write the case page from the first real results"`, then stop and tell Yusuf.

---

## Your manual steps (Yusuf)

1. **Step 1 of 9:** In `D:\My-Projects\pain-to-proof`, run `git checkout main` and then `git pull`. Put the updated design doc in `docs/superpowers/specs/` (replacing the old one) and this plan in `docs/superpowers/plans/`. **Send me:** "ready".
2. **Step 2 of 9:** Give Claude Code: "Follow docs/superpowers/plans/2026-12-20-pain-to-proof-phase-01-case-1a.md, Tasks 1 to 6 only, on branch phase-01-case-1a. Never commit to main, never push, never run the workflow, and never run real AIDev repo code on this PC. Stop after Task 6 and list every commit." **Send me:** its final message.
3. **Step 3 of 9:** Run `git push -u origin phase-01-case-1a`. **Send me:** "pushed". I review every commit.
4. **Step 4 of 9:** After my OK, open a PR to `main`, wait for green, and merge (create a merge commit). **Send me:** "merged".
5. **Step 5 of 9:** Go to **Settings → Actions → General → Workflow permissions** and tick **"Allow GitHub Actions to create and approve pull requests"**, then Save. **Send me:** "PR permission on".
6. **Step 6 of 9:** Go to **Actions → Run Case 01 swap check → Run workflow** (keep the defaults) and click **Run**. It can take 1 to 4 hours. **Send me:** the run link.
7. **Step 7 of 9:** When it finishes, a new PR named "Case 01 results, run …" appears. **Don't merge it yet.** **Send me:** its link, and I'll review the numbers and check nothing identifies anyone.
8. **Step 8 of 9:** After my OK, merge it. Then give Claude Code: "Do Task 7 of the Phase 1 plan." Push its branch, I review it, and you open a PR and merge it. **Send me:** "page merged".
9. **Step 9 of 9:** Open the Case 1 page on your phone. **Send me:** a screenshot. Then I draft two LinkedIn posts for you to publish yourself: the launch post, and the Case 1 results post.

# Pain to Proof: Phase 1 fix (Case 01 checker too harsh on real data) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. If those skills aren't installed, follow the tasks in order and keep every step's test-first order.

**Goal:** Fix the two verdict rules that the first real run (Actions run 51142003663, "0 of 20") showed to be too harsh, prove the fixes on new bug zoo cases, and keep the first run's anonymous results so the case page can show before vs after.

**Architecture:** Same `swap_check` package. One new pytest run is added (old unchanged tests on the old code), and REGRESSION is decided from a before/after pair. The tamper flags are split into strong ones, which decide the verdict, and weak ones, which are only shown as notes. The raw record and the summary gain fields for the weak notes and the before/after table.

**Tech Stack:** unchanged (Python 3.11+, pytest, GitHub Actions).

**Spec:** `docs/superpowers/specs/2026-12-19-pain-to-proof-design.md` (the REGRESSION and TAMPERED rules were updated 2026-12-25)

## Global Constraints

- Branch `phase-01-case-1a` (the same Phase 1 branch, brought up to date with `main` first). Commit after every task. **Never commit to `main`, never push, never change GitHub settings, never run the workflow.**
- **Never run real AIDev repo code on this PC.** Only the bug zoo and the tiny repos the tests make.
- No repo names, PR numbers, paths, test names or code from real PRs in any committed file. Anonymous IDs only.
- Verdict names and precedence are unchanged: `COULD NOT RUN` > `TAMPERED` > `REGRESSION` > `NO TESTS` > `NOT PROVEN` > `ONLY CRASHES` > `PROVEN`.
- Strong tamper codes, exactly: `ADDED_SKIP`, `ALWAYS_TRUE_ASSERT`, `REMOVED_FAILING_TEST`. Weak codes, exactly: `REMOVED_TEST`, `FEWER_ASSERTS`, `ADDED_SKIPIF`.
- Plain English in every reason and label. No employer names. For check commands, use any word that is not in the repo.

## Review Focus

1. **A corrected test:** the PR fixes the code and updates an old test's expected value. Must be PROVEN (when the updated test fails on the old code), never REGRESSION. *(Zoo, Task 2)*
2. **An old test that already failed before the PR** (for example, it needs the internet). Must not count as REGRESSION. *(Zoo, Task 2)*
3. **A renamed test:** must not count as TAMPERED, and the verdict comes from the other rules. *(Zoo, Task 3)*
4. **A platform `skipif`:** must not count as TAMPERED, and shows the `ADDED_SKIPIF` note. *(Zoo, Task 3)*
5. **The first run's data kept as it was:** the copied files must stay byte-for-byte identical to the results branch, so the before/after numbers are honest. *(Check in Task 1)*

---

## Before you start (Claude Code)

```bash
git checkout main && git pull
git checkout phase-01-case-1a
git merge --ff-only main
```

The merge should fast-forward to the Phase 1 merge commit with no file changes. If it doesn't fast-forward, stop and tell Yusuf.

Yusuf gives you two files. Replace the design doc, and add this plan to `docs/superpowers/plans/`. Then: `git add docs/ && git commit -m "docs: Phase 1 checker-fix plan and tightened verdict rules"`.

---

### Task 1: Keep the first run's anonymous results

**Files:**
- Create: `cases/01-green-checks-prove-nothing/results/first_run/` (copied files)
- Test: `tools/swap_check/tests/test_first_run_kept.py`

- [ ] **Step 1:** `git fetch origin results/case-01-run-51142003663`
- [ ] **Step 2:** Copy that branch's `cases/01-green-checks-prove-nothing/results/raw/` to `…/results/first_run/raw/`, and its `results/summary.json` to `…/results/first_run/summary.json`. Use `git show` or `git restore --source`, so the bytes stay identical. Do **not** bring that summary in as the live `results/summary.json`.
- [ ] **Step 3: Write the test:** `test_first_run_has_26_tried_and_20_ran()`. It loads the first-run files: exactly 60 raw files, 26 of them with a verdict, 20 with a verdict other than COULD NOT RUN, and the headline `"0 of 20"`. It also checks that no raw file contains the keys `repo`, `pr_number` or `path`.
- [ ] **Step 4:** Run `pytest tools/swap_check/tests/test_first_run_kept.py -v`. Expected: PASS. Run `python -m tools.lab_common.validate_all_summaries cases`. Expected: valid. (The validator only reads `results/summary.json`.)
- [ ] **Step 5:** `git add cases && git commit -m "results(case-01): keep the first run as the before picture"`

### Task 2: REGRESSION needs a before/after pair, and excludes tests the PR changed

**Files:**
- Modify: `tools/swap_check/check_two_trees.py`, `tools/swap_check/decide_verdict.py`
- Create zoo cases: `tools/swap_check/tests/bug_zoo/corrected_test/`, `…/already_failing_old_test/`
- Test: `tools/swap_check/tests/test_decide_verdict.py`, `tools/swap_check/tests/test_bug_zoo.py`

**Interfaces:**
- `Evidence` gains `old_on_old: RunResult | None`. `check_two_trees` adds one run: the base versions of the changed test files, on the **old** code, with the base install. It counts against the same shared deadline.
- New rule in `decide_verdict`: REGRESSION applies when there's a test ID **not** in `changes.new_or_changed` and **not** in `changes.removed`, whose result in `old_on_old` is `passed` and whose result in `old_on_new` is `failed` or `crashed`. Everything else in `old_on_new` is ignored for REGRESSION.
- Zoo `corrected_test`: base `add` is wrong, and an old test `test_add_two` asserts the wrong value. Head fixes `add` and corrects that test's expected value. Expected verdict: `PROVEN`.
- Zoo `already_failing_old_test`: an unchanged old test `test_needs_network` fails in both base and head (it raises `OSError` on purpose). Head fixes `add` and adds a real proving test. Expected verdict: `PROVEN`.
- The existing `regression` zoo case must still give `REGRESSION`.

- [ ] **Step 1:** Add the two zoo cases to the parametrize list, plus unit tests `test_changed_test_failing_on_new_code_is_not_regression()` and `test_old_test_failing_before_and_after_is_not_regression()`, both built directly from `Evidence`.
- [ ] **Step 2:** Run them and see them fail. Step 3: implement. Step 4: run all of `tools/swap_check` and see it pass, including all earlier zoo cases.
- [ ] **Step 5:** `git commit -am "fix(swap_check): regression only for unchanged tests that passed before and fail after"` (`git add` the new zoo folders first)

### Task 3: TAMPERED only on strong signals, weak ones become notes

**Files:**
- Modify: `tools/swap_check/find_tamper_flags.py`, `tools/swap_check/decide_verdict.py`, `tools/swap_check/check_two_trees.py`
- Create zoo cases: `…/bug_zoo/renamed_test/`, `…/platform_skipif/`, `…/deleted_failing_test/`
- Test: `tools/swap_check/tests/test_find_tamper_flags.py`, `test_decide_verdict.py`, `test_bug_zoo.py`

**Interfaces:**
- `STRONG_TAMPER_CODES = ("ADDED_SKIP", "ALWAYS_TRUE_ASSERT", "REMOVED_FAILING_TEST")`, `WEAK_TAMPER_CODES = ("REMOVED_TEST", "FEWER_ASSERTS", "ADDED_SKIPIF")`
- `ADDED_SKIP` now covers only an unconditional `pytest.mark.skip`, `pytest.mark.xfail`, `unittest.skip`, or a body call to `pytest.skip(` or `pytest.xfail(`. `skipif`, `skipUnless` and `skipIf` give `ADDED_SKIPIF`.
- `REMOVED_FAILING_TEST` is decided in `check_two_trees`, not in the static check. A removed test's base version must be `failed` or `crashed` in `old_on_new`, **and** the count of tests in that file must have gone down. Otherwise, a removed test gives `REMOVED_TEST`.
- `Evidence.tamper_flags` holds strong codes only. A new field `Evidence.weak_signals: list[str]` holds weak codes. TAMPERED is decided from `tamper_flags` only.
- New reason template for weak signals, shown as an extra line rather than a verdict: `"Some tests were removed, renamed or trimmed. This is shown as a note, not a verdict."`
- Zoo `renamed_test`: head renames `test_total` to `test_total_is_sum` with the same body, and fixes the code with a proving assert. Expected: `PROVEN`, with `REMOVED_TEST` in `weak_signals`.
- Zoo `platform_skipif`: head adds `@pytest.mark.skipif(sys.platform == "nonexistent", reason="x")` to an old test, and adds a proving test. Expected: `PROVEN`, with `ADDED_SKIPIF` in `weak_signals`.
- Zoo `deleted_failing_test`: head breaks `add` and deletes the old test that would catch it. Expected: `TAMPERED` with `REMOVED_FAILING_TEST`.
- The existing `tampered` zoo case (an unconditional skip) must still give `TAMPERED`.

- [ ] **Step 1:** Add the 3 zoo cases and unit tests: `test_skipif_is_weak_not_strong()`, `test_fewer_asserts_is_weak()`, `test_removed_test_that_still_passes_is_weak()`.
- [ ] **Step 2:** See them fail. Step 3: implement. Step 4: run all of `tools/swap_check` and see every zoo case pass (12 cases now).
- [ ] **Step 5:** `git commit -am "fix(swap_check): tampered only on strong signals, weak ones become notes"` (`git add` the new zoo folders first)

### Task 4: Records and summary carry the notes and the before/after table

**Files:**
- Modify: `tools/swap_check/run_case_01_sample.py`, `tools/swap_check/build_case_01_summary.py`, `.github/workflows/run_case_01_swap_check.yml`
- Test: `tools/swap_check/tests/test_build_case_01_summary.py`, `test_run_case_01_sample.py`

**Interfaces:**
- The raw record gains `"weak_signals": [...]`, which goes through the same identifier guard.
- `build_case_01_summary(raw_dir, run_date, settings, first_run_summary: Path | None = None, out_path=...)`. When `first_run_summary` is given, it adds `tables[2]`: `"First run vs fixed run"`, with columns `["Verdict", "First run", "Fixed run"]`, one row per verdict in precedence order reversed, and a last row `"Ran"`.
- It also adds `tables[3]`: `"Weak signals seen (notes, not verdicts)"`, with columns `["Note", "PRs"]`.
- The workflow's "Build the summary" step passes `--first-run-summary cases/01-green-checks-prove-nothing/results/first_run/summary.json`. The `rm -rf` cleanup must **not** delete `first_run/`.

- [ ] **Step 1:** Write the tests: `test_before_after_table_rows()` (using the real first-run file plus a fake fixed run), `test_weak_signals_table_counts()`, and `test_cleanup_step_keeps_first_run()`. The last one reads the workflow YAML and checks that the `rm -rf` line doesn't include `first_run`.
- [ ] **Step 2:** See them fail. Step 3: implement. Step 4: run everything: `pytest tools -q`, `check_repo_text --require-words` with any word that's not in the repo, `npm run build && npm test`.
- [ ] **Step 5:** `git commit -am "feat(case-01): weak-signal notes and first-run vs fixed-run table"`

**Then STOP and tell Yusuf:** "Checker fix is ready on branch phase-01-case-1a." List the commits and test counts, and the zoo results for all 12 cases.

---

## Your manual steps (Yusuf)

1. **Step 1 of 8:** On GitHub, open the PR **"Case 01 results, run 51142003663"** and click **Close pull request**, without merging. Leave the branch, because Task 1 copies from it. **Send me:** "closed".
2. **Step 2 of 8:** Locally, run `git checkout main` and `git pull`, then put the updated design doc in `docs/superpowers/specs/` and this plan in `docs/superpowers/plans/`. **Send me:** the output of `git status`.
3. **Step 3 of 8:** Give Claude Code: "Follow docs/superpowers/plans/2026-12-25-pain-to-proof-phase-01b-checker-fix.md, Tasks 1 to 4, on branch phase-01-case-1a (bring it up to date with main first, as the plan says). Never commit to main, never push, never run the workflow, never run real AIDev repo code on this PC. Stop after Task 4." **Send me:** its final message.
4. **Step 4 of 8:** `git push origin phase-01-case-1a`. **Send me:** "pushed", and I review it.
5. **Step 5 of 8:** After my OK, open a **new** PR from `phase-01-case-1a` to `main`, wait for green, merge (merge commit). **Send me:** "merged".
6. **Step 6 of 8:** Run the workflow again, the same way as before. **Send me:** the run link.
7. **Step 7 of 8:** When the new results PR appears, **don't merge it.** **Send me:** "results ready". I review the numbers.
8. **Step 8 of 8:** After my OK, merge it. Then Claude Code writes the case page (Task 7 of the Phase 1 plan, plus one short section, "My first run was too harsh", using the before/after table). Push, I review, you merge. Then I draft your LinkedIn posts.

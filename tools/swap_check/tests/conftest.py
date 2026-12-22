"""Keep the bug zoo out of this repo's own test run.

The zoo holds deliberately broken projects. They are input for the swap
check, not tests of this repo.
"""

collect_ignore_glob = ["bug_zoo/*"]

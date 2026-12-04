# Code Evaluation Report

**Task:** Return the largest number in a list of numbers.
**Function:** `find_max`
**Solution:** `examples/correct_solution.py`
**Git commit:** n/a (not a git repo)

## Summary

- **Verdict:** Pass
- **Score:** 100.0% (6/6 passed)
- **Total time:** 0.28s

## Per-Test Results

| Test | Input | Expected | Actual | Status |
|------|-------|----------|--------|--------|
| max_in_middle | `{'numbers': [3, 1, 4]}` | `4` | `4` | PASS |
| all_negative | `{'numbers': [-5, -2, -9]}` | `-2` | `-2` | PASS |
| single_element | `{'numbers': [7]}` | `7` | `7` | PASS |
| max_at_end | `{'numbers': [1, 2, 3, 4, 5]}` | `5` | `5` | PASS |
| max_at_end_big | `{'numbers': [10, 20, 30]}` | `30` | `30` | PASS |
| empty_list | `{'numbers': []}` | `None` | `None` | PASS |

## Diffs (failed tests)

_No wrong-output failures._

## Errors

_No errors._

## Static Analysis (logical-mistake checks)

_No warnings._

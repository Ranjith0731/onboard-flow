# Requirements

## Problem

New business customers arrive with messy spreadsheets, and loading them by hand is slow and error prone.

## User stories

Each story is proven by an automated test.

| # | As a | I need to | Proven by |
|---|---|---|---|
| 1 | Operator | Get a suggested column mapping | `test_suggests_the_right_columns` |
| 2 | Operator | Check the mapping before anything is loaded | `test_nothing_is_loaded_before_a_person_confirms` |
| 3 | Operator | See every bad row with all its reasons | `test_loads_good_rows_and_explains_bad_ones` |
| 4 | Operator | Load the same file again without duplicates | `test_loading_the_same_file_twice_makes_no_duplicates` |
| 5 | Operator | Finish a load after the target system was down | `test_a_failed_load_can_be_finished_later` |
| 6 | Business | Keep waiting imports through a restart | `test_waiting_import_survives_a_restart` |
| 7 | User | Change my password, which signs me out everywhere | `test_changing_a_password_ends_every_session` |
| 8 | User | Get back in after forgetting my password, with a code that works once | `test_a_reset_code_works_once_even_when_locked_out` |

## Quality needs

| Area | Requirement | Checked by |
|---|---|---|
| Security | Every protected endpoint needs sign-in and the right role | `test_auth.py` and the API tests |
| Reliability | Waiting work survives a restart | tests with a real database file |
| Maintainability | Types check and test coverage stays at 90% or more | CI |
| Portability | The whole app starts with one command | the Docker job in CI |

## Out of scope

Excel files, several target systems and very large files.

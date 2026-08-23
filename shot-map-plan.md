# Shot Map — Implementation Plan

## Overview

Add a shot map chart type to the project. For a given match, plot every shot taken by each team on a half-pitch (attacking third), with goals filled gold and all other shots hollow. The feature surfaces in two places:

1. **`shot-map.py`** — a new standalone CLI script (prompts for `competition_id`, `season_id`, team name → first home fixture → both teams' shot maps side-by-side).
2. **`dashboard.py`** — a third option alongside the existing "Individual" and "Team (jersey network)" radio buttons.

The work follows the existing layered architecture:
- Data transforms live in `passmap_logic.py` (pure, testable).
- Figure building lives in `passmap_plots.py` (uses mplsoccer, calls logic helpers).
- The dashboard wires lookup + plots together.
- The script mirrors the pattern of `passmap-with-input.py`.

---

## Sub-Tasks

---

### Sub-Task 1 — Add shot-filtering logic to `passmap_logic.py`

**Intent**
Add a single pure function that extracts shot events for a given team from a match events DataFrame. Keeping this in `passmap_logic.py` makes it testable in isolation and reusable by both the script and the plot builder, consistent with how all other data transforms are structured.

**Expected Outcomes**
- `passmap_logic.py` has a new function `shots_for_team(events, team_name)` that returns rows where `type_name == "Shot"` and `team_name == team_name`.
- The returned DataFrame preserves at minimum: `x`, `y`, `shot_outcome_name` (or equivalent outcome column), `player_name`, `minute`.
- No other files are changed in this sub-task.

**Todo List**
1. Read `passmap_logic.py` to confirm the exact column name StatsBomb uses for shot outcome (check the pattern used for `outcome_name` in passes vs shot events — likely `outcome_name` or `shot_outcome_name`).
2. Add `shots_for_team(events: pd.DataFrame, team_name: str) -> pd.DataFrame` following the same style as `passes_excluding_throw_in` and `pass_receipts_for_team`.
3. Export the function name in any `__all__` if one exists (check first).

**Relevant Context**
- Pattern to follow: `pass_receipts_for_team` (lines ~101-104, `passmap_logic.py`) — filter by `type_name` and `team_name`, return the filtered DataFrame.
- StatsBomb shot outcome column: `outcome_name` is used for passes; for shots the equivalent is `shot_outcome_name` in statsbombpy's tidy format. Confirm by checking actual column names before coding.
- No HTTP calls — function takes a DataFrame already loaded by the caller.

**Status:** `[ ] pending`

---

### Sub-Task 2 — Add unit tests for `shots_for_team`

**Intent**
Cover the new logic function with tests that follow the same patterns already used in `tests/test_passmap_logic.py`: construct a small DataFrame inline, call the function, assert on the result.

**Expected Outcomes**
- `tests/test_passmap_logic.py` has new test(s) for `shots_for_team`.
- Tests cover: correct team is returned, wrong team is excluded, non-Shot event types are excluded, goal rows are present in output when outcome matches goal label.
- `pytest` passes with no new failures.

**Todo List**
1. Read `tests/test_passmap_logic.py` to identify where to insert new tests (append at the bottom, follow existing style).
2. Construct a minimal events DataFrame with mixed `type_name` values and mixed `team_name` values and mixed `outcome_name` / `shot_outcome_name` values.
3. Assert that `shots_for_team` returns only the expected rows.
4. Run `pytest` to confirm passing.

**Relevant Context**
- Existing test pattern: `pd.DataFrame({...})` constructed inline, no fixtures needed for simple filter tests.
- File: `tests/test_passmap_logic.py`.
- After Sub-Task 1 is complete, the exact column name will be known — use that in the test DataFrame.

**Status:** `[ ] pending`

---

### Sub-Task 3 — Add `plot_shot_map` figure builder to `passmap_plots.py`

**Intent**
Build the matplotlib figure: a single figure with two half-pitches side-by-side (one per team), each showing every shot with goals filled gold and all other shots as hollow circles. This follows the same pattern as `plot_individual_pass_map` and `plot_network_pass_map`.

**Expected Outcomes**
- `passmap_plots.py` has a new function `plot_shot_map(home_team, away_team, events, match_label)` that returns a `plt.Figure`.
- Goals are rendered as filled gold markers; all other shots as hollow markers (same colour, unfilled).
- Each half-pitch is oriented so shots always attack toward the same end (use mplsoccer's `half=True` and `pad_bottom` or `view` to zoom attacking third).
- Figure has a title and per-panel team labels.
- No `plt.show()` inside the function (caller decides).

**Todo List**
1. Read `passmap_plots.py` fully to understand helper reuse (`_scada_font`, `_sb_logo`) and figure construction conventions.
2. Determine the correct mplsoccer `Pitch` arguments for a half-pitch view (check mplsoccer docs pattern used elsewhere in the file, or use `VerticalPitch` with `half=True`).
3. Call `shots_for_team` (from `passmap_logic`) for each team to get their shot rows.
4. Separate goal rows (`outcome == "Goal"`) from non-goal rows.
5. Plot non-goal shots as hollow scatter; goal shots as filled gold scatter.
6. Add team name labels and a legend entry for goal vs non-goal.
7. Add StatsBomb logo (reuse `_sb_logo()`).
8. Return the figure.

**Relevant Context**
- Helper functions: `_scada_font()` (line 38), `_sb_logo()` (line 47) in `passmap_plots.py`.
- Existing figure builders return `plt.Figure`; same convention here.
- mplsoccer `VerticalPitch(half=True)` orients the pitch so the goal is always at top — suitable for shot maps. Confirm this is already in use or available in the installed version.
- Shot outcome column name established in Sub-Task 1.

**Status:** `[ ] pending`

---

### Sub-Task 4 — Add `shot-map.py` standalone script

**Intent**
Create a CLI script that mirrors the structure of `passmap-with-input.py`: prompt for inputs, fetch data, call the plot function, show the figure. This gives users a script-level entry point without the dashboard.

**Expected Outcomes**
- New file `shot-map.py` at repo root.
- Prompts user for `competition_id`, `season_id`, and `team_name`.
- Fetches matches, finds the first home fixture for that team.
- Loads events via `Sbopen`.
- Calls `plot_shot_map(home_team, away_team, events, match_label)` from `passmap_plots`.
- Calls `plt.show()` to display.
- Script structure and import style matches `passmap-with-input.py`.

**Todo List**
1. Read `passmap-with-input.py` to confirm the exact import and data-fetch pattern to mirror.
2. Create `shot-map.py` with: imports, `input()` prompts, `sb.matches()` fetch, first-home-fixture selection, `Sbopen().event()` call, `plot_shot_map()` call, `plt.show()`.
3. Do not hard-code any match — keep it fully driven by user input.

**Relevant Context**
- Pattern: `passmap-with-input.py` (lines 1-121).
- Data fetch: `Sbopen().event(match_id)` returns `(events, _related, _freeze, _tactics)` — use index 0 for events (confirm tuple shape from existing scripts).
- `passmap_lookup` is not required for the script (numeric IDs are entered directly, like `passmap-with-input.py`).

**Status:** `[ ] pending`

---

### Sub-Task 5 — Wire shot map into `dashboard.py`

**Intent**
Add "Shot map" as a third radio option in the Streamlit sidebar alongside the existing two map types. When selected, call `plot_shot_map` and render the figure. No changes to the sidebar's competition/season/team/match selectors — they are already generic.

**Expected Outcomes**
- `dashboard.py` sidebar radio has three options: `"Individual (multi-panel)"`, `"Team (jersey network)"`, `"Shot map"`.
- Selecting "Shot map" → `plot_shot_map` is called with the selected match's home team, away team, events, and match label → figure rendered via `st.pyplot()`.
- Existing "Individual" and "Team" paths are unchanged.
- The PNG download button works for the shot map figure too (no extra work needed if existing buffer logic is reused).

**Todo List**
1. Read `dashboard.py` (lines 101-157) to confirm the exact radio options list and the conditional figure-rendering block.
2. Add `"Shot map"` to the radio `options` list.
3. Add an `elif map_type.startswith("Shot")` branch that calls `plot_shot_map(home_team, away_team, events, match_label)`.
4. Import `plot_shot_map` from `passmap_plots` at the top of `dashboard.py`.
5. Confirm `home_team`, `away_team`, and `match_label` are all available in scope at the rendering point (read the variable names from the existing code).

**Relevant Context**
- Radio options: `dashboard.py` lines 101-108.
- Conditional render block: `dashboard.py` lines 134-139.
- `opponent_for_team_in_match` is already called (line 98) — `away_team` / opponent is already in scope as `opponent`.
- `match_label` may need to be derived from `format_match_label(match_row)` — check what label variable is available.

**Status:** `[ ] pending`

---

### Sub-Task 6 — Update README

**Intent**
Document the new shot map feature in the same style as the existing "Individual" and "Team jersey network" sections so the README stays the source of truth.

**Expected Outcomes**
- README has a new "Shot map" section under Visualizations describing: what it shows, how to run the script, example prompts.
- The file table is updated with a row for `shot-map.py`.
- No other sections are changed.

**Todo List**
1. Read `README.md` to find the correct insertion points (after the "Tournament batch" section, before "Web dashboard").
2. Add a "Shot map" subsection describing the chart and `shot-map.py` usage (mirror the style of the existing subsections).
3. Add `shot-map.py` to the path/purpose table.

**Relevant Context**
- README structure: `README.md` lines 1-131.
- Style: each visualization section has a short description, example match, "How to reproduce" steps.

**Status:** `[ ] pending`

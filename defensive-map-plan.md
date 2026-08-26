# Defensive Action Map — Implementation Plan

## Overview

Add a defensive action map chart type. For a given match, plot every defensive
action taken by each team on a single pitch — pressures, duels, interceptions,
blocks, and clearances — each rendered as a distinct marker shape/colour. Both
teams appear as separate figures side-by-side.

The feature surfaces in two places:
1. **`defensive-map.py`** — standalone CLI script (prompts for competition_id,
   season_id, team name → pick any match → both teams' defensive maps).
2. **`dashboard.py`** — fourth radio option alongside the three existing types.

Architecture follows the established layered pattern: pure transforms in
`passmap_logic.py`, figure builder in `passmap_plots.py`, dashboard wiring in
`dashboard.py`, tests in `tests/test_passmap_logic.py`.

---

## Confirmed event data (match_id=3795220)

Relevant `type_name` values and key columns confirmed via Sbopen:

| Event type | Key columns available |
|---|---|
| `"Pressure"` | `x`, `y`, `team_name`, `player_name`, `minute` |
| `"Duel"` | `x`, `y`, `team_name`, `player_name`, `minute`, `sub_type_name`, `outcome_name` |
| `"Interception"` | `x`, `y`, `team_name`, `player_name`, `minute`, `outcome_name` |
| `"Block"` | `x`, `y`, `team_name`, `player_name`, `minute` |
| `"Clearance"` | `x`, `y`, `team_name`, `player_name`, `minute`, `body_part_name` |

All five event types carry `x`, `y`, `team_name`, `player_name`, and `minute` —
the minimum needed for a location scatter plot.

---

## Sub-Tasks

---

### Sub-Task 1 — Add defensive-action filter to `passmap_logic.py`

**Intent**
Add a single pure function `defensive_actions_for_team(events, team_name)` that
returns all rows belonging to the five defensive event types for one team.
Keeping it pure and in `passmap_logic.py` follows the same pattern as
`shots_for_team` and `pass_receipts_for_team`.

**Expected Outcomes**
- `passmap_logic.py` has `defensive_actions_for_team(events, team_name) -> pd.DataFrame`.
- Returned DataFrame contains rows where `type_name` is one of: `"Pressure"`,
  `"Duel"`, `"Interception"`, `"Block"`, `"Clearance"` and `team_name` matches.
- `type_name` column is preserved so the plot builder can colour by action type.
- No other files changed in this sub-task.

**Todo List**
1. Read `passmap_logic.py` to confirm placement (append after `shots_for_team`).
2. Define `DEFENSIVE_ACTION_TYPES` tuple constant (mirrors `SET_PIECE_TYPES` pattern).
3. Implement `defensive_actions_for_team` filtering on `type_name.isin(DEFENSIVE_ACTION_TYPES)` and `team_name`.
4. No `__all__` exists — no export list to update.

**Relevant Context**
- Pattern: `shots_for_team` (lines 99–108, `passmap_logic.py`).
- Confirmed `type_name` values: `"Pressure"`, `"Duel"`, `"Interception"`, `"Block"`, `"Clearance"`.
- All five types share `x`, `y`, `team_name`, `player_name`, `minute` columns.

**Status:** `[ ] pending`

---

### Sub-Task 2 — Add unit tests for `defensive_actions_for_team`

**Intent**
Cover the new function with inline DataFrame tests following the existing pattern
in `tests/test_passmap_logic.py`.

**Expected Outcomes**
- 3 new tests appended to `tests/test_passmap_logic.py`:
  - Correct team's defensive events returned, other team excluded.
  - Non-defensive event types excluded (e.g. `"Pass"` rows dropped).
  - All five defensive `type_name` values are retained.
- `pytest` passes with no new failures.

**Todo List**
1. Construct a minimal events DataFrame with mixed `type_name` and `team_name` values covering all five action types plus one non-defensive type.
2. Assert length, team filter, and that all five `type_name` values survive.
3. Run `pytest`.

**Relevant Context**
- Import pattern: `tests/test_passmap_logic.py` lines 4–19 — add `defensive_actions_for_team` to the import list.
- DataFrame construction: `pd.DataFrame({...})` with `pd.NA` for missing values.

**Status:** `[ ] pending`

---

### Sub-Task 3 — Add `plot_defensive_map` to `passmap_plots.py`

**Intent**
Build the matplotlib figure: side-by-side full pitches (one per team), each
plotting the five action types as differently coloured/shaped scatter markers
with a legend. Returns `plt.Figure`; no `plt.show()` inside.

**Expected Outcomes**
- `passmap_plots.py` has `plot_defensive_map(home_team, away_team, events, match_label) -> plt.Figure`.
- Each of the five action types has a distinct colour; marker shape may be uniform (circles) — colour alone is sufficient to distinguish.
- A per-panel legend labels each action type.
- Shot count-style subtitle under each panel (e.g. "12 pressures · 3 interceptions · …").
- StatsBomb logo via `_sb_logo()`. Font via `_scada_font()`.
- Dark background (`#1a2634`) consistent with `plot_shot_map`.

**Todo List**
1. Read `passmap_plots.py` to confirm placement (append after `plot_shot_map`).
2. Define a `_DEFENSIVE_COLOURS` dict mapping each `type_name` to a hex colour.
3. Use `plt.subplots(1, 2, figsize=(14, 8))` with `Pitch` (full pitch, dark colours).
4. For each team panel, call `defensive_actions_for_team`, then iterate over the five types plotting each subset.
5. Build legend from the colour dict.
6. Add subtitle with per-type counts.
7. Add `fig.suptitle(match_label)` and StatsBomb logo.
8. Return figure.

**Relevant Context**
- Helpers: `_scada_font()` (line 38), `_sb_logo()` (line 47), `add_image` import already present.
- `Pitch` already imported at top-level; use `Pitch(pitch_color="#1a2634", line_color="#c7d5cc")`.
- `defensive_actions_for_team` established in Sub-Task 1.

**Status:** `[ ] pending`

---

### Sub-Task 4 — Add `defensive-map.py` standalone script

**Intent**
CLI script mirroring `shot-map.py`: prompts for inputs, fetches matches, lets
user pick one, renders both teams' defensive maps.

**Expected Outcomes**
- New file `defensive-map.py` at repo root.
- Prompts for `competition_id`, `season_id`, team name.
- Lists all matches for that team (home and away) and prompts for a number.
- Loads events via `Sbopen`, calls `plot_defensive_map`, calls `plt.show()`.

**Todo List**
1. Copy structure of `shot-map.py` — same import pattern, same match-listing loop.
2. Replace `plot_shot_map` call with `plot_defensive_map(home_team, away_team, events, match_label)`.
3. No `passmap_logic` imports needed directly in the script (plot function handles it).

**Relevant Context**
- Pattern: `shot-map.py` lines 1–47.
- `matches_for_team` from `passmap_lookup` gives the labelled match list.

**Status:** `[ ] pending`

---

### Sub-Task 5 — Wire into `dashboard.py`

**Intent**
Add "Defensive action map" as a fourth radio option. Follows the same pattern
as the Shot map addition.

**Expected Outcomes**
- Radio has four options: Individual, Team (jersey network), Shot map, Defensive action map.
- `elif map_type.startswith("Defensive")` branch calls `plot_defensive_map`.
- `plot_defensive_map` imported at top of `dashboard.py`.
- Info text block updated with a description of the defensive map.

**Todo List**
1. Add `plot_defensive_map` to the `from passmap_plots import …` line.
2. Add `"Defensive action map"` to the radio `options` list and extend the `help` string.
3. Add `elif map_type.startswith("Defensive")` branch in the rendering block.
4. Add description bullet to the pre-generate info markdown block.

**Relevant Context**
- Radio options: `dashboard.py` lines 101–109. Variables in scope: `match_row`, `selected_label`, `home_team`/`away_team` read from `match_row` (same as shot map branch).

**Status:** `[ ] pending`

---

### Sub-Task 6 — Update README

**Intent**
Document the defensive action map in the same style as the shot map section.

**Expected Outcomes**
- New "Defensive action map" section under Visualizations.
- `defensive-map.py` row added to the file/purpose table.

**Todo List**
1. Insert new section after "Shot map" and before "Tournament batch".
2. Add table row for `defensive-map.py`.

**Relevant Context**
- README style: `README.md` shot map section (lines 71–103) as template.

**Status:** `[ ] pending`

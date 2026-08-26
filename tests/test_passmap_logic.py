import pandas as pd
import pytest

from passmap_logic import (
    attach_jersey_numbers,
    build_pass_network_tables,
    cards_for_match,
    competition_name_lookup,
    defensive_actions_for_team,
    filter_passes_before_first_sub,
    first_substitution_minute,
    goals_for_match,
    merge_sub_times_into_lineup,
    opponent_for_match,
    pass_receipts_for_team,
    passes_excluding_throw_in,
    roster_for_team,
    shots_for_team,
    squad_size_and_sub_count,
    subs_for_match,
    successful_passes,
    team_pass_dataframe,
)


def test_pass_receipts_and_passes_excluding_throw_in():
    events = pd.DataFrame(
        {
            "team_name": ["A", "A", "A", "B"],
            "type_name": ["Ball Receipt", "Pass", "Pass", "Pass"],
            "sub_type_name": [pd.NA, "Throw-in", pd.NA, pd.NA],
            "x": [1, 2, 3, 4],
            "y": [1, 2, 3, 4],
        }
    )
    rec = pass_receipts_for_team(events, "A")
    assert len(rec) == 1
    p = passes_excluding_throw_in(events, "A")
    assert len(p) == 1


def test_roster_for_team_and_squad_size():
    lineup = pd.DataFrame({"team_name": ["A", "A", "B"], "player_id": [1, 2, 3]})
    r = roster_for_team(lineup, "A")
    assert len(r) == 2
    n, sub = squad_size_and_sub_count(r, starters=11)
    assert n == 2
    assert sub == 0
    n2, sub2 = squad_size_and_sub_count(pd.concat([r] * 6), starters=11)
    assert n2 == 12
    assert sub2 == 1


def test_competition_name_lookup():
    comps = pd.DataFrame(
        {
            "competition_id": [1, 55],
            "season_id": [1, 43],
            "competition_name": ["Other", "UEFA Euro"],
        }
    )
    assert competition_name_lookup(comps, 55, 43) == "UEFA Euro"


def test_opponent_for_match_when_focal_is_home():
    match = pd.Series({"home_team": "Italy", "away_team": "Spain"})
    assert opponent_for_match(match, "Italy") == "Spain"


def test_opponent_for_match_when_focal_is_away():
    match = pd.Series({"home_team": "Italy", "away_team": "Spain"})
    assert opponent_for_match(match, "Spain") == "Italy"


def test_opponent_for_match_raises_if_team_not_in_match():
    match = pd.Series({"home_team": "Italy", "away_team": "Spain"})
    with pytest.raises(ValueError):
        opponent_for_match(match, "Germany")


def test_team_pass_dataframe_and_successful_passes():
    team = pd.DataFrame(
        {
            "type_name": ["Pass", "Pass", "Carry"],
            "id": [1, 2, 3],
            "minute": [1, 2, 3],
            "player_id": [10, 10, 10],
            "player_name": ["A", "A", "A"],
            "x": [50.0, 51.0, 52.0],
            "y": [50.0, 51.0, 52.0],
            "end_x": [60.0, 61.0, 62.0],
            "end_y": [60.0, 61.0, 62.0],
            "pass_recipient_id": [20, 20, pd.NA],
            "pass_recipient_name": ["B", "B", "B"],
            "outcome_id": [pd.NA, 1, pd.NA],
            "outcome_name": [pd.NA, "Incomplete", pd.NA],
        }
    )
    passes = team_pass_dataframe(team)
    assert len(passes) == 2
    ok = successful_passes(passes)
    assert len(ok) == 1
    assert ok.iloc[0]["id"] == 1


def test_first_substitution_minute_none_when_no_subs():
    team = pd.DataFrame({"type_name": ["Pass"], "minute": [5]})
    assert first_substitution_minute(team) is None


def test_first_substitution_minute_minute_value():
    team = pd.DataFrame(
        {
            "type_name": ["Pass", "Substitution", "Substitution"],
            "minute": [1, 70, 80],
        }
    )
    assert first_substitution_minute(team) == 70.0


def test_filter_passes_before_first_sub_keeps_all_when_no_sub():
    successful = pd.DataFrame({"minute": [10, 90]})
    out = filter_passes_before_first_sub(successful, None)
    assert len(out) == 2


def test_filter_passes_before_first_sub():
    successful = pd.DataFrame({"minute": [10, 50, 90]})
    out = filter_passes_before_first_sub(successful, 60.0)
    assert list(out["minute"]) == [10, 50]


def test_attach_jersey_numbers():
    successful = pd.DataFrame(
        {
            "id": [1],
            "minute": [1],
            "player_id": [10],
            "pass_recipient_id": [20],
            "x": [50.0],
            "y": [40.0],
            "end_x": [60.0],
            "end_y": [50.0],
            "outcome_name": [pd.NA],
        }
    )
    jerseys = pd.DataFrame({"player_id": [10, 20], "jersey_number": [8, 9]})
    out = attach_jersey_numbers(successful, jerseys)
    assert out.iloc[0]["passer"] == 8
    assert out.iloc[0]["recipient"] == 9


def test_build_pass_network_tables_filters_pass_count():
    # Notebook merge uses recipient jersey vs groupby("passer") locations, so each
    # recipient must also have rows as a passer for the second merge to keep the link.
    successful = pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 5],
            "passer": [1, 1, 1, 2, 2],
            "recipient": [2, 2, 2, 1, 1],
            "x": [10.0, 20.0, 30.0, 40.0, 50.0],
            "y": [10.0, 20.0, 30.0, 40.0, 50.0],
        }
    )
    avg, between = build_pass_network_tables(successful)
    # (1,2) x3 -> pass_count 3; (2,1) x2 -> pass_count 2; both > 1
    assert len(between) == 2
    pair = between.set_index(["passer", "recipient"])
    assert pair.loc[(1, 2), "pass_count"] == 3
    assert pair.loc[(2, 1), "pass_count"] == 2
    assert "x_end" in between.columns


def test_merge_sub_times_into_lineup():
    events = pd.DataFrame(
        {
            "type_name": ["Substitution"],
            "player_id": [1],
            "substitution_replacement_id": [99],
            "minute": [60],
        }
    )
    lineup = pd.DataFrame({"player_id": [1, 99], "player_name": ["Off", "On"]})
    out = merge_sub_times_into_lineup(events, lineup)
    row_off = out[out["player_id"] == 1].iloc[0]
    row_on = out[out["player_id"] == 99].iloc[0]
    assert row_off["off"] == 60
    assert pd.isna(row_off["on"])
    assert row_on["on"] == 60


def test_shots_for_team_returns_only_shots_for_team():
    events = pd.DataFrame(
        {
            "team_name": ["A", "A", "A", "B"],
            "type_name": ["Shot", "Pass", "Shot", "Shot"],
            "outcome_name": ["Saved", pd.NA, "Goal", "Goal"],
            "x": [90, 50, 85, 88],
            "y": [35, 40, 30, 32],
            "minute": [10, 20, 30, 40],
            "player_name": ["p1", "p2", "p3", "p4"],
        }
    )
    result = shots_for_team(events, "A")
    assert len(result) == 2
    assert set(result["player_name"]) == {"p1", "p3"}


def test_shots_for_team_excludes_other_team():
    events = pd.DataFrame(
        {
            "team_name": ["B", "B"],
            "type_name": ["Shot", "Shot"],
            "outcome_name": ["Saved", "Goal"],
            "x": [88, 91],
            "y": [30, 34],
            "minute": [5, 15],
            "player_name": ["p5", "p6"],
        }
    )
    result = shots_for_team(events, "A")
    assert len(result) == 0


def test_shots_for_team_goals_have_goal_outcome():
    events = pd.DataFrame(
        {
            "team_name": ["A", "A", "A"],
            "type_name": ["Shot", "Shot", "Shot"],
            "outcome_name": ["Goal", "Saved", "Blocked"],
            "x": [90, 88, 85],
            "y": [34, 36, 30],
            "minute": [10, 20, 30],
            "player_name": ["p1", "p2", "p3"],
        }
    )
    result = shots_for_team(events, "A")
    goals = result[result["outcome_name"] == "Goal"]
    non_goals = result[result["outcome_name"] != "Goal"]
    assert len(goals) == 1
    assert len(non_goals) == 2


def test_defensive_actions_for_team_returns_correct_team():
    events = pd.DataFrame(
        {
            "team_name": ["A", "A", "A", "B", "A"],
            "type_name": ["Pressure", "Duel", "Pass", "Interception", "Block"],
            "x": [30, 40, 50, 60, 70],
            "y": [20, 30, 40, 50, 60],
            "minute": [5, 10, 15, 20, 25],
            "player_name": ["p1", "p2", "p3", "p4", "p5"],
        }
    )
    result = defensive_actions_for_team(events, "A")
    assert set(result["player_name"]) == {"p1", "p2", "p5"}
    assert "p3" not in result["player_name"].values  # Pass excluded
    assert "p4" not in result["player_name"].values  # Team B excluded


def test_defensive_actions_excludes_non_defensive_types():
    events = pd.DataFrame(
        {
            "team_name": ["A"] * 6,
            "type_name": ["Pressure", "Pass", "Shot", "Carry", "Duel", "Clearance"],
            "x": [1, 2, 3, 4, 5, 6],
            "y": [1, 2, 3, 4, 5, 6],
            "minute": [1, 2, 3, 4, 5, 6],
            "player_name": ["p1", "p2", "p3", "p4", "p5", "p6"],
        }
    )
    result = defensive_actions_for_team(events, "A")
    assert set(result["type_name"]) == {"Pressure", "Duel", "Clearance"}
    assert len(result) == 3


def test_defensive_actions_all_five_types_retained():
    events = pd.DataFrame(
        {
            "team_name": ["A"] * 5,
            "type_name": ["Pressure", "Duel", "Interception", "Block", "Clearance"],
            "x": [10, 20, 30, 40, 50],
            "y": [10, 20, 30, 40, 50],
            "minute": [5, 10, 15, 20, 25],
            "player_name": ["p1", "p2", "p3", "p4", "p5"],
        }
    )
    result = defensive_actions_for_team(events, "A")
    assert len(result) == 5
    assert set(result["type_name"]) == {"Pressure", "Duel", "Interception", "Block", "Clearance"}


def test_goals_for_match_returns_only_goals():
    events = pd.DataFrame(
        {
            "type_name": ["Shot", "Shot", "Shot", "Pass"],
            "outcome_name": ["Goal", "Saved", "Goal", pd.NA],
            "minute": [10, 20, 30, 40],
            "player_name": ["p1", "p2", "p3", "p4"],
            "team_name": ["A", "A", "B", "A"],
        }
    )
    result = goals_for_match(events)
    assert len(result) == 2
    assert set(result["player_name"]) == {"p1", "p3"}
    assert set(result.columns) == {"minute", "player_name", "team_name"}


def test_goals_for_match_excludes_non_shot_events():
    events = pd.DataFrame(
        {
            "type_name": ["Pass", "Duel", "Clearance"],
            "outcome_name": ["Goal", "Goal", "Goal"],
            "minute": [5, 15, 25],
            "player_name": ["p1", "p2", "p3"],
            "team_name": ["A", "B", "A"],
        }
    )
    result = goals_for_match(events)
    assert len(result) == 0


def test_cards_for_match_returns_only_carded_fouls():
    events = pd.DataFrame(
        {
            "type_name": ["Foul Committed", "Foul Committed", "Foul Committed", "Pass"],
            "foul_committed_card_name": ["Yellow Card", pd.NA, "Red Card", pd.NA],
            "minute": [5, 15, 55, 70],
            "player_name": ["p1", "p2", "p3", "p4"],
            "team_name": ["A", "B", "A", "B"],
        }
    )
    result = cards_for_match(events)
    assert len(result) == 2
    assert set(result["player_name"]) == {"p1", "p3"}
    assert "foul_committed_card_name" in result.columns


def test_cards_for_match_excludes_non_foul_events():
    events = pd.DataFrame(
        {
            "type_name": ["Pass", "Shot"],
            "foul_committed_card_name": ["Yellow Card", "Red Card"],
            "minute": [10, 20],
            "player_name": ["p1", "p2"],
            "team_name": ["A", "B"],
        }
    )
    result = cards_for_match(events)
    assert len(result) == 0


def test_subs_for_match_returns_only_substitutions():
    events = pd.DataFrame(
        {
            "type_name": ["Substitution", "Pass", "Substitution"],
            "minute": [60, 70, 75],
            "player_name": ["p1", "p2", "p3"],
            "substitution_replacement_name": ["p10", pd.NA, "p11"],
            "team_name": ["A", "A", "B"],
        }
    )
    result = subs_for_match(events)
    assert len(result) == 2
    assert set(result["player_name"]) == {"p1", "p3"}
    assert "substitution_replacement_name" in result.columns

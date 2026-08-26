"""Standalone match timeline script.

Prompts for competition_id, season_id, and team name, then lists all matches
that team played (home or away) and lets the user pick one.  A horizontal
timeline is rendered showing shot momentum, goals, cards, and substitutions
for both teams across the full match duration (including extra time).
"""

from statsbombpy import sb
from mplsoccer import Sbopen
import matplotlib.pyplot as plt

from passmap_lookup import matches_for_team
from passmap_plots import plot_timeline

# ── User inputs ───────────────────────────────────────────────────────────────
competition_id = int(input("Enter competition_id: "))
season_id = int(input("Enter season_id: "))
team_name = input("Enter team name: ")

# ── Fetch matches ─────────────────────────────────────────────────────────────
all_matches = sb.matches(competition_id=competition_id, season_id=season_id)
team_matches = matches_for_team(all_matches, team_name)

if team_matches.empty:
    raise SystemExit(f"No matches found for '{team_name}' in competition {competition_id}, season {season_id}.")

# ── Let user pick a match ─────────────────────────────────────────────────────
print("\nAvailable matches:")
for i, (_, row) in enumerate(team_matches.iterrows()):
    print(f"  [{i}] {row['match_label']}")

choice = int(input("\nEnter match number: "))
match_row = team_matches.iloc[choice]
match_id = int(match_row["match_id"])
match_label = match_row["match_label"]

home_team = str(match_row["home_team"])
away_team = str(match_row["away_team"])

# ── Load events ───────────────────────────────────────────────────────────────
parser = Sbopen()
events, _related, _freeze, _tactics = parser.event(match_id)

# ── Plot ──────────────────────────────────────────────────────────────────────
fig = plot_timeline(home_team, away_team, events, match_label)
plt.show()

"""Matplotlib figure builders for pass-map visualizations."""

from __future__ import annotations

import warnings
from urllib.request import urlopen

import cmasher as cmr
import matplotlib.pyplot as plt
import pandas as pd
from highlight_text import ax_text
from mplsoccer import FontManager, Pitch, VerticalPitch, add_image
from PIL import Image

from passmap_logic import (
    attach_jersey_numbers,
    build_pass_network_tables,
    cards_for_match,
    defensive_actions_for_team,
    filter_passes_before_first_sub,
    first_substitution_minute,
    goals_for_match,
    merge_sub_times_into_lineup,
    pass_receipts_for_team,
    passes_excluding_throw_in,
    roster_for_team,
    shots_for_team,
    squad_size_and_sub_count,
    subs_for_match,
    successful_passes,
    team_pass_dataframe,
)

SB_LOGO_URL = (
    "https://raw.githubusercontent.com/statsbomb/open-data/"
    "master/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png"
)

_FONT: FontManager | None = None
_SB_LOGO: Image.Image | None = None


def _scada_font() -> FontManager:
    global _FONT
    if _FONT is None:
        _FONT = FontManager(
            "https://raw.githubusercontent.com/googlefonts/scada/main/fonts/ttf/Scada-Regular.ttf"
        )
    return _FONT


def _sb_logo() -> Image.Image:
    global _SB_LOGO
    if _SB_LOGO is None:
        _SB_LOGO = Image.open(urlopen(SB_LOGO_URL))
    return _SB_LOGO


def plot_individual_pass_map(
    focal_team: str,
    opponent: str,
    events: pd.DataFrame,
    lineup: pd.DataFrame,
) -> plt.Figure:
    """Multi-panel individual pass map (same layout as ``individual-passmap``)."""
    lineup = merge_sub_times_into_lineup(events, lineup)
    lineup_team = roster_for_team(lineup, focal_team)
    num_players, num_sub = squad_size_and_sub_count(lineup_team)
    passes_excl = passes_excluding_throw_in(events, focal_team)
    pass_receipts = pass_receipts_for_team(events, focal_team)

    pitch = Pitch(pad_top=10, line_zorder=2)
    fm_scada = _scada_font()
    sb_logo = _sb_logo()

    green_arrow = dict(
        arrowstyle="simple, head_width=0.7",
        connectionstyle="arc3,rad=-0.8",
        fc="green",
        ec="green",
    )
    red_arrow = dict(
        arrowstyle="simple, head_width=0.7",
        connectionstyle="arc3,rad=-0.8",
        fc="red",
        ec="red",
    )

    warnings.simplefilter("ignore", UserWarning)

    fig, axs = pitch.grid(
        nrows=6,
        ncols=4,
        figheight=30,
        endnote_height=0.03,
        endnote_space=0,
        axis=False,
        title_height=0.08,
        grid_height=0.84,
    )

    heatmap_ax = None
    for idx, ax in enumerate(axs["pitch"].flat):
        if idx < num_players:
            lineup_player = lineup_team.iloc[idx]
            player_id = lineup_player.player_id
            player_pass = passes_excl[passes_excl.player_id == player_id]
            complete_pass = player_pass[player_pass.outcome_name.isnull()]
            incomplete_pass = player_pass[player_pass.outcome_name.notnull()]

            pitch.arrows(
                complete_pass.x,
                complete_pass.y,
                complete_pass.end_x,
                complete_pass.end_y,
                color="#56ae6c",
                width=2,
                headwidth=4,
                headlength=6,
                ax=ax,
            )
            pitch.arrows(
                incomplete_pass.x,
                incomplete_pass.y,
                incomplete_pass.end_x,
                incomplete_pass.end_y,
                color="#7065bb",
                width=2,
                headwidth=4,
                headlength=6,
                ax=ax,
            )

            total_pass = len(complete_pass) + len(incomplete_pass)
            if total_pass == 0:
                total_pass = 1

            annotation_string = (
                f"{lineup_player.player_name} | <{len(complete_pass)}>/{total_pass} | "
            )
            if total_pass != 0:
                annotation_string += f"{round(100 * len(complete_pass) / total_pass, 1)}%"

            ax_text(
                0,
                -5,
                annotation_string,
                ha="left",
                va="center",
                fontsize=13,
                fontproperties=fm_scada.prop,
                highlight_textprops=[{"color": "#56ae6c"}],
                ax=ax,
            )

            if not pd.isna(lineup_player.get("off")):
                ax.text(
                    116,
                    -10,
                    str(int(lineup_player.off)),
                    fontsize=20,
                    fontproperties=fm_scada.prop,
                    ha="center",
                    va="center",
                )
                ax.annotate("", (120, -2), (112, -2), arrowprops=red_arrow)
            if not pd.isna(lineup_player.get("on")):
                ax.text(
                    104,
                    -10,
                    str(int(lineup_player.on)),
                    fontsize=20,
                    fontproperties=fm_scada.prop,
                    ha="center",
                    va="center",
                )
                ax.annotate("", (108, -2), (100, -2), arrowprops=green_arrow)
            heatmap_ax = ax

    if heatmap_ax is not None:
        pitch.kdeplot(
            x=pass_receipts.x,
            y=pass_receipts.y,
            ax=heatmap_ax,
            cmap=cmr.lavender,
            levels=100,
            thresh=0,
            fill=True,
        )
        heatmap_ax.text(
            0,
            -5,
            f"{focal_team}: Pass Receipt Heatmap",
            ha="left",
            va="center",
            fontsize=20,
            fontproperties=fm_scada.prop,
        )

    for ax in axs["pitch"].flat[11 + num_sub : -1]:
        ax.remove()

    axs["endnote"].text(
        0,
        0.5,
        "Grid format: @DymondFormation",
        fontsize=20,
        fontproperties=fm_scada.prop,
        va="center",
        ha="left",
    )

    add_image(
        sb_logo,
        fig,
        left=0.701126,
        bottom=axs["endnote"].get_position().y0,
        height=axs["endnote"].get_position().height,
    )

    axs["title"].text(
        0.5,
        0.65,
        f"{focal_team} Pass Maps vs {opponent}",
        fontsize=40,
        fontproperties=fm_scada.prop,
        va="center",
        ha="center",
    )
    sub_text = (
        "Player Pass Maps: exclude throw-ins only\n"
        "Team heatmap: includes all attempted pass receipts"
    )
    axs["title"].text(
        0.5,
        0.35,
        sub_text,
        fontsize=20,
        fontproperties=fm_scada.prop,
        va="center",
        ha="center",
    )

    return fig


def plot_network_pass_map(
    focal_team: str,
    opponent: str,
    events: pd.DataFrame,
    lineup: pd.DataFrame,
    competition_name: str,
) -> plt.Figure:
    """Jersey-number network pass map on a single pitch."""
    team_events = events[events["team_name"] == focal_team]
    passes = team_pass_dataframe(team_events)
    successful = successful_passes(passes)
    first_sub = first_substitution_minute(team_events)
    successful = filter_passes_before_first_sub(successful, first_sub)

    jersey_data = lineup[lineup["team_name"] == focal_team][["player_id", "jersey_number"]]
    successful = attach_jersey_numbers(successful, jersey_data)
    average_locations, pass_between = build_pass_network_tables(successful)

    if pass_between.empty:
        raise ValueError(
            "Not enough repeated pass connections to draw a network map "
            "(need at least one passer–recipient pair with more than one pass)."
        )

    pitch = Pitch(
        pitch_color="#aabb97",
        line_color="white",
        stripe_color="#c2d59d",
        stripe=True,
    )
    fig, ax = pitch.draw(figsize=(8, 6))

    pitch.lines(
        1.2 * pass_between.x,
        0.8 * pass_between.y,
        1.2 * pass_between.x_end,
        0.8 * pass_between.y_end,
        lw=pass_between.pass_count * 0.5,
        color="red",
        zorder=1,
        ax=ax,
    )
    pitch.scatter(
        1.2 * average_locations.x,
        0.8 * average_locations.y,
        s=20 * average_locations["count"].values,
        color="white",
        edgecolors="#a6aab3",
        linewidth=1,
        ax=ax,
    )
    for index, row in average_locations.iterrows():
        pitch.annotate(
            index,
            xy=(1.2 * row.x, 0.8 * row.y),
            c="#161A30",
            fontweight="bold",
            va="center",
            ha="center",
            size=8,
            ax=ax,
        )

    ax.set_title(
        f"{focal_team} Pass Map vs {opponent}",
        color="red",
        va="center",
        ha="center",
        fontsize=12,
        fontweight="bold",
        pad=20,
    )
    ax.annotate(
        competition_name,
        xy=(0.5, 1),
        xytext=(0, 0),
        xycoords="axes fraction",
        textcoords="offset points",
        fontsize=10,
        color="#0E2954",
        va="top",
        ha="center",
    )
    ax.text(102, 85, "@PassMapProject", color="#0E2959", va="bottom", ha="center", fontsize=10)

    return fig


def plot_shot_map(
    home_team: str,
    away_team: str,
    events: pd.DataFrame,
    match_label: str,
) -> plt.Figure:
    """Side-by-side half-pitch shot maps for both teams.

    Goals are rendered as filled gold circles; all other shots as hollow circles.
    Each half-pitch is oriented with the attack going upward (toward the top goal).
    """
    fm_scada = _scada_font()
    sb_logo = _sb_logo()

    pitch = VerticalPitch(
        half=True,
        pitch_color="#1a2634",
        line_color="#c7d5cc",
        goal_type="box",
        pad_bottom=0.5,
    )

    fig, axs = plt.subplots(1, 2, figsize=(12, 7))
    fig.patch.set_facecolor("#1a2634")

    for ax, team in zip(axs, [home_team, away_team]):
        pitch.draw(ax=ax)
        shots = shots_for_team(events, team)
        goals = shots[shots["outcome_name"] == "Goal"]
        non_goals = shots[shots["outcome_name"] != "Goal"]

        pitch.scatter(
            non_goals.x,
            non_goals.y,
            ax=ax,
            s=150,
            facecolors="none",
            edgecolors="#c7d5cc",
            linewidths=1.5,
            zorder=3,
            label="Shot",
        )
        pitch.scatter(
            goals.x,
            goals.y,
            ax=ax,
            s=200,
            facecolors="#FFD700",
            edgecolors="#FFD700",
            linewidths=1.5,
            zorder=4,
            label="Goal",
        )

        ax.set_title(
            team,
            color="#c7d5cc",
            fontsize=16,
            fontproperties=fm_scada.prop,
            pad=10,
        )
        ax.text(
            0.5,
            -0.04,
            f"{len(goals)} goal{'s' if len(goals) != 1 else ''}  |  {len(shots)} shot{'s' if len(shots) != 1 else ''}",
            transform=ax.transAxes,
            color="#c7d5cc",
            fontsize=12,
            fontproperties=fm_scada.prop,
            ha="center",
            va="top",
        )

    # Legend on the right axes
    handles = [
        plt.scatter([], [], facecolors="none", edgecolors="#c7d5cc", linewidths=1.5, s=100, label="Shot"),
        plt.scatter([], [], facecolors="#FFD700", edgecolors="#FFD700", s=100, label="Goal"),
    ]
    axs[1].legend(
        handles=handles,
        loc="lower right",
        framealpha=0,
        labelcolor="#c7d5cc",
        prop=fm_scada.prop,
        fontsize=11,
    )

    fig.suptitle(
        match_label,
        color="#c7d5cc",
        fontsize=18,
        fontproperties=fm_scada.prop,
        y=1.01,
    )

    add_image(
        sb_logo,
        fig,
        left=0.78,
        bottom=0.01,
        height=0.06,
    )

    fig.tight_layout()
    return fig


# Colours for each defensive action type — consistent across both panels.
_DEFENSIVE_COLOURS: dict[str, str] = {
    "Pressure": "#e05c5c",       # red
    "Duel": "#e8a838",           # amber
    "Interception": "#56ae6c",   # green
    "Block": "#7065bb",          # purple
    "Clearance": "#4ab3d4",      # cyan
}


def plot_defensive_map(
    home_team: str,
    away_team: str,
    events: pd.DataFrame,
    match_label: str,
) -> plt.Figure:
    """Side-by-side full-pitch defensive action maps for both teams.

    Each of the five defensive action types (Pressure, Duel, Interception,
    Block, Clearance) is rendered in a distinct colour.  A legend and per-type
    count subtitle appear on each panel.
    """
    from passmap_logic import DEFENSIVE_ACTION_TYPES

    fm_scada = _scada_font()
    sb_logo = _sb_logo()

    pitch = Pitch(
        pitch_color="#1a2634",
        line_color="#c7d5cc",
        goal_type="box",
    )

    fig, axs = plt.subplots(1, 2, figsize=(14, 8))
    fig.patch.set_facecolor("#1a2634")

    for ax, team in zip(axs, [home_team, away_team]):
        pitch.draw(ax=ax)
        actions = defensive_actions_for_team(events, team)
        counts: list[str] = []

        for action_type in DEFENSIVE_ACTION_TYPES:
            subset = actions[actions["type_name"] == action_type]
            if subset.empty:
                continue
            pitch.scatter(
                subset.x,
                subset.y,
                ax=ax,
                s=80,
                color=_DEFENSIVE_COLOURS[action_type],
                edgecolors="none",
                alpha=0.75,
                zorder=3,
                label=action_type,
            )
            counts.append(f"{len(subset)} {action_type.lower()}{'s' if len(subset) != 1 else ''}")

        ax.set_title(
            team,
            color="#c7d5cc",
            fontsize=16,
            fontproperties=fm_scada.prop,
            pad=10,
        )
        ax.text(
            0.5,
            -0.04,
            "  ·  ".join(counts) if counts else "No defensive actions",
            transform=ax.transAxes,
            color="#c7d5cc",
            fontsize=10,
            fontproperties=fm_scada.prop,
            ha="center",
            va="top",
        )

        handles = [
            plt.scatter(
                [], [],
                color=_DEFENSIVE_COLOURS[t],
                s=60,
                edgecolors="none",
                label=t,
            )
            for t in DEFENSIVE_ACTION_TYPES
            if not actions[actions["type_name"] == t].empty
        ]
        ax.legend(
            handles=handles,
            loc="lower right",
            framealpha=0,
            labelcolor="#c7d5cc",
            prop=fm_scada.prop,
            fontsize=10,
        )

    fig.suptitle(
        match_label,
        color="#c7d5cc",
        fontsize=18,
        fontproperties=fm_scada.prop,
        y=1.01,
    )

    add_image(
        sb_logo,
        fig,
        left=0.78,
        bottom=0.01,
        height=0.05,
    )

    fig.tight_layout()
    return fig


def plot_timeline(
    home_team: str,
    away_team: str,
    events: pd.DataFrame,
    match_label: str,
) -> plt.Figure:
    """Match timeline / momentum chart.

    Shows a horizontal time axis with:
    - Mirrored shot-count bars per 10-minute window (home up, away down).
    - Vertical goal lines annotated with scorer names.
    - Vertical card lines (yellow / red).
    - Sub tick marks at substitution minutes.

    Home team events appear above the central axis; away team below.
    Extra time is handled automatically — the x-axis extends to the max minute.
    """
    import math

    fm_scada = _scada_font()
    sb_logo = _sb_logo()

    goals = goals_for_match(events)
    cards = cards_for_match(events)
    subs = subs_for_match(events)

    max_minute = int(events["minute"].max()) if not events.empty else 90
    # Round up to next 10-minute boundary for clean axis ticks.
    x_max = math.ceil(max_minute / 10) * 10

    # ── Shot momentum bars ────────────────────────────────────────────────────
    bins = list(range(0, x_max + 10, 10))
    bin_centres = [b + 5 for b in bins[:-1]]

    home_shots = shots_for_team(events, home_team)
    away_shots = shots_for_team(events, away_team)

    home_counts = pd.cut(home_shots["minute"], bins=bins, right=False).value_counts().sort_index()
    away_counts = pd.cut(away_shots["minute"], bins=bins, right=False).value_counts().sort_index()

    # Reindex so every bin has an entry (0 if no shots in that window).
    full_index = pd.IntervalIndex.from_breaks(bins, closed="left")
    home_counts = home_counts.reindex(full_index, fill_value=0)
    away_counts = away_counts.reindex(full_index, fill_value=0)

    y_max = max(home_counts.max(), away_counts.max(), 1)

    # ── Figure setup ──────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(14, 5))
    fig.patch.set_facecolor("#1a2634")
    ax.set_facecolor("#1a2634")

    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(colors="#c7d5cc")
    ax.xaxis.label.set_color("#c7d5cc")

    # ── Momentum bars ─────────────────────────────────────────────────────────
    bar_width = 8
    ax.bar(
        bin_centres,
        home_counts.values,
        width=bar_width,
        color="#56ae6c",
        alpha=0.55,
        label=f"{home_team} shots",
        zorder=2,
    )
    ax.bar(
        bin_centres,
        [-v for v in away_counts.values],
        width=bar_width,
        color="#7065bb",
        alpha=0.55,
        label=f"{away_team} shots",
        zorder=2,
    )

    # Central zero line.
    ax.axhline(0, color="#c7d5cc", linewidth=0.8, zorder=3)

    # ── Goal markers ─────────────────────────────────────────────────────────
    for _, row in goals.iterrows():
        is_home = row["team_name"] == home_team
        ypos = y_max * 0.55 if is_home else -(y_max * 0.55)
        ax.axvline(row["minute"], color="#FFD700", linewidth=1.5, alpha=0.9, zorder=4)
        # Shorten long names to fit.
        name = str(row["player_name"]).split()[-1]
        ax.text(
            row["minute"],
            ypos,
            f"⚽ {name}",
            color="#FFD700",
            fontsize=8,
            fontproperties=fm_scada.prop,
            ha="center",
            va="bottom" if is_home else "top",
            rotation=90,
            zorder=5,
        )

    # ── Card markers ──────────────────────────────────────────────────────────
    card_colours = {"Yellow Card": "#f5e642", "Red Card": "#e05c5c", "Second Yellow": "#e8a838"}
    for _, row in cards.iterrows():
        colour = card_colours.get(str(row["foul_committed_card_name"]), "#e05c5c")
        is_home = row["team_name"] == home_team
        ybase = y_max * 0.15 if is_home else -(y_max * 0.15)
        ax.plot(row["minute"], ybase, marker="s", color=colour, markersize=7, zorder=4)

    # ── Sub markers ───────────────────────────────────────────────────────────
    for _, row in subs.iterrows():
        is_home = row["team_name"] == home_team
        ybase = y_max * 0.05 if is_home else -(y_max * 0.05)
        ax.plot(row["minute"], ybase, marker="^", color="#4ab3d4", markersize=6, zorder=4)

    # ── Team labels (left margin) ─────────────────────────────────────────────
    ax.text(
        -2, y_max * 0.3, home_team,
        color="#56ae6c", fontsize=11, fontproperties=fm_scada.prop,
        ha="right", va="center",
    )
    ax.text(
        -2, -(y_max * 0.3), away_team,
        color="#7065bb", fontsize=11, fontproperties=fm_scada.prop,
        ha="right", va="center",
    )

    # ── Legend ────────────────────────────────────────────────────────────────
    legend_handles = [
        plt.Rectangle((0, 0), 1, 1, color="#56ae6c", alpha=0.55, label=f"{home_team} shots"),
        plt.Rectangle((0, 0), 1, 1, color="#7065bb", alpha=0.55, label=f"{away_team} shots"),
        plt.Line2D([0], [0], color="#FFD700", linewidth=1.5, label="Goal"),
        plt.scatter([], [], marker="s", color="#f5e642", s=50, label="Yellow card"),
        plt.scatter([], [], marker="s", color="#e05c5c", s=50, label="Red card"),
        plt.scatter([], [], marker="^", color="#4ab3d4", s=50, label="Substitution"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper right",
        framealpha=0,
        labelcolor="#c7d5cc",
        prop=fm_scada.prop,
        fontsize=9,
        ncol=3,
    )

    # ── Axes formatting ───────────────────────────────────────────────────────
    ax.set_xlim(-5, x_max + 5)
    ax.set_ylim(-(y_max + 1), y_max + 1)
    ax.set_xlabel("Minute", color="#c7d5cc", fontproperties=fm_scada.prop, fontsize=11)
    ax.set_yticks([])
    ax.set_xticks(range(0, x_max + 1, 10))
    ax.tick_params(axis="x", colors="#c7d5cc", labelsize=10)

    # Halftime / full-time reference lines.
    for ref_min, label in [(45, "HT"), (90, "FT")]:
        if ref_min <= x_max:
            ax.axvline(ref_min, color="#c7d5cc", linewidth=0.5, linestyle="--", alpha=0.4, zorder=1)
            ax.text(ref_min, y_max + 0.3, label, color="#c7d5cc", fontsize=8,
                    fontproperties=fm_scada.prop, ha="center", va="bottom")

    fig.suptitle(
        match_label,
        color="#c7d5cc",
        fontsize=16,
        fontproperties=fm_scada.prop,
        y=1.02,
    )

    add_image(
        sb_logo,
        fig,
        left=0.80,
        bottom=0.01,
        height=0.08,
    )

    fig.tight_layout()
    return fig

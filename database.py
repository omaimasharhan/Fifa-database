
import sqlite3
import pandas as pd
import unicodedata

DATABASE = "fifa.db"

def normalize_name(name):
    name = unicodedata.normalize("NFKD", str(name or ""))
    return "".join(
        char for char in name
        if not unicodedata.combining(char)
    ).strip().casefold()


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_database():
    conn = get_db_connection()

    with open("schema.sql", "r") as file:
        conn.executescript(file.read())

    conn.close()


# --------------------------------------------------
# Main data import
# --------------------------------------------------

def insert_sample_data():

    conn = get_db_connection()
    cursor = conn.cursor()

    try:

        # 1. Import historical men's teams

        teams = pd.read_csv("data/historical/teams.csv")
        teams = teams[teams["mens_team"] == 1]

        for _, team in teams.iterrows():

            cursor.execute("""
                INSERT OR IGNORE INTO Team
                (team_name, fifa_code, confederation, fifa_ranking)
                VALUES (?, ?, ?, ?)
            """, (
                team["team_name"],
                team.get("team_code"),
                team.get("confederation"),
                None
            ))

        # 2. Import historical men's World Cups

        tournaments = pd.read_csv(
            "data/historical/tournaments.csv"
        )

        tournaments = tournaments[
            tournaments["tournament_name"].str.contains(
                "Men's", na=False
            )
        ]

        for _, tournament in tournaments.iterrows():

            year = int(tournament["year"])
            host_country = tournament["host_country"]
            winner = tournament["winner"]

            team = cursor.execute("""
                SELECT team_id
                FROM Team
                WHERE team_name = ?
            """, (winner,)).fetchone()

            winner_team_id = team["team_id"] if team else None

            cursor.execute("""
                INSERT OR IGNORE INTO WorldCup
                (worldcup_year, host_country, winner_team_id)
                VALUES (?, ?, ?)
            """, (year, host_country, winner_team_id))

        # Get the correct 2026 World Cup ID

        tournament_2026 = cursor.execute("""
            SELECT world_cup_id
            FROM WorldCup
            WHERE worldcup_year = 2026
        """).fetchone()

        if tournament_2026 is None:
            raise ValueError("2026 World Cup not found in database.")

        world_cup_2026_id = tournament_2026["world_cup_id"]

        # 3. Import 2026 player statistics

        player_stats = pd.read_csv(
            "data/2026/player_stats.csv"
        )

        for _, stat in player_stats.iterrows():

            goals = pd.to_numeric(
                stat["goals"], errors="coerce"
            )

            assists = pd.to_numeric(
                stat["assists"], errors="coerce"
            )

            appearances = pd.to_numeric(
                stat["matches_played"], errors="coerce"
            )

            cursor.execute("""
                INSERT INTO PlayerStatistic
                (player_id, world_cup_id, goals, assists, appearances)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(player_id, world_cup_id)
                DO UPDATE SET
                    goals = excluded.goals,
                    assists = excluded.assists,
                    appearances = excluded.appearances
            """, (
                int(stat["player_id"]),
                world_cup_2026_id,
                0 if pd.isna(goals) else int(goals),
                0 if pd.isna(assists) else int(assists),
                0 if pd.isna(appearances) else int(appearances)
            ))

        # 4. Import historical men's players

        players = pd.read_csv(
            "data/historical/players.csv"
        )

        squads = pd.read_csv(
            "data/historical/squads.csv"
        )

        players = players[players["female"] == 0]

        mens_tournament_ids = tournaments[
            "tournament_id"
        ].tolist()

        squads = squads[
            squads["tournament_id"].isin(mens_tournament_ids)
        ]

        for _, player in players.iterrows():

            player_squads = squads[
                squads["player_id"] == player["player_id"]
            ]

            if player_squads.empty:
                continue

            team_name = player_squads.iloc[0]["team_name"]

            team = cursor.execute("""
                SELECT team_id
                FROM Team
                WHERE team_name = ?
            """, (team_name,)).fetchone()

            if team is None:
                continue

            first_name = normalize_name(player["given_name"])
            last_name = normalize_name(player["family_name"])
            birth_date = player["birth_date"]

            # Check for an existing player, ignoring accents

            existing_players = cursor.execute("""
                SELECT player_id, first_name, last_name,
                       date_of_birth
                FROM Player
            """).fetchall()

            duplicate = False

            for existing in existing_players:

                same_name = (
                    normalize_name(existing["first_name"]) == first_name
                    and normalize_name(existing["last_name"]) == last_name
                )

                same_birth_date = (
                    pd.notna(birth_date)
                    and existing["date_of_birth"] == birth_date
                )

                if same_name and same_birth_date:
                    duplicate = True
                    break

            if duplicate:
                continue

            if player["goal_keeper"]:
                position = "Goalkeeper"
            elif player["defender"]:
                position = "Defender"
            elif player["midfielder"]:
                position = "Midfielder"
            elif player["forward"]:
                position = "Forward"
            else:
                position = None

            cursor.execute("""
                INSERT INTO Player
                (team_id, first_name, last_name, height_cm,
                 player_position, date_of_birth)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                team["team_id"],
                player["given_name"],
                player["family_name"],
                None,
                position,
                None if pd.isna(birth_date) else birth_date
            ))

        # 5. Import historical men's matches

        historical_matches = pd.read_csv(
            "data/historical/matches.csv"
        )

        historical_matches = historical_matches[
            historical_matches["tournament_name"].str.contains(
                "Men's", na=False
            )
        ]

        for tournament_id, tournament_matches in (
            historical_matches.groupby("tournament_id")
        ):

            year = int(tournament_id.split("-")[1])

            tournament = cursor.execute("""
                SELECT world_cup_id
                FROM WorldCup
                WHERE worldcup_year = ?
            """, (year,)).fetchone()

            if tournament is None:
                continue

            historical_world_cup_id = tournament["world_cup_id"]

            existing_matches = cursor.execute("""
                SELECT COUNT(*)
                FROM Match
                WHERE world_cup_id = ?
            """, (historical_world_cup_id,)).fetchone()[0]

            if existing_matches > 0:
                print(f"Skipping {year}: matches already imported")
                continue

            for _, match in tournament_matches.iterrows():

                if (
                    pd.isna(match["home_team_score"])
                    or pd.isna(match["away_team_score"])
                ):
                    continue

                home_team = cursor.execute("""
                    SELECT team_id
                    FROM Team
                    WHERE team_name = ?
                """, (match["home_team_name"],)).fetchone()

                away_team = cursor.execute("""
                    SELECT team_id
                    FROM Team
                    WHERE team_name = ?
                """, (match["away_team_name"],)).fetchone()

                if home_team is None or away_team is None:
                    print(f"Skipping match: {match['match_name']}")
                    continue

                cursor.execute("""
                    INSERT INTO Match
                    (world_cup_id, home_team_id, away_team_id,
                     home_score, away_score, match_location, match_stage)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    historical_world_cup_id,
                    home_team["team_id"],
                    away_team["team_id"],
                    int(match["home_team_score"]),
                    int(match["away_team_score"]),
                    match["stadium_name"],
                    match["stage_name"]
                ))

            print(f"Imported historical matches for {year}")

        # 6. Import historical player goals

        goals = pd.read_csv(
            "data/historical/goals.csv"
        )

        goals["own_goal"] = pd.to_numeric(
            goals["own_goal"], errors="coerce"
        )

        goals = goals[
            (goals["tournament_name"].str.contains(
                "Men's", na=False
            ))
            & (goals["own_goal"] == 0)
        ]

        # Only count players listed in that tournament's squad

        for (tournament_id, historical_player_id), group in (
            goals.groupby(["tournament_id", "player_id"])
        ):

            year = int(tournament_id.split("-")[1])

            tournament = cursor.execute("""
                SELECT world_cup_id
                FROM WorldCup
                WHERE worldcup_year = ?
            """, (year,)).fetchone()

            if tournament is None:
                continue

            squad_member = squads[
                (squads["tournament_id"] == tournament_id)
                & (squads["player_id"] == historical_player_id)
            ]

            if squad_member.empty:
                continue

            historical_player = players[
                players["player_id"] == historical_player_id
            ]

            if historical_player.empty:
                continue

            historical_player = historical_player.iloc[0]

            first_name = normalize_name(
                historical_player["given_name"]
            )

            last_name = normalize_name(
                historical_player["family_name"]
            )

            birth_date = historical_player["birth_date"]

            if pd.isna(birth_date):
                continue

            candidates = cursor.execute("""
                SELECT player_id, first_name, last_name
                FROM Player
                WHERE date_of_birth = ?
            """, (birth_date,)).fetchall()

            matching_players = [
                p for p in candidates
                if normalize_name(p["first_name"]) == first_name
                and normalize_name(p["last_name"]) == last_name
            ]

            # Do not guess if the player match is ambiguous

            if len(matching_players) != 1:
                continue

            player_id = matching_players[0]["player_id"]
            historical_world_cup_id = tournament["world_cup_id"]
            total_goals = len(group)

            cursor.execute("""
                INSERT INTO PlayerStatistic
                (player_id, world_cup_id, goals, assists, appearances)
                VALUES (?, ?, ?, 0, 0)
                ON CONFLICT(player_id, world_cup_id)
                DO UPDATE SET goals = excluded.goals
            """, (
                player_id,
                historical_world_cup_id,
                total_goals
            ))

        conn.commit()
        print("All data imported successfully.")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    create_database()
    insert_sample_data()

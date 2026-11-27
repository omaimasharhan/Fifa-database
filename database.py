
import sqlite3
import pandas as pd

DATABASE = "fifa.db"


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


def insert_sample_data():
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Insert 2026 World Cup
    cursor.execute("""
        INSERT OR IGNORE INTO WorldCup
        (worldcup_year, host_country, winner_team_id)
        VALUES (2026, 'United States, Canada, Mexico', NULL)
    """)

    world_cup_id = cursor.execute("""
        SELECT world_cup_id
        FROM WorldCup
        WHERE worldcup_year = 2026
    """).fetchone()["world_cup_id"]

    # 2. Import teams
    teams = pd.read_csv("data/teams.csv")

    for _, team in teams.iterrows():
        cursor.execute("""
            INSERT OR IGNORE INTO Team
            (team_id, team_name, fifa_code,
             confederation, fifa_ranking)
            VALUES (?, ?, ?, ?, ?)
        """, (
            int(team["team_id"]),
            team["team_name"],
            team.get("fifa_code"),
            team.get("confederation"),
            team.get("fifa_ranking_pre_tournament")
        ))


    # 3. Import players
    players = pd.read_csv("data/squads_and_players.csv")

    for _, player in players.iterrows():

        # Separate first and last names
        names = str(player["player_name"]).strip().rsplit(" ", 1)

        first_name = names[0]
        last_name = names[1] if len(names) > 1 else ""

        height = player.get("height_cm")
        dob = player.get("date_of_birth")

        cursor.execute("""
            INSERT OR IGNORE INTO Player
            (player_id, team_id, first_name, last_name,
             height_cm, player_position, date_of_birth)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            int(player["player_id"]),
            int(player["team_id"]),
            first_name,
            last_name,
            None if pd.isna(height) else float(height),
            player["position"],
            None if pd.isna(dob) else str(dob)
        ))

    # 4. Import player statistics
    player_stats = pd.read_csv("data/player_stats.csv")

    for _, stat in player_stats.iterrows():
        goals = pd.to_numeric(stat["goals"], errors="coerce")
        assists = pd.to_numeric(stat["assists"], errors="coerce")
        appearances = pd.to_numeric(stat["matches_played"], errors="coerce")

        cursor.execute("""
            INSERT OR REPLACE INTO PlayerStatistic
            (player_id, world_cup_id, goals, assists, appearances)
            VALUES (?, ?, ?, ?, ?)
        """, (
            int(stat["player_id"]),
            world_cup_id,
            0 if pd.isna(goals) else int(goals),
            0 if pd.isna(assists) else int(assists),
            0 if pd.isna(appearances) else int(appearances)
        ))


    # 5. Import matches
    matches = pd.read_csv("data/matches.csv")
    detailed_matches = pd.read_csv("data/matches_detailed.csv")

    # Get stadium and stage names using match_id
    matches = matches.merge(
        detailed_matches[["match_id", "stadium_name", "stage_name"]],
        on="match_id",
        how="left"
    )

    for _, match in matches.iterrows():

        if pd.isna(match["home_score"]) or pd.isna(match["away_score"]):
            continue

        cursor.execute("""
            INSERT OR IGNORE INTO Match
            (match_id, world_cup_id, home_team_id, away_team_id,
            home_score, away_score, match_location, match_stage)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            int(match["match_id"]),
            world_cup_id,
            int(match["home_team_id"]),
            int(match["away_team_id"]),
            int(match["home_score"]),
            int(match["away_score"]),
            match["stadium_name"],
            match["stage_name"]
        ))



    conn.commit()
    conn.close()

    print("2026 FIFA World Cup data imported successfully!")


if __name__ == "__main__":
    create_database()
    insert_sample_data()

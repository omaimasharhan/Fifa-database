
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

    # 1. Import historical men's World Cups
    tournaments = pd.read_csv("data/historical/tournaments.csv")

    tournaments = tournaments[
        tournaments["tournament_name"].str.contains("Men's", na=False)
    ]

    for _, tournament in tournaments.iterrows():

        year = int(tournament["year"])
        host_country = tournament["host_country"]
        winner = tournament["winner"]

        # Find the winner's team_id
        team = cursor.execute("""
            SELECT team_id
            FROM Team
            WHERE team_name = ?
        """, (winner,)).fetchone()

        winner_team_id = team["team_id"] if team else None

        # Insert the World Cup
        cursor.execute("""
            INSERT OR IGNORE INTO WorldCup
            (worldcup_year, host_country, winner_team_id)
            VALUES (?, ?, ?)
        """, (year, host_country, winner_team_id))

        # Get the World Cup ID
        world_cup_id = cursor.execute("""
            SELECT world_cup_id
            FROM WorldCup
            WHERE worldcup_year = ?
        """, (year,)).fetchone()["world_cup_id"]



    # 2. Import teams

    teams = pd.read_csv("data/historical/teams.csv")

    teams = teams[teams["mens_team"] == 1]

    for _, team in teams.iterrows():
        cursor.execute("""
            INSERT OR IGNORE INTO Team
            (team_name, fifa_code,
             confederation, fifa_ranking)
            VALUES (?, ?, ?, ?)
        """, (
            team["team_name"],
            team.get("team_code"),
            team.get("confederation"),
            None
        ))


    #3. Import players
    players = pd.read_csv("data/historical/players.csv")
    squads = pd.read_csv("data/historical/squads.csv")

    players = players[players["female"] == 0]

    mens_tournament_ids = tournaments["tournament_id"].tolist()

    squads = squads[
        squads["tournament_id"].isin(mens_tournament_ids)
    ]

    for _, player in players.iterrows():

        player_squad = squads[
            squads["player_id"] == player["player_id"]
        ]

        if player_squad.empty:
            continue

        team_name = player_squad.iloc[0]["team_name"]

        team = cursor.execute("""
            SELECT team_id
            FROM Team
            WHERE team_name = ?
        """, (team_name,)).fetchone()

        if team is None:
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


        existing_player = cursor.execute("""
            SELECT player_id
            FROM Player
            WHERE first_name = ?
            AND last_name = ?
            AND date_of_birth = ?
        """, (
            player["given_name"],
            player["family_name"],
            player["birth_date"]
        )).fetchone()

        if existing_player:
            continue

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
            player["birth_date"]
    ))



        # cursor.execute("""
        #     UPDATE Player
        #     SET first_name = TRIM(
        #         SUBSTR(first_name, 1, INSTR(first_name || ' ', ' ') - 1)
        #     )
        #     WHERE player_id IN (
        #         SELECT PlayerStatistic.player_id
        #         FROM PlayerStatistic
        #         JOIN WorldCup
        #         ON PlayerStatistic.world_cup_id = WorldCup.world_cup_id
        #         WHERE WorldCup.worldcup_year = 2026
        #     )
        # """)
        


    # 4. Import player statistics
    player_stats = pd.read_csv("data/2026/player_stats.csv")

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
    matches = pd.read_csv("data/2026/matches.csv")
    detailed_matches = pd.read_csv("data/2026/matches_detailed.csv")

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

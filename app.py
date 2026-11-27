
import sqlite3
from flask import Flask, render_template

app = Flask(__name__)

DATABASE = "fifa.db"


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def home():
    conn = get_db_connection()

    teams = conn.execute("""
        SELECT * FROM Team
    """).fetchall()

    players = conn.execute("""
        SELECT Player.*,
               PlayerStatistic.goals,
               PlayerStatistic.assists,
               PlayerStatistic.appearances,
               WorldCup.worldcup_year
        FROM Player
        LEFT JOIN PlayerStatistic
            ON Player.player_id = PlayerStatistic.player_id
        LEFT JOIN WorldCup
            ON PlayerStatistic.world_cup_id = WorldCup.world_cup_id
    """).fetchall()

    matches = conn.execute("""
        SELECT * FROM Match
    """).fetchall()

    world_cups = conn.execute("""
        SELECT * FROM WorldCup
    """).fetchall()

    conn.close()

    return render_template(
        "index.html",
        teams=teams,
        players=players,
        matches=matches,
        world_cups=world_cups
    )


@app.route("/worldcup")
def worldcup():
    conn = get_db_connection()

    rows = conn.execute("""
        SELECT * FROM WorldCup
    """).fetchall()

    conn.close()

    return render_template("worldcup.html", rows=rows)


@app.route("/players")
def players():
    conn = get_db_connection()

    rows = conn.execute("""SELECT *FROM Player""").fetchall()

    conn.close()

    return render_template("players.html", rows=rows)


@app.route("/teams")
def teams():
    conn = get_db_connection()

    rows = conn.execute("""
        SELECT * FROM Team
    """).fetchall()

    conn.close()

    return render_template("teams.html", rows=rows)


@app.route("/matches")
def matches():
    conn = get_db_connection()

    rows = conn.execute("""
        SELECT * FROM Match
        ORDER BY match_id
    """).fetchall()

    conn.close()

    return render_template("matches.html", rows=rows)

@app.route("/playerstat")

def player_statistics():
    conn = get_db_connection()

    rows = conn.execute("""
        SELECT
            Player.player_id,
            Player.first_name,
            Player.last_name,
            WorldCup.worldcup_year,
            PlayerStatistic.goals,
            PlayerStatistic.assists,
            PlayerStatistic.appearances
        FROM PlayerStatistic
        JOIN Player
            ON PlayerStatistic.player_id = Player.player_id
        JOIN WorldCup
            ON PlayerStatistic.world_cup_id = WorldCup.world_cup_id
        ORDER BY Player.last_name
    """).fetchall()

    conn.close()
    return render_template("playerstat.html", rows=rows)


if __name__ == "__main__":
    app.run(debug=True)

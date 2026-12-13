import sqlite3
from flask import Flask, render_template, jsonify

app = Flask(__name__)

DATABASE = "fifa.db"

flag_codes= {
    "USA": "us", "MEX": "mx", "CAN": "ca", "ARG": "ar", "BRA": "br",
    "COL": "co", "ECU": "ec", "PAR": "py", "URU": "uy", "CHL": "cl",
    "BOL": "bo", "PER": "pe", "CRI": "cr", "CUB": "cu", "HAI": "ht",
    "HND": "hn", "SLV": "sv", "PAN": "pa", "JAM": "jm", "TTO": "tt",
    "CUW": "cw", "AUT": "at", "BEL": "be", "BIH": "ba", "CRO": "hr",
    "CZE": "cz", "DNK": "dk", "ENG": "gb-eng", "FRA": "fr", "GER": "de",
    "GRC": "gr", "HUN": "hu", "ISL": "is", "ITA": "it", "NED": "nl",
    "NOR": "no", "POL": "pl", "POR": "pt", "IRL": "ie", "ROU": "ro",
    "RUS": "ru", "SCO": "gb-sct", "SRB": "rs", "SVK": "sk", "SVN": "si",
    "ESP": "es", "SWE": "se", "SUI": "ch", "TUR": "tr", "UKR": "ua",
    "WAL": "gb-wls", "NIR": "gb-nir", "ALG": "dz", "AGO": "ao", "CMR": "cm",
    "CPV": "cv", "COD": "cd", "CIV": "ci", "EGY": "eg", "GHA": "gh",
    "MAR": "ma", "NGA": "ng", "SEN": "sn", "RSA": "za", "TUN": "tn",
    "TGO": "tg", "AUS": "au", "CHN": "cn", "IRN": "ir", "IRQ": "iq",
    "JPN": "jp", "JOR": "jo", "KOR": "kr", "PRK": "kp", "KSA": "sa",
    "QAT": "qa", "ARE": "ae", "UZB": "uz", "ISR": "il", "NZL": "nz",
    "URS": "su", "YUG": "rs", "TCH": "cz", "DDR": "de", "FRG": "de",
    "ZAI": "cd", "INP": "id", "SCG": "rs", "KWT": "kw", "BGR": "bg",
    "DEU": "de", "CSK": "cz"

} 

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
        SELECT WorldCup.*,
               Team.team_name AS winner_name
        FROM WorldCup
        LEFT JOIN Team
        ON WorldCup.winner_team_id = Team.team_id
        ORDER BY WorldCup.worldcup_year DESC
    """).fetchall()

    conn.close()

    return render_template("worldcup.html", rows=rows)


@app.route("/worldcup/<int:year>")
def tournament_details(year):
    conn = get_db_connection()

    tournament = conn.execute("""
        SELECT WorldCup.*,
               Team.team_name AS winner_name
        FROM WorldCup
        LEFT JOIN Team
        ON WorldCup.winner_team_id = Team.team_id
        WHERE WorldCup.worldcup_year = ?
    """, (year,)).fetchone()

    if tournament is None:
        conn.close()
        return "Tournament not found", 404

    matches = conn.execute("""
        SELECT Match.*,
               home.team_name AS home_team,
               away.team_name AS away_team
        FROM Match
        JOIN Team AS home
        ON Match.home_team_id = home.team_id
        JOIN Team AS away
        ON Match.away_team_id = away.team_id
        WHERE Match.world_cup_id = ?
    """, (tournament["world_cup_id"],)).fetchall()

    conn.close()

    return render_template(
        "tournament_details.html",
        tournament=tournament,
        matches=matches
    )


@app.route("/players")
def players():
    conn = get_db_connection()

    rows = conn.execute("""
        SELECT Player.*,
               Team.team_name,
               Team.fifa_code,
               Team.confederation
        FROM Player
        LEFT JOIN Team
        ON Player.team_id = Team.team_id
        ORDER BY Player.first_name, Player.last_name
    """).fetchall()

    conn.close()

    return render_template(
        "players.html",
        rows=rows,
        flag_codes=flag_codes
    )

@app.route("/players/<int:player_id>")
def player_details(player_id):
    conn = get_db_connection()

    player = conn.execute("""
        SELECT Player.*,
               Team.team_name,
               Team.fifa_code,
               Team.confederation
        FROM Player
        LEFT JOIN Team
        ON Player.team_id = Team.team_id
        WHERE Player.player_id = ?
    """, (player_id,)).fetchone()

    if player is None:
        conn.close()
        return "Player not found", 404

    stats = conn.execute("""
        SELECT PlayerStatistic.*,
               WorldCup.worldcup_year
        FROM PlayerStatistic
        JOIN WorldCup
        ON PlayerStatistic.world_cup_id = WorldCup.world_cup_id
        WHERE PlayerStatistic.player_id = ?
        ORDER BY WorldCup.worldcup_year DESC
    """, (player_id,)).fetchall()

    conn.close()

    return render_template(
        "player_details.html",
        player=player,
        stats=stats,
        flag_codes=flag_codes
    )


@app.route("/teams")
def teams():
    conn = get_db_connection()

    rows = conn.execute("""
        SELECT
            Team.*,
            (
                SELECT COUNT(*)
                FROM WorldCup
                WHERE WorldCup.winner_team_id = Team.team_id
            ) AS titles,
            (
                SELECT MAX(WorldCup.worldcup_year)
                FROM WorldCup
                WHERE WorldCup.winner_team_id = Team.team_id
            ) AS last_won
        FROM Team
    """).fetchall()

    conn.close()

    return render_template("teams.html", rows=rows, flag_codes=flag_codes)

@app.route("/teams/<int:team_id>")
def team_details(team_id):
    conn = get_db_connection()

    team = conn.execute("""
        SELECT
            Team.*,
            (
                SELECT COUNT(*)
                FROM WorldCup
                WHERE WorldCup.winner_team_id = Team.team_id
            ) AS titles,
            (
                SELECT MAX(WorldCup.worldcup_year)
                FROM WorldCup
                WHERE WorldCup.winner_team_id = Team.team_id
            ) AS last_won
        FROM Team
        WHERE Team.team_id = ?
    """, (team_id,)).fetchone()

    conn.close()

    if team is None:
        return "Team not found", 404

    return render_template(
        "team_details.html",
        team=team,
        flag_codes=flag_codes
    )

@app.route("/matches")
def matches():
    conn = get_db_connection()

    rows = conn.execute("""
        SELECT Match.*,
               WorldCup.worldcup_year,
               home.team_name AS home_team,
               home.fifa_code AS home_code,
               away.team_name AS away_team,
               away.fifa_code AS away_code
        FROM Match
        LEFT JOIN WorldCup
            ON Match.world_cup_id = WorldCup.world_cup_id
        LEFT JOIN Team AS home
            ON Match.home_team_id = home.team_id
        LEFT JOIN Team AS away
            ON Match.away_team_id = away.team_id
        ORDER BY WorldCup.worldcup_year DESC, Match.match_id
    """).fetchall()

    conn.close()

    return render_template(
        "matches.html",
        rows=rows,
        flag_codes=flag_codes
    )



@app.route("/playerstat/<int:player_id>")
def player_statistics(player_id):
    conn = get_db_connection()

    rows = conn.execute("""
        SELECT
            Player.player_id,
            Player.first_name,
            Player.last_name,
            Player.player_position,
            Team.team_name,
            Team.fifa_code,
            WorldCup.worldcup_year,
            COALESCE(PlayerStatistic.goals, 0) AS goals,
            COALESCE(PlayerStatistic.assists, 0) AS assists,
            COALESCE(PlayerStatistic.appearances, 0) AS appearances
        FROM PlayerStatistic
        JOIN Player
            ON PlayerStatistic.player_id = Player.player_id
        LEFT JOIN Team
            ON Player.team_id = Team.team_id
        JOIN WorldCup
            ON PlayerStatistic.world_cup_id = WorldCup.world_cup_id
        WHERE Player.player_id = ?
        ORDER BY WorldCup.worldcup_year DESC
    """, (player_id,)).fetchall()

    conn.close()

    return render_template(
        "playerstat.html",
        rows=rows,
        flag_codes=flag_codes
    )

# RESTful API endpoints

@app.route("/api/teams", methods=["GET"])
def api_teams():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM Team").fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])


@app.route("/api/players", methods=["GET"])
def api_players():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM Player").fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])


@app.route("/api/worldcups", methods=["GET"])
def api_worldcups():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM WorldCup").fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])


@app.route("/api/matches", methods=["GET"])
def api_matches():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM Match").fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])


@app.route("/api/statistics", methods=["GET"])
def api_statistics():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM PlayerStatistic").fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

if __name__ == "__main__":
    app.run(debug=True)

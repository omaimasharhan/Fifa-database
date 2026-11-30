PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS Team (
    team_id INTEGER PRIMARY KEY AUTOINCREMENT,
    team_name TEXT NOT NULL UNIQUE,
    fifa_code TEXT,
    confederation TEXT,
    fifa_ranking INTEGER
);

CREATE TABLE IF NOT EXISTS WorldCup (
    world_cup_id INTEGER PRIMARY KEY AUTOINCREMENT,
    worldcup_year INTEGER NOT NULL UNIQUE,
    host_country TEXT NOT NULL,
    winner_team_id INTEGER,
    FOREIGN KEY (winner_team_id) REFERENCES Team(team_id)
);

CREATE TABLE IF NOT EXISTS Player (
    player_id INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id INTEGER,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    height_cm INTEGER,
    player_position TEXT,
    date_of_birth TEXT,
    FOREIGN KEY (team_id) REFERENCES Team(team_id)
);

CREATE TABLE IF NOT EXISTS Match (
    match_id INTEGER PRIMARY KEY AUTOINCREMENT,
    world_cup_id INTEGER NOT NULL,
    home_team_id INTEGER NOT NULL,
    away_team_id INTEGER NOT NULL,
    home_score INTEGER NOT NULL,
    away_score INTEGER NOT NULL,
    match_location TEXT,
    match_stage TEXT,
    FOREIGN KEY (world_cup_id) REFERENCES WorldCup(world_cup_id),
    FOREIGN KEY (home_team_id) REFERENCES Team(team_id),
    FOREIGN KEY (away_team_id) REFERENCES Team(team_id)
);

CREATE TABLE IF NOT EXISTS PlayerStatistic (
    player_id INTEGER,
    world_cup_id INTEGER,
    goals INTEGER DEFAULT 0,
    assists INTEGER DEFAULT 0,
    appearances INTEGER DEFAULT 0,
    PRIMARY KEY (player_id, world_cup_id),
    FOREIGN KEY (player_id) REFERENCES Player(player_id),
    FOREIGN KEY (world_cup_id) REFERENCES WorldCup(world_cup_id)
);



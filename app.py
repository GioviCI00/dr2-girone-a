import os

import json

import sqlite3

import datetime

from functools import wraps

from flask import Flask, render_template_string, request, redirect, url_for, session, flash, jsonify



app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY", "basket_stats_super_secret_key_2026")

DB_PATH = "basket_stats.db"



ADMIN_USER = "admin"

ADMIN_PASS = "basket2026"



# ==============================================================================

# DATABASE SETUP & MIGRATION

# ==============================================================================

def get_db():

    conn = sqlite3.connect(DB_PATH)

    conn.row_factory = sqlite3.Row

    return conn



def init_db():

    conn = get_db()

    c = conn.cursor()



    c.execute('''

        CREATE TABLE IF NOT EXISTS teams (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            name TEXT UNIQUE NOT NULL,

            short_name TEXT,

            coach TEXT,

            logo_color TEXT DEFAULT '#e65100'

        )

    ''')



    c.execute('''

        CREATE TABLE IF NOT EXISTS players (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            team_id INTEGER NOT NULL,

            number TEXT NOT NULL,

            name TEXT NOT NULL,

            role TEXT DEFAULT '',

            FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE,

            UNIQUE(team_id, number, name)

        )

    ''')



    c.execute('''

        CREATE TABLE IF NOT EXISTS games (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            match_day INTEGER DEFAULT 1,

            date TEXT NOT NULL,

            home_team_id INTEGER NOT NULL,

            away_team_id INTEGER NOT NULL,

            home_score INTEGER DEFAULT 0,

            away_score INTEGER DEFAULT 0,

            played INTEGER DEFAULT 0,

            notes TEXT DEFAULT '',

            FOREIGN KEY (home_team_id) REFERENCES teams(id),

            FOREIGN KEY (away_team_id) REFERENCES teams(id)

        )

    ''')



    c.execute('''

        CREATE TABLE IF NOT EXISTS boxscores (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            game_id INTEGER NOT NULL,

            team_id INTEGER NOT NULL,

            player_number TEXT NOT NULL,

            player_name TEXT NOT NULL,

            starter INTEGER DEFAULT 0,

            minutes INTEGER DEFAULT 0,

            points INTEGER DEFAULT 0,

            fg2_made INTEGER DEFAULT 0,

            fg3_made INTEGER DEFAULT 0,

            ft_made INTEGER DEFAULT 0,

            ft_att INTEGER DEFAULT 0,

            fouls INTEGER DEFAULT 0,

            FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE,

            FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE

        )

    ''')



    # Migrazione sicura per assicurare che player_number e number siano gestiti come TEXT (0 e 00 distinti)

    try:

        c.execute("SELECT typeof(player_number) FROM boxscores LIMIT 1")

        row = c.fetchone()

        if row and row[0] == 'integer':

            c.execute("ALTER TABLE boxscores RENAME TO boxscores_old")

            c.execute('''

                CREATE TABLE boxscores (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    game_id INTEGER NOT NULL,

                    team_id INTEGER NOT NULL,

                    player_number TEXT NOT NULL,

                    player_name TEXT NOT NULL,

                    starter INTEGER DEFAULT 0,

                    minutes INTEGER DEFAULT 0,

                    points INTEGER DEFAULT 0,

                    fg2_made INTEGER DEFAULT 0,

                    fg3_made INTEGER DEFAULT 0,

                    ft_made INTEGER DEFAULT 0,

                    ft_att INTEGER DEFAULT 0,

                    fouls INTEGER DEFAULT 0,

                    FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE,

                    FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE

                )

            ''')

            c.execute('''

                INSERT INTO boxscores (id, game_id, team_id, player_number, player_name, starter, minutes, points, fg2_made, fg3_made, ft_made, ft_att, fouls)

                SELECT id, game_id, team_id, CAST(player_number AS TEXT), player_name, starter, minutes, points, fg2_made, fg3_made, ft_made, ft_att, fouls

                FROM boxscores_old

            ''')

            c.execute("DROP TABLE boxscores_old")

    except Exception:

        pass



    conn.commit()

    conn.close()



init_db()



# ==============================================================================

# HELPERS & SORTING

# ==============================================================================

def jersey_sort_key(num_str):

    """

    Ordina correttamente i numeri di maglia del basket:

    '0' viene prima di '00', poi '1', '2', ..., '99', poi eventuali stringhe non numeriche.

    """

    s = str(num_str).strip() if num_str is not None else ""

    if s == "0":

        return (0, 0, s)

    if s == "00":

        return (0, 1, s)

    if s.isdigit():

        return (1, int(s), s)

    return (2, 999, s)



def normalize_jersey_number(raw_val):

    """

    Preserva '0' e '00' come stringhe distinte. Rimuove spazi inutili.

    """

    if raw_val is None:

        return "0"

    s = str(raw_val).strip()

    if s == "":

        return "0"

    if s == "00":

        return "00"

    if s == "0":

        return "0"

    # Se qualcuno scrive "04", lo normalizziamo a "4", ma lasciamo intatto "00"

    if s.isdigit():

        return str(int(s))

    return s



def login_required(f):

    @wraps(f)

    def decorated_function(*args, **kwargs):

        if not session.get("logged_in"):

            flash("Accesso richiesto per modificare i dati.", "warning")

            return redirect(url_for("login", next=request.url))

        return f(*args, **kwargs)

    return decorated_function



def sync_player_to_roster(conn, team_id, number_str, name_str):

    """

    Aggiorna/inserisce automaticamente il giocatore nel roster storico della squadra

    ogni volta che viene salvato in un tabellino.

    """

    clean_num = normalize_jersey_number(number_str)

    clean_name = name_str.strip()

    if not clean_name:

        return

    c = conn.cursor()

    c.execute(

        "SELECT id FROM players WHERE team_id = ? AND number = ? AND LOWER(name) = LOWER(?)",

        (team_id, clean_num, clean_name)

    )

    existing = c.fetchone()

    if not existing:

        c.execute(

            "INSERT OR IGNORE INTO players (team_id, number, name) VALUES (?, ?, ?)",

            (team_id, clean_num, clean_name)

        )



def get_team_historical_roster(conn, team_id):

    """

    Restituisce l'elenco univoco dei giocatori (numero e nome) che appartengono al roster

    o che hanno giocato almeno una partita con la squadra.

    """

    c = conn.cursor()

    roster_map = {}



    # 1. Dalla tabella players

    c.execute("SELECT number, name, role FROM players WHERE team_id = ?", (team_id,))

    for r in c.fetchall():

        num = normalize_jersey_number(r["number"])

        key = (num, r["name"].strip().lower())

        roster_map[key] = {

            "number": num,

            "name": r["name"].strip(),

            "role": r["role"] or "",

            "games_played": 0

        }



    # 2. Dallo storico boxscores (così include anche chi era stato inserito solo nei tabellini)

    c.execute("""

        SELECT player_number, player_name, COUNT(DISTINCT game_id) as gp

        FROM boxscores

        WHERE team_id = ?

        GROUP BY player_number, LOWER(player_name)

    """, (team_id,))

    for r in c.fetchall():

        num = normalize_jersey_number(r["player_number"])

        name = r["player_name"].strip()

        key = (num, name.lower())

        if key in roster_map:

            roster_map[key]["games_played"] = r["gp"]

        else:

            roster_map[key] = {

                "number": num,

                "name": name,

                "role": "",

                "games_played": r["gp"]

            }



    roster_list = list(roster_map.values())

    roster_list.sort(key=lambda x: (jersey_sort_key(x["number"]), x["name"].lower()))

    return roster_list



def compute_standings(conn):

    c = conn.cursor()

    c.execute("SELECT * FROM teams ORDER BY name ASC")

    teams = c.fetchall()



    standings = {}

    for t in teams:

        standings[t["id"]] = {

            "team_id": t["id"],

            "name": t["name"],

            "short_name": t["short_name"] or t["name"][:3].upper(),

            "logo_color": t["logo_color"] or "#e65100",

            "played": 0,

            "won": 0,

            "lost": 0,

            "points_table": 0,

            "pf": 0,

            "pa": 0,

            "diff": 0

        }



    c.execute("SELECT * FROM games WHERE played = 1")

    games = c.fetchall()

    for g in games:

        hid = g["home_team_id"]

        aid = g["away_team_id"]

        hs = g["home_score"]

        as_ = g["away_score"]

        if hid in standings and aid in standings:

            standings[hid]["played"] += 1

            standings[aid]["played"] += 1

            standings[hid]["pf"] += hs

            standings[hid]["pa"] += as_

            standings[aid]["pf"] += as_

            standings[aid]["pa"] += hs

            if hs > as_:

                standings[hid]["won"] += 1

                standings[hid]["points_table"] += 2

                standings[aid]["lost"] += 1

            elif as_ > hs:

                standings[aid]["won"] += 1

                standings[aid]["points_table"] += 2

                standings[hid]["lost"] += 1



    res = list(standings.values())

    for r in res:

        r["diff"] = r["pf"] - r["pa"]

    res.sort(key=lambda x: (-x["points_table"], -x["won"], -x["diff"], -x["pf"], x["name"]))

    return res



def aggregate_player_stats(conn, team_id=None):

    """

    Calcola le statistiche aggregate dei giocatori esclusivamente dai dati reali:

    numero, nome, squadra, partite, quintetto base, minuti, punti,

    tiri da 2 realizzati, tiri da 3 realizzati, tiri liberi realizzati/tentati, falli.

    """

    c = conn.cursor()

    query = """

        SELECT 

            b.team_id,

            t.name as team_name,

            t.logo_color as team_color,

            b.player_number,

            b.player_name,

            COUNT(b.id) as gp,

            SUM(b.starter) as gs,

            SUM(b.minutes) as min_tot,

            SUM(b.points) as pts_tot,

            SUM(b.fg2_made) as fg2_tot,

            SUM(b.fg3_made) as fg3_tot,

            SUM(b.ft_made) as ftm_tot,

            SUM(b.ft_att) as fta_tot,

            SUM(b.fouls) as fouls_tot

        FROM boxscores b

        JOIN teams t ON b.team_id = t.id

        JOIN games g ON b.game_id = g.id

        WHERE g.played = 1

    """

    params = []

    if team_id is not None:

        query += " AND b.team_id = ?"

        params.append(team_id)



    query += " GROUP BY b.team_id, b.player_number, LOWER(b.player_name)"

    c.execute(query, params)

    rows = c.fetchall()



    stats = []

    for r in rows:

        gp = r["gp"] or 0

        if gp == 0:

            continue

        gs = r["gs"] or 0

        min_tot = r["min_tot"] or 0

        pts_tot = r["pts_tot"] or 0

        fg2_tot = r["fg2_tot"] or 0

        fg3_tot = r["fg3_tot"] or 0

        ftm_tot = r["ftm_tot"] or 0

        fta_tot = r["fta_tot"] or 0

        fouls_tot = r["fouls_tot"] or 0



        ft_pct = round((ftm_tot / fta_tot) * 100, 1) if fta_tot > 0 else 0.0

        pts_avg = round(pts_tot / gp, 1)

        min_avg = round(min_tot / gp, 1)

        fg2_avg = round(fg2_tot / gp, 1)

        fg3_avg = round(fg3_tot / gp, 1)

        ftm_avg = round(ftm_tot / gp, 1)

        fta_avg = round(fta_tot / gp, 1)

        fouls_avg = round(fouls_tot / gp, 1)

        pts_per_min = round(pts_tot / min_tot, 2) if min_tot > 0 else 0.0



        num_clean = normalize_jersey_number(r["player_number"])

        stats.append({

            "team_id": r["team_id"],

            "team_name": r["team_name"],

            "team_color": r["team_color"] or "#e65100",

            "number": num_clean,

            "name": r["player_name"],

            "gp": gp,

            "gs": gs,

            "min_tot": min_tot,

            "min_avg": min_avg,

            "pts_tot": pts_tot,

            "pts_avg": pts_avg,

            "fg2_tot": fg2_tot,

            "fg2_avg": fg2_avg,

            "fg3_tot": fg3_tot,

            "fg3_avg": fg3_avg,

            "ftm_tot": ftm_tot,

            "fta_tot": fta_tot,

            "ftm_avg": ftm_avg,

            "fta_avg": fta_avg,

            "ft_pct": ft_pct,

            "fouls_tot": fouls_tot,

            "fouls_avg": fouls_avg,

            "pts_per_min": pts_per_min

        })



    return stats



def compute_scouting_lineups_and_insights(conn, team_id=None):

    """

    Calcola analisi avanzate di scouting basate sui tabellini inseriti:

    - Quintetto Base Tipo (i 5 giocatori con più partenze in quintetto per squadra)

    - Quintetto Più Prolifico (la combinazione di 5 titolari che ha realizzato più punti combinati / media punti)

    - Miglior Sesto Uomo (giocatore con maggior impatto punti partendo prevalentemente dalla panchina)

    - Distribuzione offensiva (Punti da 2, Punti da 3, Punti da Tiri Liberi)

    """

    c = conn.cursor()

    teams_query = "SELECT * FROM teams"

    params = []

    if team_id:

        teams_query += " WHERE id = ?"

        params.append(team_id)

    teams_query += " ORDER BY name ASC"

    c.execute(teams_query, params)

    teams = c.fetchall()



    team_insights = []



    for t in teams:

        tid = t["id"]

        # Tutte le partite giocate dalla squadra

        c.execute("""

            SELECT g.id, g.home_team_id, g.away_team_id, g.home_score, g.away_score

            FROM games g

            WHERE g.played = 1 AND (g.home_team_id = ? OR g.away_team_id = ?)

        """, (tid, tid))

        games = c.fetchall()

        if not games:

            continue



        # Statistiche giocatori della squadra

        p_stats = aggregate_player_stats(conn, tid)

        if not p_stats:

            continue



        # 1. Quintetto Base Tipo (ordinato per partenze in quintetto GS, poi minuti)

        starters_sorted = sorted(p_stats, key=lambda x: (-x["gs"], -x["min_tot"], -x["pts_tot"]))

        typical_starting_five = starters_sorted[:5]



        # 2. Analisi Quintetti Partita per Partita (Combinazioni di 5 starter nella stessa gara)

        lineup_combos = {}

        total_pts_2 = 0

        total_pts_3 = 0

        total_pts_ft = 0

        starter_pts_total = 0

        bench_pts_total = 0



        for g in games:

            gid = g["id"]

            team_game_score = g["home_score"] if g["home_team_id"] == tid else g["away_score"]

            c.execute("""

                SELECT player_number, player_name, starter, points, fg2_made, fg3_made, ft_made

                FROM boxscores

                WHERE game_id = ? AND team_id = ?

            """, (gid, tid))

            rows = c.fetchall()



            starters_in_game = []

            game_starters_pts = 0

            for r in rows:

                num = normalize_jersey_number(r["player_number"])

                pts = r["points"] or 0

                total_pts_2 += (r["fg2_made"] or 0) * 2

                total_pts_3 += (r["fg3_made"] or 0) * 3

                total_pts_ft += (r["ft_made"] or 0)

                if r["starter"] == 1:

                    starters_in_game.append((num, r["player_name"].strip()))

                    starter_pts_total += pts

                    game_starters_pts += pts

                else:

                    bench_pts_total += pts



            if len(starters_in_game) == 5:

                starters_in_game.sort(key=lambda x: (jersey_sort_key(x[0]), x[1].lower()))

                combo_key = tuple(starters_in_game)

                if combo_key not in lineup_combos:

                    lineup_combos[combo_key] = {

                        "players": [{"number": p[0], "name": p[1]} for p in starters_in_game],

                        "games": 0,

                        "starters_pts": 0,

                        "team_pts": 0

                    }

                lineup_combos[combo_key]["games"] += 1

                lineup_combos[combo_key]["starters_pts"] += game_starters_pts

                lineup_combos[combo_key]["team_pts"] += team_game_score



        most_prolific_lineup = None

        if lineup_combos:

            combos_list = list(lineup_combos.values())

            for cb in combos_list:

                cb["avg_starters_pts"] = round(cb["starters_pts"] / cb["games"], 1)

                cb["avg_team_pts"] = round(cb["team_pts"] / cb["games"], 1)

            # Ordina per media punti prodotti dal quintetto (e totale punti)

            combos_list.sort(key=lambda x: (-x["avg_starters_pts"], -x["starters_pts"], -x["games"]))

            most_prolific_lineup = combos_list[0]



        # 3. Miglior Sesto Uomo (partito in panchina in più del 50% delle gare giocate, almeno 1 gara)

        bench_candidates = [p for p in p_stats if (p["gp"] - p["gs"]) >= (p["gp"] / 2) and p["gp"] >= 1]

        bench_candidates.sort(key=lambda x: (-x["pts_avg"], -x["pts_tot"]))

        best_sixth_man = bench_candidates[0] if bench_candidates else None



        # 4. Percentuali distribuzione offensiva

        tot_scored_from_shots = total_pts_2 + total_pts_3 + total_pts_ft

        pct_2pt = round((total_pts_2 / tot_scored_from_shots) * 100, 1) if tot_scored_from_shots > 0 else 0

        pct_3pt = round((total_pts_3 / tot_scored_from_shots) * 100, 1) if tot_scored_from_shots > 0 else 0

        pct_ft = round((total_pts_ft / tot_scored_from_shots) * 100, 1) if tot_scored_from_shots > 0 else 0



        tot_sb = starter_pts_total + bench_pts_total

        pct_starters = round((starter_pts_total / tot_sb) * 100, 1) if tot_sb > 0 else 0

        pct_bench = round((bench_pts_total / tot_sb) * 100, 1) if tot_sb > 0 else 0



        team_insights.append({

            "team_id": tid,

            "team_name": t["name"],

            "team_color": t["logo_color"] or "#e65100",

            "games_count": len(games),

            "typical_starting_five": typical_starting_five,

            "most_prolific_lineup": most_prolific_lineup,

            "best_sixth_man": best_sixth_man,

            "pct_2pt": pct_2pt,

            "pct_3pt": pct_3pt,

            "pct_ft": pct_ft,

            "pct_starters": pct_starters,

            "pct_bench": pct_bench,

            "starter_pts_total": starter_pts_total,

            "bench_pts_total": bench_pts_total

        })



    return team_insights



# ==============================================================================

# HTML TEMPLATES (SINGLE-FILE EMBEDDED UI)

# ==============================================================================

BASE_LAYOUT = """

<!DOCTYPE html>

<html lang="it">

<head>

    <meta charset="UTF-8">

    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>{{ title }} - Basket League Stats</title>

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.1/font/bootstrap-icons.css" rel="stylesheet">

    <style>

        :root {

            --primary-orange: #e65100;

            --dark-bg: #12161f;

            --card-bg: #1c222f;

            --border-color: #2d3648;

            --text-muted: #94a3b8;

        }

        body {

            background-color: #f1f5f9;

            color: #1e293b;

            font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;

        }

        .navbar {

            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);

            border-bottom: 3px solid var(--primary-orange);

        }

        .navbar-brand {

            font-weight: 800;

            letter-spacing: 0.5px;

            color: #fff !important;

        }

        .nav-link {

            color: #cbd5e1 !important;

            font-weight: 500;

            transition: all 0.2s;

        }

        .nav-link:hover, .nav-link.active {

            color: #ff9800 !important;

        }

        .card {

            border: none;

            border-radius: 12px;

            box-shadow: 0 4px 12px rgba(0,0,0,0.05);

            margin-bottom: 1.5rem;

        }

        .card-header {

            background-color: #fff;

            border-bottom: 1px solid #e2e8f0;

            font-weight: 700;

            border-radius: 12px 12px 0 0 !important;

            padding: 1rem 1.25rem;

        }

        .jersey-badge {

            display: inline-flex;

            align-items: center;

            justify-content: center;

            min-width: 32px;

            height: 28px;

            padding: 0 6px;

            border-radius: 6px;

            background-color: #1e293b;

            color: #fff;

            font-weight: 700;

            font-size: 0.85rem;

            font-variant-numeric: tabular-nums;

        }

        .starter-star {

            color: #f59e0b;

            font-weight: bold;

        }

        .table th {

            font-size: 0.78rem;

            text-transform: uppercase;

            letter-spacing: 0.4px;

            color: #475569;

            background-color: #f8fafc;

            white-space: nowrap;

        }

        .table td {

            vertical-align: middle;

            font-size: 0.9rem;

        }

        .btn-orange {

            background-color: var(--primary-orange);

            color: white;

            border: none;

        }

        .btn-orange:hover {

            background-color: #bf360c;

            color: white;

        }

        .stat-pill {

            background: #f8fafc;

            border: 1px solid #e2e8f0;

            border-radius: 8px;

            padding: 10px 14px;

        }

        .team-dot {

            display: inline-block;

            width: 12px;

            height: 12px;

            border-radius: 50%;

            margin-right: 6px;

        }

    </style>

</head>

<body>

    <nav class="navbar navbar-expand-lg navbar-dark sticky-top mb-4">

        <div class="container">

            <a class="navbar-brand" href="{{ url_for('index') }}">

                <i class="bi bi-dribbble text-warning me-2"></i>BASKET STATS PRO

            </a>

            <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNav">

                <span class="navbar-toggler-icon"></span>

            </button>

            <div class="collapse navbar-collapse" id="navbarNav">

                <ul class="navbar-nav me-auto">

                    <li class="nav-item">

                        <a class="nav-link {% if active_page == 'home' %}active{% endif %}" href="{{ url_for('index') }}">

                            <i class="bi bi-trophy me-1"></i>Classifica & Risultati

                        </a>

                    </li>

                    <li class="nav-item">

                        <a class="nav-link {% if active_page == 'teams' %}active{% endif %}" href="{{ url_for('teams_list') }}">

                            <i class="bi bi-people me-1"></i>Squadre & Roster

                        </a>

                    </li>

                    <li class="nav-item">

                        <a class="nav-link {% if active_page == 'scouting' %}active{% endif %}" href="{{ url_for('scouting') }}">

                            <i class="bi bi-graph-up-arrow me-1"></i>Scouting & Quintetti

                        </a>

                    </li>

                    {% if session.get('logged_in') %}

                    <li class="nav-item">

                        <a class="nav-link {% if active_page == 'admin' %}active{% endif %}" href="{{ url_for('admin_dashboard') }}">

                            <i class="bi bi-sliders me-1"></i>Gestione Partite / Tabellini

                        </a>

                    </li>

                    {% endif %}

                </ul>

                <div class="d-flex">

                    {% if session.get('logged_in') %}

                        <a href="{{ url_for('logout') }}" class="btn btn-outline-light btn-sm">

                            <i class="bi bi-box-arrow-right me-1"></i>Esci

                        </a>

                    {% else %}

                        <a href="{{ url_for('login') }}" class="btn btn-orange btn-sm">

                            <i class="bi bi-lock-fill me-1"></i>Area Admin

                        </a>

                    {% endif %}

                </div>

            </div>

        </div>

    </nav>



    <div class="container pb-5">

        {% with messages = get_flashed_messages(with_categories=true) %}

            {% if messages %}

                {% for category, message in messages %}

                    <div class="alert alert-{{ category }} alert-dismissible fade show" role="alert">

                        {{ message }}

                        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>

                    </div>

                {% endfor %}

            {% endif %}

        {% endwith %}



        {{ content | safe }}

    </div>



    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>

</body>

</html>

"""



# ==============================================================================

# ROUTES: PUBLIC VIEWS

# ==============================================================================

@app.route("/")

def index():

    conn = get_db()

    standings = compute_standings(conn)

    c = conn.cursor()

    c.execute("""

        SELECT g.*, ht.name as home_name, ht.logo_color as home_color,

               at.name as away_name, at.logo_color as away_color

        FROM games g

        JOIN teams ht ON g.home_team_id = ht.id

        JOIN teams at ON g.away_team_id = at.id

        ORDER BY g.match_day DESC, g.date DESC, g.id DESC

    """)

    games = c.fetchall()

    conn.close()



    inner = render_template_string("""

    <div class="row">

        <div class="col-lg-5">

            <div class="card">

                <div class="card-header d-flex justify-content-between align-items-center">

                    <span><i class="bi bi-list-ol me-2 text-warning"></i>Classifica Campionato</span>

                </div>

                <div class="table-responsive">

                    <table class="table table-hover mb-0">

                        <thead>

                            <tr>

                                <th>#</th>

                                <th>Squadra</th>

                                <th class="text-center">PT</th>

                                <th class="text-center">G</th>

                                <th class="text-center">V</th>

                                <th class="text-center">P</th>

                                <th class="text-center">Diff</th>

                            </tr>

                        </thead>

                        <tbody>

                            {% for row in standings %}

                            <tr>

                                <td class="fw-bold">{{ loop.index }}</td>

                                <td>

                                    <span class="team-dot" style="background-color: {{ row.logo_color }};"></span>

                                    <a href="{{ url_for('team_detail', team_id=row.team_id) }}" class="text-decoration-none text-dark fw-semibold">

                                        {{ row.name }}

                                    </a>

                                </td>

                                <td class="text-center fw-bold text-primary">{{ row.points_table }}</td>

                                <td class="text-center">{{ row.played }}</td>

                                <td class="text-center text-success fw-semibold">{{ row.won }}</td>

                                <td class="text-center text-danger">{{ row.lost }}</td>

                                <td class="text-center">{{ "%+d"|format(row.diff) }}</td>

                            </tr>

                            {% else %}

                            <tr><td colspan="7" class="text-center text-muted py-4">Nessuna squadra registrata.</td></tr>

                            {% endfor %}

                        </tbody>

                    </table>

                </div>

            </div>

        </div>



        <div class="col-lg-7">

            <div class="card">

                <div class="card-header d-flex justify-content-between align-items-center">

                    <span><i class="bi bi-calendar-event me-2 text-warning"></i>Calendario & Tabellini Partite</span>

                    {% if session.get('logged_in') %}

                    <a href="{{ url_for('admin_dashboard') }}" class="btn btn-sm btn-orange">

                        <i class="bi bi-plus-lg"></i> Nuova / Modifica

                    </a>

                    {% endif %}

                </div>

                <div class="list-group list-group-flush">

                    {% for g in games %}

                    <div class="list-group-item p-3">

                        <div class="d-flex justify-content-between align-items-center mb-1">

                            <span class="badge bg-secondary">Giornata {{ g.match_day }} &bull; {{ g.date }}</span>

                            <div>

                                {% if g.played %}

                                    <a href="{{ url_for('game_detail', game_id=g.id) }}" class="btn btn-sm btn-outline-primary">

                                        <i class="bi bi-file-earmark-spreadsheet me-1"></i>Vedi Tabellino

                                    </a>

                                {% else %}

                                    <span class="badge bg-light text-dark border">Da disputare</span>

                                {% endif %}

                                {% if session.get('logged_in') %}

                                    <a href="{{ url_for('edit_boxscore', game_id=g.id) }}" class="btn btn-sm btn-outline-warning ms-1" title="Inserisci/Modifica Tabellino">

                                        <i class="bi bi-pencil-square"></i>

                                    </a>

                                {% endif %}

                            </div>

                        </div>

                        <div class="d-flex justify-content-between align-items-center mt-2">

                            <div class="fw-bold fs-6" style="width: 42%;">

                                <span class="team-dot" style="background-color: {{ g.home_color }};"></span>{{ g.home_name }}

                            </div>

                            <div class="text-center fw-bolder fs-5 px-2 py-1 rounded bg-light border" style="min-width: 95px;">

                                {% if g.played %}

                                    {{ g.home_score }} - {{ g.away_score }}

                                {% else %}

                                    vs

                                {% endif %}

                            </div>

                            <div class="fw-bold fs-6 text-end" style="width: 42%;">

                                {{ g.away_name }}<span class="team-dot ms-2 me-0" style="background-color: {{ g.away_color }};"></span>

                            </div>

                        </div>

                    </div>

                    {% else %}

                    <div class="p-4 text-center text-muted">Nessuna partita presente nel calendario.</div>

                    {% endfor %}

                </div>

            </div>

        </div>

    </div>

    """, standings=standings, games=games)



    return render_template_string(BASE_LAYOUT, title="Home", active_page="home", content=inner)



@app.route("/game/<int:game_id>")

def game_detail(game_id):

    conn = get_db()

    c = conn.cursor()

    c.execute("""

        SELECT g.*, ht.name as home_name, ht.logo_color as home_color,

               at.name as away_name, at.logo_color as away_color

        FROM games g

        JOIN teams ht ON g.home_team_id = ht.id

        JOIN teams at ON g.away_team_id = at.id

        WHERE g.id = ?

    """, (game_id,))

    game = c.fetchone()

    if not game:

        conn.close()

        flash("Partita non trovata.", "danger")

        return redirect(url_for("index"))



    c.execute("SELECT * FROM boxscores WHERE game_id = ? AND team_id = ?", (game_id, game["home_team_id"]))

    home_rows = [dict(r) for r in c.fetchall()]

    for r in home_rows:

        r["player_number"] = normalize_jersey_number(r["player_number"])

    home_rows.sort(key=lambda x: (-x["starter"], jersey_sort_key(x["player_number"]), x["player_name"]))



    c.execute("SELECT * FROM boxscores WHERE game_id = ? AND team_id = ?", (game_id, game["away_team_id"]))

    away_rows = [dict(r) for r in c.fetchall()]

    for r in away_rows:

        r["player_number"] = normalize_jersey_number(r["player_number"])

    away_rows.sort(key=lambda x: (-x["starter"], jersey_sort_key(x["player_number"]), x["player_name"]))



    conn.close()



    inner = render_template_string("""

    <div class="card">

        <div class="card-body text-center py-4">

            <span class="badge bg-dark mb-2">Giornata {{ game.match_day }} &bull; {{ game.date }}</span>

            <div class="row align-items-center mt-2">

                <div class="col-4 text-end">

                    <h3 class="fw-bold mb-0">{{ game.home_name }}</h3>

                </div>

                <div class="col-4">

                    <div class="display-6 fw-bolder bg-light border rounded py-2">

                        {{ game.home_score }} - {{ game.away_score }}

                    </div>

                </div>

                <div class="col-4 text-start">

                    <h3 class="fw-bold mb-0">{{ game.away_name }}</h3>

                </div>

            </div>

            {% if session.get('logged_in') %}

            <div class="mt-3">

                <a href="{{ url_for('edit_boxscore', game_id=game.id) }}" class="btn btn-sm btn-orange">

                    <i class="bi bi-pencil-square me-1"></i>Modifica Tabellino

                </a>

            </div>

            {% endif %}

        </div>

    </div>



    {% for team_label, team_color, rows in [(game.home_name, game.home_color, home_rows), (game.away_name, game.away_color, away_rows)] %}

    <div class="card">

        <div class="card-header d-flex justify-content-between align-items-center">

            <span><span class="team-dot" style="background-color: {{ team_color }};"></span>Tabellino {{ team_label }}</span>

            <small class="text-muted"><span class="starter-star">&#9733;</span> = Quintetto Base</small>

        </div>

        <div class="table-responsive">

            <table class="table table-striped table-hover mb-0">

                <thead>

                    <tr>

                        <th>#</th>

                        <th>Giocatore</th>

                        <th class="text-center">Quint.</th>

                        <th class="text-center">MIN</th>

                        <th class="text-center">PTS</th>

                        <th class="text-center">T2 Real.</th>

                        <th class="text-center">T3 Real.</th>

                        <th class="text-center">TL R/T</th>

                        <th class="text-center">TL %</th>

                        <th class="text-center">Falli</th>

                    </tr>

                </thead>

                <tbody>

                    {% set ns = namespace(min=0, pts=0, fg2=0, fg3=0, ftm=0, fta=0, fouls=0) %}

                    {% for r in rows %}

                    {% set ns.min = ns.min + r.minutes %}

                    {% set ns.pts = ns.pts + r.points %}

                    {% set ns.fg2 = ns.fg2 + r.fg2_made %}

                    {% set ns.fg3 = ns.fg3 + r.fg3_made %}

                    {% set ns.ftm = ns.ftm + r.ft_made %}

                    {% set ns.fta = ns.fta + r.ft_att %}

                    {% set ns.fouls = ns.fouls + r.fouls %}

                    <tr>

                        <td><span class="jersey-badge">{{ r.player_number }}</span></td>

                        <td class="fw-semibold">{{ r.player_name }}</td>

                        <td class="text-center">{% if r.starter %}<span class="starter-star">&#9733;</span>{% else %}-{% endif %}</td>

                        <td class="text-center">{{ r.minutes }}</td>

                        <td class="text-center fw-bold text-primary">{{ r.points }}</td>

                        <td class="text-center">{{ r.fg2_made }}</td>

                        <td class="text-center">{{ r.fg3_made }}</td>

                        <td class="text-center">{{ r.ft_made }}/{{ r.ft_att }}</td>

                        <td class="text-center">

                            {% if r.ft_att > 0 %}{{ "%.1f"|format((r.ft_made / r.ft_att)*100) }}%{% else %}-{% endif %}

                        </td>

                        <td class="text-center">{{ r.fouls }}</td>

                    </tr>

                    {% else %}

                    <tr><td colspan="10" class="text-center text-muted py-3">Nessun dato inserito per questa squadra.</td></tr>

                    {% endfor %}

                </tbody>

                {% if rows %}

                <tfoot class="table-light fw-bold">

                    <tr>

                        <td colspan="3">TOTALI SQUADRA</td>

                        <td class="text-center">{{ ns.min }}</td>

                        <td class="text-center text-primary">{{ ns.pts }}</td>

                        <td class="text-center">{{ ns.fg2 }}</td>

                        <td class="text-center">{{ ns.fg3 }}</td>

                        <td class="text-center">{{ ns.ftm }}/{{ ns.fta }}</td>

                        <td class="text-center">{% if ns.fta > 0 %}{{ "%.1f"|format((ns.ftm / ns.fta)*100) }}%{% else %}-{% endif %}</td>

                        <td class="text-center">{{ ns.fouls }}</td>

                    </tr>

                </tfoot>

                {% endif %}

            </table>

        </div>

    </div>

    {% endfor %}

    """, game=game, home_rows=home_rows, away_rows=away_rows)



    return render_template_string(BASE_LAYOUT, title="Tabellino Partita", active_page="home", content=inner)



@app.route("/teams")

def teams_list():

    conn = get_db()

    c = conn.cursor()

    c.execute("SELECT * FROM teams ORDER BY name ASC")

    teams = c.fetchall()

    conn.close()



    inner = render_template_string("""

    <div class="d-flex justify-content-between align-items-center mb-3">

        <h4 class="fw-bold mb-0">Squadre Partecipanti</h4>

        {% if session.get('logged_in') %}

        <a href="{{ url_for('admin_dashboard') }}" class="btn btn-orange btn-sm">

            <i class="bi bi-plus-circle me-1"></i>Gestisci Squadre

        </a>

        {% endif %}

    </div>

    <div class="row">

        {% for t in teams %}

        <div class="col-md-4">

            <div class="card h-100">

                <div class="card-body">

                    <div class="d-flex align-items-center mb-2">

                        <span class="team-dot" style="width:18px; height:18px; background-color: {{ t.logo_color }};"></span>

                        <h5 class="card-title fw-bold mb-0">{{ t.name }}</h5>

                    </div>

                    <p class="text-muted small mb-3">Coach: {{ t.coach or 'Non specificato' }}</p>

                    <a href="{{ url_for('team_detail', team_id=t.id) }}" class="btn btn-outline-dark btn-sm w-100">

                        Vedi Statistiche Giocatori

                    </a>

                </div>

            </div>

        </div>

        {% else %}

        <div class="col-12"><div class="alert alert-info">Nessuna squadra inserita.</div></div>

        {% endfor %}

    </div>

    """, teams=teams)



    return render_template_string(BASE_LAYOUT, title="Squadre", active_page="teams", content=inner)



@app.route("/team/<int:team_id>")

def team_detail(team_id):

    conn = get_db()

    c = conn.cursor()

    c.execute("SELECT * FROM teams WHERE id = ?", (team_id,))

    team = c.fetchone()

    if not team:

        conn.close()

        flash("Squadra non trovata.", "danger")

        return redirect(url_for("teams_list"))



    player_stats = aggregate_player_stats(conn, team_id=team_id)

    # Ordinamento predefinito per numero di maglia (0, poi 00, poi 1..99)

    player_stats.sort(key=lambda x: (jersey_sort_key(x["number"]), x["name"].lower()))



    roster_only = get_team_historical_roster(conn, team_id)

    conn.close()



    # Tabella pulita: SOLO colonne relative ai dati effettivamente inseribili o calcolabili da essi

    inner = render_template_string("""

    <div class="card">

        <div class="card-body d-flex justify-content-between align-items-center">

            <div>

                <h3 class="fw-bold mb-1">

                    <span class="team-dot" style="width:20px; height:20px; background-color: {{ team.logo_color }};"></span>

                    {{ team.name }}

                </h3>

                <p class="text-muted mb-0">Coach: {{ team.coach or 'N/D' }} &bull; Atleti a roster: {{ roster_only|length }}</p>

            </div>

            <a href="{{ url_for('scouting', team_id=team.id) }}" class="btn btn-orange">

                <i class="bi bi-graph-up me-1"></i>Analisi Scouting Squadra

            </a>

        </div>

    </div>



    <div class="card">

        <div class="card-header d-flex justify-content-between align-items-center">

            <span><i class="bi bi-bar-chart-fill me-2 text-warning"></i>Statistiche Giocatori (Dati Ufficiali)</span>

            <small class="text-muted">Valori Totali e Medie a Partita</small>

        </div>

        <div class="table-responsive">

            <table class="table table-hover table-striped mb-0">

                <thead>

                    <tr>

                        <th>#</th>

                        <th>Giocatore</th>

                        <th class="text-center" title="Partite Giocate">PG</th>

                        <th class="text-center" title="Partenze in Quintetto Base">QB</th>

                        <th class="text-center" title="Minuti Totali (Media)">MIN (Med)</th>

                        <th class="text-center" title="Punti Totali (Media)">PTS (Med)</th>

                        <th class="text-center" title="Punti per Minuto">PTS/Min</th>

                        <th class="text-center" title="Tiri da 2 Realizzati (Media)">T2 R (Med)</th>

                        <th class="text-center" title="Tiri da 3 Realizzati (Media)">T3 R (Med)</th>

                        <th class="text-center" title="Tiri Liberi Realizzati / Tentati">TL R/T</th>

                        <th class="text-center" title="Percentuale Tiri Liberi">TL %</th>

                        <th class="text-center" title="Falli Totali (Media)">Falli (Med)</th>

                    </tr>

                </thead>

                <tbody>

                    {% for p in player_stats %}

                    <tr>

                        <td><span class="jersey-badge">{{ p.number }}</span></td>

                        <td class="fw-semibold">{{ p.name }}</td>

                        <td class="text-center">{{ p.gp }}</td>

                        <td class="text-center">{{ p.gs }}</td>

                        <td class="text-center">{{ p.min_tot }} <small class="text-muted">({{ p.min_avg }})</small></td>

                        <td class="text-center fw-bold text-primary">{{ p.pts_tot }} <small class="text-dark">({{ p.pts_avg }})</small></td>

                        <td class="text-center">{{ "%.2f"|format(p.pts_per_min) }}</td>

                        <td class="text-center">{{ p.fg2_tot }} <small class="text-muted">({{ p.fg2_avg }})</small></td>

                        <td class="text-center">{{ p.fg3_tot }} <small class="text-muted">({{ p.fg3_avg }})</small></td>

                        <td class="text-center">{{ p.ftm_tot }}/{{ p.fta_tot }}</td>

                        <td class="text-center fw-semibold">{{ p.ft_pct }}%</td>

                        <td class="text-center">{{ p.fouls_tot }} <small class="text-muted">({{ p.fouls_avg }})</small></td>

                    </tr>

                    {% else %}

                    <tr><td colspan="12" class="text-center text-muted py-4">Nessuna statistica disponibile per questa squadra.</td></tr>

                    {% endfor %}

                </tbody>

            </table>

        </div>

    </div>

    """, team=team, player_stats=player_stats, roster_only=roster_only)



    return render_template_string(BASE_LAYOUT, title=team["name"], active_page="teams", content=inner)



# ==============================================================================

# ROUTE: SCOUTING & LINEUPS (PUNTO 2 & PUNTO 3)

# ==============================================================================

@app.route("/scouting")

def scouting():

    selected_team_id = request.args.get("team_id", type=int)

    sort_by = request.args.get("sort", "pts_avg")



    conn = get_db()

    c = conn.cursor()

    c.execute("SELECT * FROM teams ORDER BY name ASC")

    all_teams = c.fetchall()



    all_stats = aggregate_player_stats(conn, team_id=selected_team_id)



    # Ordinamento dinamico

    if sort_by == "pts_tot":

        all_stats.sort(key=lambda x: (-x["pts_tot"], -x["pts_avg"]))

    elif sort_by == "fg3_tot":

        all_stats.sort(key=lambda x: (-x["fg3_tot"], -x["fg3_avg"]))

    elif sort_by == "fg2_tot":

        all_stats.sort(key=lambda x: (-x["fg2_tot"], -x["fg2_avg"]))

    elif sort_by == "ft_pct":

        all_stats.sort(key=lambda x: (-x["ft_pct"], -x["ftm_tot"]))

    elif sort_by == "min_avg":

        all_stats.sort(key=lambda x: (-x["min_avg"], -x["min_tot"]))

    elif sort_by == "number":

        all_stats.sort(key=lambda x: (jersey_sort_key(x["number"]), x["name"].lower()))

    else:

        all_stats.sort(key=lambda x: (-x["pts_avg"], -x["pts_tot"]))



    # Top Leaders di Lega / Filtro

    top_scorers = sorted(all_stats, key=lambda x: (-x["pts_avg"], -x["pts_tot"]))[:5]

    top_3pt = sorted(all_stats, key=lambda x: (-x["fg3_tot"], -x["fg3_avg"]))[:5]

    top_ft = sorted([p for p in all_stats if p["fta_tot"] >= 3], key=lambda x: (-x["ft_pct"], -x["ftm_tot"]))[:5]



    # Analisi Quintetti (Quintetto Base Tipo, Quintetto Più Prolifico, Sesto Uomo, Distribuzione Tiri)

    team_insights = compute_scouting_lineups_and_insights(conn, team_id=selected_team_id)



    conn.close()



    inner = render_template_string("""

    <div class="d-flex flex-wrap justify-content-between align-items-center mb-4 gap-2">

        <div>

            <h3 class="fw-bold mb-0"><i class="bi bi-binoculars-fill text-warning me-2"></i>Centro Scouting & Analisi Quintetti</h3>

            <p class="text-muted mb-0 small">Analisi basata su tabellini ufficiali, rotazioni e quintetti base</p>

        </div>

        <form method="GET" action="{{ url_for('scouting') }}" class="d-flex gap-2">

            <select name="team_id" class="form-select form-select-sm" onchange="this.form.submit()">

                <option value="">Tutte le Squadre (Campionato)</option>

                {% for t in all_teams %}

                <option value="{{ t.id }}" {% if selected_team_id == t.id %}selected{% endif %}>{{ t.name }}</option>

                {% endfor %}

            </select>

            <input type="hidden" name="sort" value="{{ sort_by }}">

        </form>

    </div>



    <!-- LEADER CARDS -->

    <div class="row mb-3">

        <div class="col-md-4">

            <div class="card h-100">

                <div class="card-header py-2 bg-dark text-white">

                    <i class="bi bi-fire text-warning me-1"></i>Top 5 Realizzatori (Media PTS)

                </div>

                <ul class="list-group list-group-flush">

                    {% for p in top_scorers %}

                    <li class="list-group-item d-flex justify-content-between align-items-center">

                        <div>

                            <span class="jersey-badge me-1">{{ p.number }}</span>

                            <strong>{{ p.name }}</strong>

                            <div class="small text-muted">{{ p.team_name }} ({{ p.gp }} PG)</div>

                        </div>

                        <span class="badge bg-primary fs-6">{{ p.pts_avg }} <small>PPG</small></span>

                    </li>

                    {% else %}

                    <li class="list-group-item text-muted">Nessun dato</li>

                    {% endfor %}

                </ul>

            </div>

        </div>



        <div class="col-md-4">

            <div class="card h-100">

                <div class="card-header py-2 bg-dark text-white">

                    <i class="bi bi-bullseye text-warning me-1"></i>Top 5 Bombardieri da 3 Punti

                </div>

                <ul class="list-group list-group-flush">

                    {% for p in top_3pt %}

                    <li class="list-group-item d-flex justify-content-between align-items-center">

                        <div>

                            <span class="jersey-badge me-1">{{ p.number }}</span>

                            <strong>{{ p.name }}</strong>

                            <div class="small text-muted">{{ p.team_name }} ({{ p.fg3_avg }}/gara)</div>

                        </div>

                        <span class="badge bg-success fs-6">{{ p.fg3_tot }} <small>T3</small></span>

                    </li>

                    {% else %}

                    <li class="list-group-item text-muted">Nessun dato</li>

                    {% endfor %}

                </ul>

            </div>

        </div>



        <div class="col-md-4">

            <div class="card h-100">

                <div class="card-header py-2 bg-dark text-white">

                    <i class="bi bi-check2-circle text-warning me-1"></i>Precisione Tiri Liberi (min. 3 tent.)

                </div>

                <ul class="list-group list-group-flush">

                    {% for p in top_ft %}

                    <li class="list-group-item d-flex justify-content-between align-items-center">

                        <div>

                            <span class="jersey-badge me-1">{{ p.number }}</span>

                            <strong>{{ p.name }}</strong>

                            <div class="small text-muted">{{ p.team_name }} ({{ p.ftm_tot }}/{{ p.fta_tot }})</div>

                        </div>

                        <span class="badge bg-warning text-dark fs-6">{{ p.ft_pct }}%</span>

                    </li>

                    {% else %}

                    <li class="list-group-item text-muted">Nessun dato sufficiente</li>

                    {% endfor %}

                </ul>

            </div>

        </div>

    </div>



    <!-- ANALISI QUINTETTI E ROTAZIONI PER SQUADRA -->

    <h5 class="fw-bold mt-4 mb-3"><i class="bi bi-diagram-3-fill text-warning me-2"></i>Analisi Quintetti & Rotazioni Squadra</h5>

    <div class="row">

        {% for ins in team_insights %}

        <div class="col-lg-6">

            <div class="card border-start border-4" style="border-left-color: {{ ins.team_color }} !important;">

                <div class="card-header d-flex justify-content-between align-items-center">

                    <span class="fs-6">

                        <span class="team-dot" style="background-color: {{ ins.team_color }};"></span>{{ ins.team_name }}

                    </span>

                    <span class="badge bg-secondary">{{ ins.games_count }} Partite analizzate</span>

                </div>

                <div class="card-body">

                    <div class="row g-3">

                        <!-- Quintetto Base Tipo -->

                        <div class="col-md-6">

                            <div class="stat-pill h-100">

                                <div class="fw-bold text-dark small text-uppercase mb-2">

                                    <i class="bi bi-star-fill text-warning me-1"></i>Quintetto Base Tipo

                                </div>

                                <div class="small text-muted mb-2">Atleti con più partenze nei primi 5:</div>

                                {% for st in ins.typical_starting_five %}

                                <div class="d-flex justify-content-between align-items-center mb-1 border-bottom pb-1">

                                    <span><span class="jersey-badge me-1" style="min-width:26px;height:22px;font-size:0.75rem;">{{ st.number }}</span> {{ st.name }}</span>

                                    <span class="badge bg-dark">{{ st.gs }}/{{ st.gp }} QB</span>

                                </div>

                                {% else %}

                                <div class="text-muted small">Dati insufficienti</div>

                                {% endfor %}

                            </div>

                        </div>



                        <!-- Quintetto Più Prolifico -->

                        <div class="col-md-6">

                            <div class="stat-pill h-100">

                                <div class="fw-bold text-dark small text-uppercase mb-2">

                                    <i class="bi bi-lightning-charge-fill text-danger me-1"></i>Quintetto Più Prolifico

                                </div>

                                {% if ins.most_prolific_lineup %}

                                    <div class="small text-muted mb-2">

                                        Media punti quintetto: <strong class="text-primary">{{ ins.most_prolific_lineup.avg_starters_pts }} PTS/gara</strong>

                                        ({{ ins.most_prolific_lineup.games }} gare insieme)

                                    </div>

                                    {% for pl in ins.most_prolific_lineup.players %}

                                    <div class="mb-1 small">

                                        <span class="jersey-badge me-1" style="min-width:26px;height:22px;font-size:0.75rem;">{{ pl.number }}</span> {{ pl.name }}

                                    </div>

                                    {% endfor %}

                                {% else %}

                                    <div class="text-muted small">Assicurati di segnare esattamente 5 giocatori in quintetto nei tabellini per calcolare la combinazione migliore.</div>

                                {% endif %}

                            </div>

                        </div>



                        <!-- Distribuzione Punti e Sesto Uomo -->

                        <div class="col-12">

                            <div class="stat-pill">

                                <div class="row align-items-center">

                                    <div class="col-md-7 mb-2 mb-md-0">

                                        <div class="small fw-bold text-uppercase mb-1">Distribuzione Offensiva & Panchina</div>

                                        <div class="progress mb-1" style="height: 16px;">

                                            <div class="progress-bar bg-primary" style="width: {{ ins.pct_2pt }}%" title="Tiri da 2">2PT {{ ins.pct_2pt }}%</div>

                                            <div class="progress-bar bg-success" style="width: {{ ins.pct_3pt }}%" title="Tiri da 3">3PT {{ ins.pct_3pt }}%</div>

                                            <div class="progress-bar bg-warning text-dark" style="width: {{ ins.pct_ft }}%" title="Tiri Liberi">TL {{ ins.pct_ft }}%</div>

                                        </div>

                                        <div class="small text-muted">

                                            Contributo Quintetto: <strong>{{ ins.pct_starters }}%</strong> ({{ ins.starter_pts_total }} pt) &bull;

                                            Panchina: <strong>{{ ins.pct_bench }}%</strong> ({{ ins.bench_pts_total }} pt)

                                        </div>

                                    </div>

                                    <div class="col-md-5 border-start">

                                        <div class="small fw-bold text-uppercase text-muted">Miglior Sesto Uomo</div>

                                        {% if ins.best_sixth_man %}

                                            <div class="fw-bold mt-1">

                                                <span class="jersey-badge me-1">{{ ins.best_sixth_man.number }}</span>

                                                {{ ins.best_sixth_man.name }}

                                            </div>

                                            <div class="small text-primary fw-semibold">{{ ins.best_sixth_man.pts_avg }} PPG dalla panchina</div>

                                        {% else %}

                                            <div class="small text-muted mt-1">Nessun dato disponibile</div>

                                        {% endif %}

                                    </div>

                                </div>

                            </div>

                        </div>

                    </div>

                </div>

            </div>

        </div>

        {% else %}

        <div class="col-12"><div class="alert alert-info">Inserisci almeno una partita disputata con tabellino per visualizzare l'analisi dei quintetti.</div></div>

        {% endfor %}

    </div>



    <!-- TABELLINO COMPLETO GIOCATORI (SOLO COLONNE REALI) -->

    <div class="card mt-3">

        <div class="card-header d-flex flex-wrap justify-content-between align-items-center gap-2">

            <span><i class="bi bi-table me-2 text-warning"></i>Tabellino Completo Giocatori</span>

            <div class="btn-group btn-group-sm">

                <a href="{{ url_for('scouting', team_id=selected_team_id, sort='pts_avg') }}" class="btn btn-outline-secondary {% if sort_by=='pts_avg' %}active{% endif %}">Media PTS</a>

                <a href="{{ url_for('scouting', team_id=selected_team_id, sort='pts_tot') }}" class="btn btn-outline-secondary {% if sort_by=='pts_tot' %}active{% endif %}">PTS Tot</a>

                <a href="{{ url_for('scouting', team_id=selected_team_id, sort='fg3_tot') }}" class="btn btn-outline-secondary {% if sort_by=='fg3_tot' %}active{% endif %}">Tiri da 3</a>

                <a href="{{ url_for('scouting', team_id=selected_team_id, sort='ft_pct') }}" class="btn btn-outline-secondary {% if sort_by=='ft_pct' %}active{% endif %}">% TL</a>

                <a href="{{ url_for('scouting', team_id=selected_team_id, sort='number') }}" class="btn btn-outline-secondary {% if sort_by=='number' %}active{% endif %}">N° Maglia</a>

            </div>

        </div>

        <div class="table-responsive">

            <table class="table table-hover table-striped mb-0">

                <thead>

                    <tr>

                        <th>#</th>

                        <th>Giocatore</th>

                        <th>Squadra</th>

                        <th class="text-center">PG</th>

                        <th class="text-center">QB</th>

                        <th class="text-center">MIN (Med)</th>

                        <th class="text-center">PTS Tot</th>

                        <th class="text-center">PTS Med</th>

                        <th class="text-center">T2 Real.</th>

                        <th class="text-center">T3 Real.</th>

                        <th class="text-center">TL R/T</th>

                        <th class="text-center">TL %</th>

                        <th class="text-center">Falli (Med)</th>

                    </tr>

                </thead>

                <tbody>

                    {% for p in all_stats %}

                    <tr>

                        <td><span class="jersey-badge">{{ p.number }}</span></td>

                        <td class="fw-semibold">{{ p.name }}</td>

                        <td><span class="team-dot" style="background-color: {{ p.team_color }};"></span>{{ p.team_name }}</td>

                        <td class="text-center">{{ p.gp }}</td>

                        <td class="text-center">{{ p.gs }}</td>

                        <td class="text-center">{{ p.min_tot }} <small class="text-muted">({{ p.min_avg }})</small></td>

                        <td class="text-center fw-bold">{{ p.pts_tot }}</td>

                        <td class="text-center fw-bold text-primary">{{ p.pts_avg }}</td>

                        <td class="text-center">{{ p.fg2_tot }}</td>

                        <td class="text-center">{{ p.fg3_tot }}</td>

                        <td class="text-center">{{ p.ftm_tot }}/{{ p.fta_tot }}</td>

                        <td class="text-center">{{ p.ft_pct }}%</td>

                        <td class="text-center">{{ p.fouls_tot }} <small class="text-muted">({{ p.fouls_avg }})</small></td>

                    </tr>

                    {% else %}

                    <tr><td colspan="13" class="text-center text-muted py-4">Nessun giocatore trovato.</td></tr>

                    {% endfor %}

                </tbody>

            </table>

        </div>

    </div>

    """, all_teams=all_teams, selected_team_id=selected_team_id, sort_by=sort_by,

       top_scorers=top_scorers, top_3pt=top_3pt, top_ft=top_ft,

       team_insights=team_insights, all_stats=all_stats)



    return render_template_string(BASE_LAYOUT, title="Scouting", active_page="scouting", content=inner)



# ==============================================================================

# ROUTES: AUTH & ADMIN MANAGEMENT

# ==============================================================================

@app.route("/login", methods=["GET", "POST"])

def login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()

        password = request.form.get("password", "").strip()

        if username == ADMIN_USER and password == ADMIN_PASS:

            session["logged_in"] = True

            flash("Accesso effettuato con successo!", "success")

            next_url = request.args.get("next")

            return redirect(next_url or url_for("admin_dashboard"))

        else:

            flash("Credenziali non valide.", "danger")



    inner = render_template_string("""

    <div class="row justify-content-center">

        <div class="col-md-5">

            <div class="card">

                <div class="card-header text-center">Accesso Area Amministrazione</div>

                <div class="card-body p-4">

                    <form method="POST">

                        <div class="mb-3">

                            <label class="form-label">Username</label>

                            <input type="text" name="username" class="form-control" required autofocus>

                        </div>

                        <div class="mb-3">

                            <label class="form-label">Password</label>

                            <input type="password" name="password" class="form-control" required>

                        </div>

                        <button type="submit" class="btn btn-orange w-100">Accedi</button>

                    </form>

                </div>

            </div>

        </div>

    </div>

    """)

    return render_template_string(BASE_LAYOUT, title="Login", active_page="", content=inner)



@app.route("/logout")

def logout():

    session.clear()

    flash("Disconnessione effettuata.", "info")

    return redirect(url_for("index"))



@app.route("/admin", methods=["GET"])

@login_required

def admin_dashboard():

    conn = get_db()

    c = conn.cursor()

    c.execute("SELECT * FROM teams ORDER BY name ASC")

    teams = c.fetchall()



    c.execute("""

        SELECT g.*, ht.name as home_name, at.name as away_name

        FROM games g

        JOIN teams ht ON g.home_team_id = ht.id

        JOIN teams at ON g.away_team_id = at.id

        ORDER BY g.match_day DESC, g.date DESC, g.id DESC

    """)

    games = c.fetchall()

    conn.close()



    inner = render_template_string("""

    <div class="row">

        <!-- Gestione Squadre e Roster -->

        <div class="col-lg-5">

            <div class="card">

                <div class="card-header"><i class="bi bi-shield-plus me-2 text-warning"></i>Aggiungi Nuova Squadra</div>

                <div class="card-body">

                    <form method="POST" action="{{ url_for('add_team') }}">

                        <div class="mb-2">

                            <label class="form-label small fw-bold">Nome Squadra *</label>

                            <input type="text" name="name" class="form-control form-control-sm" required>

                        </div>

                        <div class="row mb-2">

                            <div class="col-8">

                                <label class="form-label small fw-bold">Coach</label>

                                <input type="text" name="coach" class="form-control form-control-sm">

                            </div>

                            <div class="col-4">

                                <label class="form-label small fw-bold">Colore</label>

                                <input type="color" name="logo_color" class="form-control form-control-sm form-control-color w-100" value="#e65100">

                            </div>

                        </div>

                        <button type="submit" class="btn btn-dark btn-sm w-100">Salva Squadra</button>

                    </form>

                </div>

            </div>



            <div class="card">

                <div class="card-header"><i class="bi bi-person-plus-fill me-2 text-warning"></i>Aggiungi Giocatore a Roster</div>

                <div class="card-body">

                    <form method="POST" action="{{ url_for('add_player_roster') }}">

                        <div class="mb-2">

                            <label class="form-label small fw-bold">Squadra *</label>

                            <select name="team_id" class="form-select form-select-sm" required>

                                {% for t in teams %}

                                <option value="{{ t.id }}">{{ t.name }}</option>

                                {% endfor %}

                            </select>

                        </div>

                        <div class="row mb-2">

                            <div class="col-4">

                                <label class="form-label small fw-bold">N° Maglia *</label>

                                <input type="text" name="number" class="form-control form-control-sm" placeholder="es. 0, 00, 23" required>

                            </div>

                            <div class="col-8">

                                <label class="form-label small fw-bold">Nome e Cognome *</label>

                                <input type="text" name="name" class="form-control form-control-sm" required>

                            </div>

                        </div>

                        <button type="submit" class="btn btn-outline-dark btn-sm w-100">Aggiungi al Roster</button>

                    </form>

                </div>

            </div>

        </div>



        <!-- Gestione Partite -->

        <div class="col-lg-7">

            <div class="card">

                <div class="card-header"><i class="bi bi-calendar-plus me-2 text-warning"></i>Crea Nuova Partita</div>

                <div class="card-body">

                    <form method="POST" action="{{ url_for('add_game') }}">

                        <div class="row g-2 mb-2">

                            <div class="col-md-3">

                                <label class="form-label small fw-bold">Giornata</label>

                                <input type="number" name="match_day" class="form-control form-control-sm" value="1" min="1" required>

                            </div>

                            <div class="col-md-4">

                                <label class="form-label small fw-bold">Data</label>

                                <input type="date" name="date" class="form-control form-control-sm" value="{{ today }}" required>

                            </div>

                            <div class="col-md-5 d-flex align-items-end">

                                <button type="submit" class="btn btn-orange btn-sm w-100">Crea Partita & Vai al Tabellino</button>

                            </div>

                        </div>

                        <div class="row g-2">

                            <div class="col-6">

                                <label class="form-label small fw-bold">Squadra Casa</label>

                                <select name="home_team_id" class="form-select form-select-sm" required>

                                    {% for t in teams %}

                                    <option value="{{ t.id }}">{{ t.name }}</option>

                                    {% endfor %}

                                </select>

                            </div>

                            <div class="col-6">

                                <label class="form-label small fw-bold">Squadra Ospite</label>

                                <select name="away_team_id" class="form-select form-select-sm" required>

                                    {% for t in teams %}

                                    <option value="{{ t.id }}">{{ t.name }}</option>

                                    {% endfor %}

                                </select>

                            </div>

                        </div>

                    </form>

                </div>

            </div>



            <div class="card">

                <div class="card-header"><i class="bi bi-list-check me-2 text-warning"></i>Partite Esistenti (Modifica Tabellini)</div>

                <div class="table-responsive">

                    <table class="table table-hover mb-0">

                        <thead>

                            <tr>

                                <th>Giorn.</th>

                                <th>Incontro</th>

                                <th class="text-center">Risultato</th>

                                <th class="text-end">Azioni</th>

                            </tr>

                        </thead>

                        <tbody>

                            {% for g in games %}

                            <tr>

                                <td><span class="badge bg-secondary">G{{ g.match_day }}</span></td>

                                <td class="small fw-semibold">{{ g.home_name }} vs {{ g.away_name }}</td>

                                <td class="text-center fw-bold">

                                    {% if g.played %}{{ g.home_score }} - {{ g.away_score }}{% else %}<span class="text-muted">N/D</span>{% endif %}

                                </td>

                                <td class="text-end">

                                    <a href="{{ url_for('edit_boxscore', game_id=g.id) }}" class="btn btn-sm btn-orange">

                                        <i class="bi bi-pencil-square me-1"></i>Tabellino

                                    </a>

                                    <form method="POST" action="{{ url_for('delete_game', game_id=g.id) }}" class="d-inline" onsubmit="return confirm('Eliminare definitivamente questa partita e il relativo tabellino?');">

                                        <button type="submit" class="btn btn-sm btn-outline-danger"><i class="bi bi-trash"></i></button>

                                    </form>

                                </td>

                            </tr>

                            {% else %}

                            <tr><td colspan="4" class="text-center text-muted py-3">Nessuna partita creata.</td></tr>

                            {% endfor %}

                        </tbody>

                    </table>

                </div>

            </div>

        </div>

    </div>

    """, teams=teams, games=games, today=datetime.date.today().isoformat())



    return render_template_string(BASE_LAYOUT, title="Admin", active_page="admin", content=inner)



@app.route("/admin/team/add", methods=["POST"])

@login_required

def add_team():

    name = request.form.get("name", "").strip()

    coach = request.form.get("coach", "").strip()

    logo_color = request.form.get("logo_color", "#e65100").strip()

    if name:

        conn = get_db()

        try:

            conn.execute("INSERT INTO teams (name, coach, logo_color) VALUES (?, ?, ?)", (name, coach, logo_color))

            conn.commit()

            flash(f"Squadra '{name}' aggiunta!", "success")

        except sqlite3.IntegrityError:

            flash("Esiste già una squadra con questo nome.", "warning")

        finally:

            conn.close()

    return redirect(url_for("admin_dashboard"))



@app.route("/admin/player/add", methods=["POST"])

@login_required

def add_player_roster():

    team_id = request.form.get("team_id", type=int)

    number = normalize_jersey_number(request.form.get("number", ""))

    name = request.form.get("name", "").strip()

    if team_id and name:

        conn = get_db()

        sync_player_to_roster(conn, team_id, number, name)

        conn.commit()

        conn.close()

        flash(f"Giocatore #{number} {name} aggiunto al roster!", "success")

    return redirect(url_for("admin_dashboard"))



@app.route("/admin/game/add", methods=["POST"])

@login_required

def add_game():

    match_day = request.form.get("match_day", type=int, default=1)

    date_str = request.form.get("date", datetime.date.today().isoformat())

    home_id = request.form.get("home_team_id", type=int)

    away_id = request.form.get("away_team_id", type=int)



    if home_id == away_id:

        flash("La squadra di casa e quella ospite non possono coincidere.", "danger")

        return redirect(url_for("admin_dashboard"))



    conn = get_db()

    c = conn.cursor()

    c.execute(

        "INSERT INTO games (match_day, date, home_team_id, away_team_id) VALUES (?, ?, ?, ?)",

        (match_day, date_str, home_id, away_id)

    )

    new_game_id = c.lastrowid

    conn.commit()

    conn.close()

    return redirect(url_for("edit_boxscore", game_id=new_game_id))



@app.route("/admin/game/<int:game_id>/delete", methods=["POST"])

@login_required

def delete_game(game_id):

    conn = get_db()

    conn.execute("DELETE FROM boxscores WHERE game_id = ?", (game_id,))

    conn.execute("DELETE FROM games WHERE id = ?", (game_id,))

    conn.commit()

    conn.close()

    flash("Partita eliminata.", "info")

    return redirect(url_for("admin_dashboard"))



# ==============================================================================

# ROUTE: INSERIMENTO / MODIFICA TABELLINO CON ROSTER RAPIDO E 0 / 00 (PUNTO 1 & 4)

# ==============================================================================

@app.route("/admin/game/<int:game_id>/boxscore", methods=["GET", "POST"])

@login_required

def edit_boxscore(game_id):

    conn = get_db()

    c = conn.cursor()

    c.execute("""

        SELECT g.*, ht.name as home_name, ht.logo_color as home_color,

               at.name as away_name, at.logo_color as away_color

        FROM games g

        JOIN teams ht ON g.home_team_id = ht.id

        JOIN teams at ON g.away_team_id = at.id

        WHERE g.id = ?

    """, (game_id,))

    game = c.fetchone()

    if not game:

        conn.close()

        flash("Partita non trovata.", "danger")

        return redirect(url_for("admin_dashboard"))



    if request.method == "POST":

        home_score = request.form.get("home_score", type=int, default=0)

        away_score = request.form.get("away_score", type=int, default=0)

        played = 1 if request.form.get("played") == "1" else 0



        # Sostituisci i boxscores esistenti per questa gara

        c.execute("DELETE FROM boxscores WHERE game_id = ?", (game_id,))



        for side, tid in [("home", game["home_team_id"]), ("away", game["away_team_id"])]:

            numbers = request.form.getlist(f"{side}_number[]")

            names = request.form.getlist(f"{side}_name[]")

            starters = request.form.getlist(f"{side}_starter_hidden[]")

            minutes = request.form.getlist(f"{side}_minutes[]")

            points = request.form.getlist(f"{side}_points[]")

            fg2 = request.form.getlist(f"{side}_fg2[]")

            fg3 = request.form.getlist(f"{side}_fg3[]")

            ftm = request.form.getlist(f"{side}_ftm[]")

            fta = request.form.getlist(f"{side}_fta[]")

            fouls = request.form.getlist(f"{side}_fouls[]")



            calc_team_pts = 0

            for i in range(len(names)):

                p_name = names[i].strip()

                if not p_name:

                    continue

                # Mantiene '0' e '00' come stringhe distinte!

                p_num = normalize_jersey_number(numbers[i] if i < len(numbers) else "0")

                p_starter = 1 if (i < len(starters) and starters[i] == "1") else 0

                p_min = int(minutes[i]) if (i < len(minutes) and minutes[i].isdigit()) else 0

                p_fg2 = int(fg2[i]) if (i < len(fg2) and fg2[i].isdigit()) else 0

                p_fg3 = int(fg3[i]) if (i < len(fg3) and fg3[i].isdigit()) else 0

                p_ftm = int(ftm[i]) if (i < len(ftm) and ftm[i].isdigit()) else 0

                p_fta = int(fta[i]) if (i < len(fta) and fta[i].isdigit()) else 0

                p_fouls = int(fouls[i]) if (i < len(fouls) and fouls[i].isdigit()) else 0



                # Punti: se l'utente ha inserito manualmente i punti usiamo quelli, altrimenti li calcoliamo da T2*2 + T3*3 + TL

                raw_pts = points[i].strip() if i < len(points) else ""

                if raw_pts.isdigit():

                    p_pts = int(raw_pts)

                else:

                    p_pts = (p_fg2 * 2) + (p_fg3 * 3) + p_ftm



                calc_team_pts += p_pts



                c.execute("""

                    INSERT INTO boxscores (

                        game_id, team_id, player_number, player_name, starter,

                        minutes, points, fg2_made, fg3_made, ft_made, ft_att, fouls

                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

                """, (game_id, tid, p_num, p_name, p_starter, p_min, p_pts, p_fg2, p_fg3, p_ftm, p_fta, p_fouls))



                # Sincronizza automaticamente il giocatore nel roster della squadra per le prossime partite

                sync_player_to_roster(conn, tid, p_num, p_name)



            # Se il punteggio squadra è rimasto 0 ma ci sono punti nei tabellini, aggiorna in automatico

            if side == "home" and home_score == 0 and calc_team_pts > 0:

                home_score = calc_team_pts

            if side == "away" and away_score == 0 and calc_team_pts > 0:

                away_score = calc_team_pts



        c.execute(

            "UPDATE games SET home_score = ?, away_score = ?, played = ? WHERE id = ?",

            (home_score, away_score, played, game_id)

        )

        conn.commit()

        conn.close()

        flash("Tabellino e punteggio salvati correttamente!", "success")

        return redirect(url_for("game_detail", game_id=game_id))



    # GET: Carica righe già salvate e roster storici delle due squadre

    c.execute("SELECT * FROM boxscores WHERE game_id = ? AND team_id = ?", (game_id, game["home_team_id"]))

    home_box = [dict(r) for r in c.fetchall()]

    for r in home_box:

        r["player_number"] = normalize_jersey_number(r["player_number"])

    home_box.sort(key=lambda x: (-x["starter"], jersey_sort_key(x["player_number"]), x["player_name"]))



    c.execute("SELECT * FROM boxscores WHERE game_id = ? AND team_id = ?", (game_id, game["away_team_id"]))

    away_box = [dict(r) for r in c.fetchall()]

    for r in away_box:

        r["player_number"] = normalize_jersey_number(r["player_number"])

    away_box.sort(key=lambda x: (-x["starter"], jersey_sort_key(x["player_number"]), x["player_name"]))



    home_roster = get_team_historical_roster(conn, game["home_team_id"])

    away_roster = get_team_historical_roster(conn, game["away_team_id"])



    conn.close()



    inner = render_template_string("""

    <form method="POST" id="boxscoreForm">

        <div class="card">

            <div class="card-header d-flex justify-content-between align-items-center">

                <span><i class="bi bi-pencil-square me-2 text-warning"></i>Compilazione Tabellino Partita (Giornata {{ game.match_day }} - {{ game.date }})</span>

                <div class="form-check form-switch">

                    <input class="form-check-input" type="checkbox" name="played" value="1" id="playedCheck" {% if game.played or home_box or away_box %}checked{% endif %}>

                    <label class="form-check-label fw-bold" for="playedCheck">Partita Disputata (Valida per Classifica)</label>

                </div>

            </div>

            <div class="card-body">

                <div class="row align-items-center text-center">

                    <div class="col-md-4">

                        <h5 class="fw-bold">{{ game.home_name }}</h5>

                        <input type="number" name="home_score" id="home_score_input" class="form-control form-control-lg text-center fw-bold" value="{{ game.home_score }}" min="0">

                    </div>

                    <div class="col-md-4 my-2">

                        <button type="button" class="btn btn-outline-secondary btn-sm" onclick="recalculateAllScores()">

                            <i class="bi bi-calculator me-1"></i>Calcola Punti da Tabellini

                        </button>

                    </div>

                    <div class="col-md-4">

                        <h5 class="fw-bold">{{ game.away_name }}</h5>

                        <input type="number" name="away_score" id="away_score_input" class="form-control form-control-lg text-center fw-bold" value="{{ game.away_score }}" min="0">

                    </div>

                </div>

            </div>

        </div>



        {% for side, team_name, team_color, existing_rows, roster in [

            ('home', game.home_name, game.home_color, home_box, home_roster),

            ('away', game.away_name, game.away_color, away_box, away_roster)

        ] %}

        <div class="card">

            <div class="card-header">

                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2">

                    <span class="fs-6">

                        <span class="team-dot" style="background-color: {{ team_color }};"></span>

                        <strong>{{ team_name }}</strong>

                    </span>



                    <!-- BARRA INSERIMENTO RAPIDO DAL ROSTER STORICO -->

                    <div class="d-flex flex-wrap align-items-center gap-2">

                        {% if roster %}

                        <div class="input-group input-group-sm" style="width: auto;">

                            <select id="{{ side }}_roster_select" class="form-select form-select-sm" style="max-width: 230px;">

                                <option value="">-- Seleziona dal Roster ({{ roster|length }}) --</option>

                                {% for p in roster %}

                                <option value="{{ p.number }}|||{{ p.name }}">#{{ p.number }} - {{ p.name }}</option>

                                {% endfor %}

                            </select>

                            <button type="button" class="btn btn-dark" onclick="addSelectedFromRoster('{{ side }}')">

                                <i class="bi bi-person-plus"></i> Aggiungi

                            </button>

                        </div>



                        <button type="button" class="btn btn-outline-primary btn-sm" onclick="loadEntireRoster('{{ side }}')" title="Inserisce in un clic tutti i giocatori del roster non ancora presenti">

                            <i class="bi bi-people-fill me-1"></i>Carica Tutto il Roster

                        </button>

                        {% endif %}



                        <button type="button" class="btn btn-orange btn-sm" onclick="addPlayerRow('{{ side }}', '', '', 0)">

                            <i class="bi bi-plus-circle me-1"></i>Nuovo Giocatore Manuale

                        </button>

                    </div>

                </div>

            </div>



            <div class="table-responsive">

                <table class="table table-sm table-bordered mb-0 align-middle" id="{{ side }}_table">

                    <thead>

                        <tr>

                            <th style="width: 75px;">N° (0/00)</th>

                            <th style="min-width: 170px;">Giocatore</th>

                            <th class="text-center" style="width: 65px;" title="Quintetto Base">Quint.</th>

                            <th class="text-center" style="width: 75px;">MIN</th>

                            <th class="text-center" style="width: 80px;">PTS</th>

                            <th class="text-center" style="width: 75px;">T2 Real.</th>

                            <th class="text-center" style="width: 75px;">T3 Real.</th>

                            <th class="text-center" style="width: 75px;">TL Real.</th>

                            <th class="text-center" style="width: 75px;">TL Tent.</th>

                            <th class="text-center" style="width: 70px;">Falli</th>

                            <th class="text-center" style="width: 45px;"></th>

                        </tr>

                    </thead>

                    <tbody id="{{ side }}_tbody">

                        {% for r in existing_rows %}

                        <tr>

                            <td>

                                <input type="text" name="{{ side }}_number[]" class="form-control form-control-sm text-center fw-bold" value="{{ r.player_number }}" placeholder="0 o 00" required>

                            </td>

                            <td>

                                <input type="text" name="{{ side }}_name[]" class="form-control form-control-sm" value="{{ r.player_name }}" required>

                            </td>

                            <td class="text-center">

                                <input type="hidden" name="{{ side }}_starter_hidden[]" value="{{ 1 if r.starter else 0 }}">

                                <input type="checkbox" class="form-check-input" {% if r.starter %}checked{% endif %} onchange="this.previousElementSibling.value = this.checked ? '1' : '0'">

                            </td>

                            <td><input type="number" name="{{ side }}_minutes[]" class="form-control form-control-sm text-center" value="{{ r.minutes }}" min="0" max="60"></td>

                            <td><input type="number" name="{{ side }}_points[]" class="form-control form-control-sm text-center fw-bold text-primary pts-field-{{ side }}" value="{{ r.points }}" min="0"></td>

                            <td><input type="number" name="{{ side }}_fg2[]" class="form-control form-control-sm text-center" value="{{ r.fg2_made }}" min="0" oninput="autoCalcRowPoints(this, '{{ side }}')"></td>

                            <td><input type="number" name="{{ side }}_fg3[]" class="form-control form-control-sm text-center" value="{{ r.fg3_made }}" min="0" oninput="autoCalcRowPoints(this, '{{ side }}')"></td>

                            <td><input type="number" name="{{ side }}_ftm[]" class="form-control form-control-sm text-center" value="{{ r.ft_made }}" min="0" oninput="autoCalcRowPoints(this, '{{ side }}')"></td>

                            <td><input type="number" name="{{ side }}_fta[]" class="form-control form-control-sm text-center" value="{{ r.ft_att }}" min="0"></td>

                            <td><input type="number" name="{{ side }}_fouls[]" class="form-control form-control-sm text-center" value="{{ r.fouls }}" min="0" max="5"></td>

                            <td class="text-center">

                                <button type="button" class="btn btn-sm btn-outline-danger py-0 px-1" onclick="this.closest('tr').remove(); updateTeamTotal('{{ side }}');">&times;</button>

                            </td>

                        </tr>

                        {% endfor %}

                    </tbody>

                </table>

            </div>

        </div>

        {% endfor %}



        <div class="d-flex justify-content-between mt-3">

            <a href="{{ url_for('admin_dashboard') }}" class="btn btn-outline-secondary">Annulla</a>

            <button type="submit" class="btn btn-success btn-lg px-5 fw-bold">

                <i class="bi bi-check-lg me-2"></i>Salva Tabellino Partita

            </button>

        </div>

    </form>



    <script>

        const ROSTERS = {

            home: {{ home_roster | tojson }},

            away: {{ away_roster | tojson }}

        };



        function playerExistsInTable(side, numStr, nameStr) {

            const tbody = document.getElementById(side + '_tbody');

            const numInputs = tbody.querySelectorAll(`input[name="${side}_number[]"]`);

            const nameInputs = tbody.querySelectorAll(`input[name="${side}_name[]"]`);

            const cleanNum = String(numStr).trim();

            const cleanName = String(nameStr).trim().toLowerCase();



            for (let i = 0; i < nameInputs.length; i++) {

                const existingNum = String(numInputs[i].value).trim();

                const existingName = String(nameInputs[i].value).trim().toLowerCase();

                if (existingNum === cleanNum && existingName === cleanName) {

                    return true;

                }

            }

            return false;

        }



        function addPlayerRow(side, numVal = '', nameVal = '', starterVal = 0) {

            const tbody = document.getElementById(side + '_tbody');

            const tr = document.createElement('tr');

            tr.innerHTML = `

                <td>

                    <input type="text" name="${side}_number[]" class="form-control form-control-sm text-center fw-bold" value="${escapeHtml(numVal)}" placeholder="0 o 00" required>

                </td>

                <td>

                    <input type="text" name="${side}_name[]" class="form-control form-control-sm" value="${escapeHtml(nameVal)}" placeholder="Nome Giocatore" required>

                </td>

                <td class="text-center">

                    <input type="hidden" name="${side}_starter_hidden[]" value="${starterVal ? '1' : '0'}">

                    <input type="checkbox" class="form-check-input" ${starterVal ? 'checked' : ''} onchange="this.previousElementSibling.value = this.checked ? '1' : '0'">

                </td>

                <td><input type="number" name="${side}_minutes[]" class="form-control form-control-sm text-center" value="0" min="0" max="60"></td>

                <td><input type="number" name="${side}_points[]" class="form-control form-control-sm text-center fw-bold text-primary pts-field-${side}" value="0" min="0"></td>

                <td><input type="number" name="${side}_fg2[]" class="form-control form-control-sm text-center" value="0" min="0" oninput="autoCalcRowPoints(this, '${side}')"></td>

                <td><input type="number" name="${side}_fg3[]" class="form-control form-control-sm text-center" value="0" min="0" oninput="autoCalcRowPoints(this, '${side}')"></td>

                <td><input type="number" name="${side}_ftm[]" class="form-control form-control-sm text-center" value="0" min="0" oninput="autoCalcRowPoints(this, '${side}')"></td>

                <td><input type="number" name="${side}_fta[]" class="form-control form-control-sm text-center" value="0" min="0"></td>

                <td><input type="number" name="${side}_fouls[]" class="form-control form-control-sm text-center" value="0" min="0" max="5"></td>

                <td class="text-center">

                    <button type="button" class="btn btn-sm btn-outline-danger py-0 px-1" onclick="this.closest('tr').remove(); updateTeamTotal('${side}');">&times;</button>

                </td>

            `;

            tbody.appendChild(tr);

        }



        function addSelectedFromRoster(side) {

            const sel = document.getElementById(side + '_roster_select');

            if (!sel || !sel.value) return;

            const parts = sel.value.split('|||');

            const numStr = parts[0];

            const nameStr = parts[1];



            if (playerExistsInTable(side, numStr, nameStr)) {

                alert(`Il giocatore #${numStr} ${nameStr} è già presente nel tabellino!`);

                return;

            }

            addPlayerRow(side, numStr, nameStr, 0);

            sel.value = "";

        }



        function loadEntireRoster(side) {

            const list = ROSTERS[side] || [];

            let addedCount = 0;

            list.forEach(p => {

                if (!playerExistsInTable(side, p.number, p.name)) {

                    addPlayerRow(side, p.number, p.name, 0);

                    addedCount++;

                }

            });

            if (addedCount === 0) {

                alert("Tutti i giocatori del roster storico sono già inseriti in questo tabellino.");

            }

        }



        function autoCalcRowPoints(inputEl, side) {

            const tr = inputEl.closest('tr');

            const fg2 = parseInt(tr.querySelector(`input[name="${side}_fg2[]"]`).value) || 0;

            const fg3 = parseInt(tr.querySelector(`input[name="${side}_fg3[]"]`).value) || 0;

            const ftm = parseInt(tr.querySelector(`input[name="${side}_ftm[]"]`).value) || 0;

            const ptsInput = tr.querySelector(`input[name="${side}_points[]"]`);

            ptsInput.value = (fg2 * 2) + (fg3 * 3) + ftm;

            updateTeamTotal(side);

        }



        function updateTeamTotal(side) {

            const ptsInputs = document.querySelectorAll(`.pts-field-${side}`);

            let total = 0;

            ptsInputs.forEach(inp => {

                total += parseInt(inp.value) || 0;

            });

            document.getElementById(side + '_score_input').value = total;

        }



        function recalculateAllScores() {

            updateTeamTotal('home');

            updateTeamTotal('away');

        }



        function escapeHtml(text) {

            if (text === null || text === undefined) return '';

            return String(text)

                .replace(/&/g, "&amp;")

                .replace(/</g, "&lt;")

                .replace(/>/g, "&gt;")

                .replace(/"/g, "&quot;")

                .replace(/'/g, "&#039;");

        }

    </script>

    """, game=game, home_box=home_box, away_box=away_box, home_roster=home_roster, away_roster=away_roster)



    return render_template_string(BASE_LAYOUT, title="Modifica Tabellino", active_page="admin", content=inner)



if __name__ == "__main__":

    app.run(debug=True, host="0.0.0.0", port=5000)

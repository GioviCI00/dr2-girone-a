<!DOCTYPE html>

<html lang="it">

<head>

    <meta charset="UTF-8">

    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>Basket Stats Pro - Campionato Serie C</title>

    <script src="https://cdn.tailwindcss.com"></script>

    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">

    <style>

        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

        body { font-family: 'Inter', sans-serif; background-color: #f1f5f9; color: #0f172a; }

        .tab-active { border-bottom: 3px solid #ea580c; color: #ea580c; font-weight: 700; }

        .card { background: white; border-radius: 0.75rem; box-shadow: 0 1px 3px rgba(0,0,0,0.08); border: 1px solid #e2e8f0; }

        .btn-orange { background-color: #ea580c; color: white; transition: all 0.2s; }

        .btn-orange:hover { background-color: #c2410c; }

        .table-container { overflow-x: auto; }

        th { white-space: nowrap; }

        td { white-space: nowrap; }

        .badge-starter { background-color: #fef3c7; color: #b45309; border: 1px solid #f59e0b; padding: 1px 6px; border-radius: 4px; font-size: 0.7rem; font-weight: 700; }

        /* Custom scrollbar */

        ::-webkit-scrollbar { width: 6px; height: 6px; }

        ::-webkit-scrollbar-track { background: #f1f5f9; }

        ::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 3px; }

        ::-webkit-scrollbar-thumb:hover { background: #94a3b8; }

    </style>

</head>

<body class="min-h-screen flex flex-col">



    <!-- Navbar -->

    <header class="bg-slate-900 text-white shadow-md sticky top-0 z-40">

        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">

            <div class="flex justify-between items-center h-16">

                <div class="flex items-center space-x-3 cursor-pointer" onclick="switchTab('dashboard')">

                    <div class="bg-orange-600 p-2 rounded-lg">

                        <i class="fa-solid fa-basketball text-xl text-white"></i>

                    </div>

                    <div>

                        <span class="font-bold text-lg tracking-tight">BASKET STATS <span class="text-orange-500">PRO</span></span>

                        <span class="block text-xs text-slate-400">Analisi & Scouting v2.4.4</span>

                    </div>

                </div>



                <!-- Desktop Navigation -->

                <nav class="hidden md:flex space-x-6">

                    <button onclick="switchTab('dashboard')" id="nav-dashboard" class="py-5 px-2 text-sm font-medium text-slate-300 hover:text-white tab-active">

                        <i class="fa-solid fa-chart-line mr-1.5"></i>Dashboard

                    </button>

                    <button onclick="switchTab('teams')" id="nav-teams" class="py-5 px-2 text-sm font-medium text-slate-300 hover:text-white">

                        <i class="fa-solid fa-shield-halved mr-1.5"></i>Squadre & Roster

                    </button>

                    <button onclick="switchTab('matches')" id="nav-matches" class="py-5 px-2 text-sm font-medium text-slate-300 hover:text-white">

                        <i class="fa-solid fa-calendar-days mr-1.5"></i>Partite & Tabellini

                    </button>

                    <button onclick="switchTab('scouting')" id="nav-scouting" class="py-5 px-2 text-sm font-medium text-slate-300 hover:text-white">

                        <i class="fa-solid fa-binoculars mr-1.5"></i>Scouting Avversari

                    </button>

                    <button onclick="switchTab('data')" id="nav-data" class="py-5 px-2 text-sm font-medium text-slate-300 hover:text-white">

                        <i class="fa-solid fa-database mr-1.5"></i>Backup Dati

                    </button>

                </nav>



                <!-- Mobile menu button -->

                <div class="md:hidden">

                    <button onclick="toggleMobileMenu()" class="text-slate-300 hover:text-white p-2">

                        <i class="fa-solid fa-bars text-xl"></i>

                    </button>

                </div>

            </div>

        </div>

        <!-- Mobile Navigation -->

        <div id="mobile-menu" class="hidden md:hidden bg-slate-800 px-4 pt-2 pb-4 space-y-1">

            <button onclick="switchTab('dashboard'); toggleMobileMenu()" class="block w-full text-left py-2 px-3 rounded text-base font-medium text-white hover:bg-slate-700">Dashboard</button>

            <button onclick="switchTab('teams'); toggleMobileMenu()" class="block w-full text-left py-2 px-3 rounded text-base font-medium text-white hover:bg-slate-700">Squadre & Roster</button>

            <button onclick="switchTab('matches'); toggleMobileMenu()" class="block w-full text-left py-2 px-3 rounded text-base font-medium text-white hover:bg-slate-700">Partite & Tabellini</button>

            <button onclick="switchTab('scouting'); toggleMobileMenu()" class="block w-full text-left py-2 px-3 rounded text-base font-medium text-white hover:bg-slate-700">Scouting Avversari</button>

            <button onclick="switchTab('data'); toggleMobileMenu()" class="block w-full text-left py-2 px-3 rounded text-base font-medium text-white hover:bg-slate-700">Backup Dati</button>

        </div>

    </header>



    <!-- Main Content -->

    <main class="flex-grow max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">

        

        <!-- ==================== TAB 1: DASHBOARD ==================== -->

        <section id="tab-dashboard" class="space-y-6">

            <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">

                <div>

                    <h1 class="text-2xl font-bold text-slate-900">Panoramica Campionato</h1>

                    <p class="text-sm text-slate-500">Classifica, migliori realizzatori e metriche di squadra</p>

                </div>

                <button onclick="openMatchModal()" class="btn-orange px-4 py-2 rounded-lg text-sm font-semibold shadow-sm flex items-center">

                    <i class="fa-solid fa-plus mr-2"></i> Inserisci Nuovo Tabellino

                </button>

            </div>



            <!-- KPI Cards -->

            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4" id="dashboard-kpis">

                <!-- Populated by JS -->

            </div>



            <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">

                <!-- Classifica -->

                <div class="card p-5 lg:col-span-2">

                    <div class="flex justify-between items-center mb-4">

                        <h2 class="text-lg font-bold text-slate-800"><i class="fa-solid fa-trophy text-orange-500 mr-2"></i>Classifica Campionato</h2>

                    </div>

                    <div class="table-container">

                        <table class="w-full text-left border-collapse">

                            <thead>

                                <tr class="border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase bg-slate-50">

                                    <th class="py-3 px-3">Pos</th>

                                    <th class="py-3 px-3">Squadra</th>

                                    <th class="py-3 px-2 text-center">PT</th>

                                    <th class="py-3 px-2 text-center">G</th>

                                    <th class="py-3 px-2 text-center">V</th>

                                    <th class="py-3 px-2 text-center">P</th>

                                    <th class="py-3 px-2 text-center">PF</th>

                                    <th class="py-3 px-2 text-center">PS</th>

                                    <th class="py-3 px-2 text-center">Diff</th>

                                </tr>

                            </thead>

                            <tbody id="standings-body" class="divide-y divide-slate-100 text-sm">

                                <!-- Populated by JS -->

                            </tbody>

                        </table>

                    </div>

                </div>



                <!-- Top Scorers -->

                <div class="card p-5">

                    <h2 class="text-lg font-bold text-slate-800 mb-4"><i class="fa-solid fa-fire text-orange-500 mr-2"></i>Top 10 Marcatori (PPG)</h2>

                    <div id="top-scorers-list" class="space-y-3">

                        <!-- Populated by JS -->

                    </div>

                </div>

            </div>

        </section>



        <!-- ==================== TAB 2: SQUADRE & ROSTER ==================== -->

        <section id="tab-teams" class="hidden space-y-6">

            <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">

                <div>

                    <h1 class="text-2xl font-bold text-slate-900">Squadre & Statistiche Giocatori</h1>

                    <p class="text-sm text-slate-500">Seleziona una squadra per visualizzare il roster e le medie individuali</p>

                </div>

                <div class="flex gap-2 w-full sm:w-auto">

                    <select id="team-selector" onchange="renderTeamDetails()" class="bg-white border border-slate-300 rounded-lg px-3 py-2 text-sm font-medium text-slate-700 focus:outline-none focus:ring-2 focus:ring-orange-500 w-full sm:w-64">

                        <!-- Populated by JS -->

                    </select>

                    <button onclick="openNewTeamModal()" class="bg-slate-800 hover:bg-slate-700 text-white px-3 py-2 rounded-lg text-sm font-medium whitespace-nowrap">

                        <i class="fa-solid fa-plus"></i> Squadra

                    </button>

                </div>

            </div>



            <!-- Team Summary Header -->

            <div id="team-header-stats" class="card p-5">

                <!-- Populated by JS -->

            </div>



            <!-- Player Stats Table (Aggiornata con sole colonne disponibili/derivabili) -->

            <div class="card p-5">

                <div class="flex justify-between items-center mb-4">

                    <h2 class="text-lg font-bold text-slate-800">Statistiche Giocatori (Medie & Totali)</h2>

                    <span class="text-xs text-slate-500"><span class="badge-starter">5B</span> = Partenze in Quintetto Base</span>

                </div>

                <div class="table-container">

                    <table class="w-full text-left border-collapse">

                        <thead>

                            <tr class="border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase bg-slate-50">

                                <th class="py-3 px-2 text-center">#</th>

                                <th class="py-3 px-3">Giocatore</th>

                                <th class="py-3 px-2 text-center" title="Partite Giocate">PG</th>

                                <th class="py-3 px-2 text-center" title="Partite in Quintetto Base">5B</th>

                                <th class="py-3 px-2 text-center" title="Minuti per Partita">MIN</th>

                                <th class="py-3 px-2 text-center bg-orange-50 text-orange-800" title="Punti per Partita">PPG</th>

                                <th class="py-3 px-2 text-center" title="Punti Totali">PTS Tot</th>

                                <th class="py-3 px-2 text-center" title="Tiri da 2 Realizzati per Partita">2PM</th>

                                <th class="py-3 px-2 text-center" title="Tiri da 3 Realizzati per Partita">3PM</th>

                                <th class="py-3 px-2 text-center" title="Tiri Liberi Realizzati/Tentati">FT (R/T)</th>

                                <th class="py-3 px-2 text-center" title="Percentuale Tiri Liberi">FT%</th>

                                <th class="py-3 px-2 text-center" title="Falli Commessi per Partita">PF</th>

                            </tr>

                        </thead>

                        <tbody id="team-players-body" class="divide-y divide-slate-100 text-sm">

                            <!-- Populated by JS -->

                        </tbody>

                    </table>

                </div>

            </div>

        </section>



        <!-- ==================== TAB 3: PARTITE & TABELLINI ==================== -->

        <section id="tab-matches" class="hidden space-y-6">

            <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">

                <div>

                    <h1 class="text-2xl font-bold text-slate-900">Partite & Tabellini</h1>

                    <p class="text-sm text-slate-500">Storico incontri disputati, risultati e modifica tabellini</p>

                </div>

                <div class="flex gap-2">

                    <select id="match-filter-team" onchange="renderMatchesList()" class="bg-white border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-700">

                        <option value="ALL">Tutte le squadre</option>

                    </select>

                    <button onclick="openMatchModal()" class="btn-orange px-4 py-2 rounded-lg text-sm font-semibold shadow-sm">

                        <i class="fa-solid fa-plus mr-1"></i> Nuova Partita

                    </button>

                </div>

            </div>



            <div id="matches-list" class="grid grid-cols-1 md:grid-cols-2 gap-4">

                <!-- Populated by JS -->

            </div>

        </section>



        <!-- ==================== TAB 4: SCOUTING AVVERSARI ==================== -->

        <section id="tab-scouting" class="hidden space-y-6">

            <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">

                <div>

                    <h1 class="text-2xl font-bold text-slate-900">Scouting & Analisi Tattica</h1>

                    <p class="text-sm text-slate-500">Analisi approfondita del quintetto tipo, distribuzione punti e minacce offensive</p>

                </div>

                <select id="scouting-team-selector" onchange="renderScoutingReport()" class="bg-white border border-slate-300 rounded-lg px-4 py-2 text-sm font-bold text-slate-800 focus:ring-2 focus:ring-orange-500 w-full sm:w-72">

                    <!-- Populated by JS -->

                </select>

            </div>



            <!-- Scouting Content Container -->

            <div id="scouting-content" class="space-y-6">

                <!-- Populated by JS -->

            </div>

        </section>



        <!-- ==================== TAB 5: BACKUP DATI ==================== -->

        <section id="tab-data" class="hidden space-y-6">

            <div>

                <h1 class="text-2xl font-bold text-slate-900">Gestione & Backup Dati</h1>

                <p class="text-sm text-slate-500">Esporta i dati in JSON per salvarli o trasferirli su un altro dispositivo</p>

            </div>



            <div class="grid grid-cols-1 md:grid-cols-2 gap-6">

                <div class="card p-6 space-y-4">

                    <div class="flex items-center space-x-3 text-slate-800">

                        <i class="fa-solid fa-download text-2xl text-orange-600"></i>

                        <h2 class="text-lg font-bold">Esporta Database</h2>

                    </div>

                    <p class="text-sm text-slate-600">Scarica un file JSON contenente tutte le squadre, i giocatori e i tabellini inseriti fino ad ora.</p>

                    <button onclick="exportData()" class="bg-slate-800 hover:bg-slate-700 text-white px-4 py-2.5 rounded-lg text-sm font-semibold w-full">

                        <i class="fa-solid fa-file-export mr-2"></i> Scarica Backup (.json)

                    </button>

                </div>



                <div class="card p-6 space-y-4">

                    <div class="flex items-center space-x-3 text-slate-800">

                        <i class="fa-solid fa-upload text-2xl text-blue-600"></i>

                        <h2 class="text-lg font-bold">Importa Database</h2>

                    </div>

                    <p class="text-sm text-slate-600">Carica un file di backup precedentemente salvato. Attenzione: sovrascriverà i dati attuali.</p>

                    <input type="file" id="import-file" accept=".json" class="block w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100">

                    <button onclick="importData()" class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2.5 rounded-lg text-sm font-semibold w-full">

                        <i class="fa-solid fa-file-import mr-2"></i> Carica Dati da File

                    </button>

                </div>

            </div>



            <div class="card p-6 border-red-200 bg-red-50/30">

                <h3 class="text-md font-bold text-red-700 mb-2">Zona Pericolo</h3>

                <p class="text-sm text-slate-600 mb-4">Ripristina i dati dimostrativi iniziali o svuota completamente l'archivio.</p>

                <div class="flex flex-wrap gap-3">

                    <button onclick="resetToDemoData()" class="bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 px-4 py-2 rounded-lg text-sm font-medium">

                        Ripristina Dati Demo

                    </button>

                    <button onclick="clearAllData()" class="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-lg text-sm font-medium">

                        Cancella Tutto

                    </button>

                </div>

            </div>

        </section>



    </main>



    <!-- ==================== MODAL: INSERISCI / MODIFICA PARTITA ==================== -->

    <div id="match-modal" class="fixed inset-0 bg-slate-900/70 backdrop-blur-sm hidden z-50 overflow-y-auto">

        <div class="min-h-screen px-4 py-8 flex items-center justify-center">

            <div class="bg-white rounded-xl shadow-2xl max-w-6xl w-full overflow-hidden">

                <!-- Modal Header -->

                <div class="bg-slate-900 text-white px-6 py-4 flex justify-between items-center">

                    <h3 class="text-lg font-bold" id="match-modal-title">Inserisci Tabellino Partita</h3>

                    <button onclick="closeMatchModal()" class="text-slate-400 hover:text-white text-xl">&times;</button>

                </div>



                <!-- Modal Body -->

                <div class="p-6 space-y-6">

                    <input type="hidden" id="edit-match-id">

                    

                    <!-- Match Info -->

                    <div class="grid grid-cols-1 md:grid-cols-4 gap-4 bg-slate-50 p-4 rounded-lg border border-slate-200">

                        <div>

                            <label class="block text-xs font-bold text-slate-600 uppercase mb-1">Data / Giornata</label>

                            <input type="text" id="match-date" placeholder="es. Giornata 5 - 12/11" class="w-full border border-slate-300 rounded px-3 py-2 text-sm">

                        </div>

                        <div>

                            <label class="block text-xs font-bold text-slate-600 uppercase mb-1">Squadra Casa</label>

                            <select id="match-home-team" onchange="onTeamSelectChange('home')" class="w-full border border-slate-300 rounded px-3 py-2 text-sm font-semibold"></select>

                        </div>

                        <div>

                            <label class="block text-xs font-bold text-slate-600 uppercase mb-1">Squadra Trasferta</label>

                            <select id="match-away-team" onchange="onTeamSelectChange('away')" class="w-full border border-slate-300 rounded px-3 py-2 text-sm font-semibold"></select>

                        </div>

                        <div class="flex items-end justify-center">

                            <div class="text-center bg-white px-4 py-1.5 rounded border border-slate-300 w-full">

                                <span class="text-xs text-slate-400 block">Punteggio Calcolato</span>

                                <span class="text-xl font-black text-slate-800" id="live-score-display">0 - 0</span>

                            </div>

                        </div>

                    </div>



                    <!-- Two Teams Boxscores -->

                    <div class="grid grid-cols-1 xl:grid-cols-2 gap-6">

                        <!-- HOME TEAM -->

                        <div class="border border-slate-200 rounded-lg p-4 bg-white">

                            <div class="flex flex-wrap justify-between items-center gap-2 mb-3 pb-2 border-b">

                                <h4 class="font-bold text-orange-600" id="home-boxscore-title">Casa</h4>

                                <div class="flex flex-wrap gap-1.5">

                                    <button type="button" onclick="loadRosterIntoBoxscore('home')" class="text-xs bg-orange-50 hover:bg-orange-100 text-orange-700 border border-orange-200 px-2.5 py-1 rounded font-semibold" title="Carica tutti i giocatori conosciuti del roster">

                                        <i class="fa-solid fa-users mr-1"></i> Carica Roster

                                    </button>

                                    <button type="button" onclick="addPlayerRow('home')" class="text-xs bg-slate-800 hover:bg-slate-700 text-white px-2.5 py-1 rounded font-medium">

                                        + Nuovo Giocatore

                                    </button>

                                </div>

                            </div>

                            <!-- Quick single player select from roster -->

                            <div class="mb-3 flex gap-2">

                                <select id="home-roster-quick-select" class="text-xs border border-slate-300 rounded px-2 py-1.5 flex-grow bg-slate-50 text-slate-700">

                                    <option value="">-- Seleziona singolo giocatore dal roster --</option>

                                </select>

                                <button type="button" onclick="addSelectedRosterPlayer('home')" class="text-xs bg-slate-200 hover:bg-slate-300 text-slate-800 px-3 py-1.5 rounded font-semibold">

                                    Aggiungi

                                </button>

                            </div>

                            <div class="table-container">

                                <table class="w-full text-xs">

                                    <thead>

                                        <tr class="text-slate-500 border-b bg-slate-50">

                                            <th class="py-1.5 px-1 text-center" title="Quintetto Base">5B</th>

                                            <th class="py-1.5 px-1 text-center w-12">N°</th>

                                            <th class="py-1.5 px-1 text-left">Nome</th>

                                            <th class="py-1.5 px-1 text-center w-12">MIN</th>

                                            <th class="py-1.5 px-1 text-center w-12 bg-orange-50">PTS</th>

                                            <th class="py-1.5 px-1 text-center w-10">2PM</th>

                                            <th class="py-1.5 px-1 text-center w-10">3PM</th>

                                            <th class="py-1.5 px-1 text-center w-10">FTM</th>

                                            <th class="py-1.5 px-1 text-center w-10">FTA</th>

                                            <th class="py-1.5 px-1 text-center w-10">PF</th>

                                            <th class="py-1.5 px-1"></th>

                                        </tr>

                                    </thead>

                                    <tbody id="home-players-inputs" class="divide-y divide-slate-100"></tbody>

                                </table>

                            </div>

                        </div>



                        <!-- AWAY TEAM -->

                        <div class="border border-slate-200 rounded-lg p-4 bg-white">

                            <div class="flex flex-wrap justify-between items-center gap-2 mb-3 pb-2 border-b">

                                <h4 class="font-bold text-blue-600" id="away-boxscore-title">Trasferta</h4>

                                <div class="flex flex-wrap gap-1.5">

                                    <button type="button" onclick="loadRosterIntoBoxscore('away')" class="text-xs bg-blue-50 hover:bg-blue-100 text-blue-700 border border-blue-200 px-2.5 py-1 rounded font-semibold" title="Carica tutti i giocatori conosciuti del roster">

                                        <i class="fa-solid fa-users mr-1"></i> Carica Roster

                                    </button>

                                    <button type="button" onclick="addPlayerRow('away')" class="text-xs bg-slate-800 hover:bg-slate-700 text-white px-2.5 py-1 rounded font-medium">

                                        + Nuovo Giocatore

                                    </button>

                                </div>

                            </div>

                            <!-- Quick single player select from roster -->

                            <div class="mb-3 flex gap-2">

                                <select id="away-roster-quick-select" class="text-xs border border-slate-300 rounded px-2 py-1.5 flex-grow bg-slate-50 text-slate-700">

                                    <option value="">-- Seleziona singolo giocatore dal roster --</option>

                                </select>

                                <button type="button" onclick="addSelectedRosterPlayer('away')" class="text-xs bg-slate-200 hover:bg-slate-300 text-slate-800 px-3 py-1.5 rounded font-semibold">

                                    Aggiungi

                                </button>

                            </div>

                            <div class="table-container">

                                <table class="w-full text-xs">

                                    <thead>

                                        <tr class="text-slate-500 border-b bg-slate-50">

                                            <th class="py-1.5 px-1 text-center" title="Quintetto Base">5B</th>

                                            <th class="py-1.5 px-1 text-center w-12">N°</th>

                                            <th class="py-1.5 px-1 text-left">Nome</th>

                                            <th class="py-1.5 px-1 text-center w-12">MIN</th>

                                            <th class="py-1.5 px-1 text-center w-12 bg-blue-50">PTS</th>

                                            <th class="py-1.5 px-1 text-center w-10">2PM</th>

                                            <th class="py-1.5 px-1 text-center w-10">3PM</th>

                                            <th class="py-1.5 px-1 text-center w-10">FTM</th>

                                            <th class="py-1.5 px-1 text-center w-10">FTA</th>

                                            <th class="py-1.5 px-1 text-center w-10">PF</th>

                                            <th class="py-1.5 px-1"></th>

                                        </tr>

                                    </thead>

                                    <tbody id="away-players-inputs" class="divide-y divide-slate-100"></tbody>

                                </table>

                            </div>

                        </div>

                    </div>

                </div>



                <!-- Modal Footer -->

                <div class="bg-slate-50 px-6 py-4 border-t flex justify-end space-x-3">

                    <button onclick="closeMatchModal()" class="px-4 py-2 border border-slate-300 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-100">Annulla</button>

                    <button onclick="saveMatch()" class="btn-orange px-6 py-2 rounded-lg text-sm font-bold shadow">Salva Tabellino</button>

                </div>

            </div>

        </div>

    </div>



    <!-- ==================== MODAL: DETTAGLIO PARTITA ==================== -->

    <div id="view-match-modal" class="fixed inset-0 bg-slate-900/70 backdrop-blur-sm hidden z-50 overflow-y-auto">

        <div class="min-h-screen px-4 py-8 flex items-center justify-center">

            <div class="bg-white rounded-xl shadow-2xl max-w-4xl w-full overflow-hidden">

                <div class="bg-slate-900 text-white px-6 py-4 flex justify-between items-center">

                    <h3 class="text-lg font-bold" id="view-match-title">Tabellino Ufficiale</h3>

                    <button onclick="document.getElementById('view-match-modal').classList.add('hidden')" class="text-slate-400 hover:text-white text-xl">&times;</button>

                </div>

                <div id="view-match-body" class="p-6 space-y-6">

                    <!-- Populated by JS -->

                </div>

            </div>

        </div>

    </div>



    <!-- ==================== MODAL: NUOVA SQUADRA ==================== -->

    <div id="team-modal" class="fixed inset-0 bg-slate-900/70 backdrop-blur-sm hidden z-50 flex items-center justify-center px-4">

        <div class="bg-white rounded-xl shadow-xl max-w-md w-full p-6 space-y-4">

            <h3 class="text-lg font-bold text-slate-900">Aggiungi Nuova Squadra</h3>

            <div>

                <label class="block text-xs font-bold text-slate-600 uppercase mb-1">Nome Squadra</label>

                <input type="text" id="new-team-name" placeholder="es. Virtus Basket" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">

            </div>

            <div class="flex justify-end space-x-2 pt-2">

                <button onclick="document.getElementById('team-modal').classList.add('hidden')" class="px-4 py-2 border rounded-lg text-sm">Annulla</button>

                <button onclick="saveNewTeam()" class="btn-orange px-4 py-2 rounded-lg text-sm font-semibold">Salva</button>

            </div>

        </div>

    </div>



    <script>

        // ==================== STATE & STORAGE ====================

        const STORAGE_KEY = 'basket_stats_pro_v2_4';

        let appData = {

            teams: [],

            matches: []

        };

        let scoutingChartInstance = null;



        // Helper per formattare e ordinare i numeri di maglia (distinguendo "0" da "00")

        function normalizeJerseyNumber(val) {

            if (val === undefined || val === null) return "";

            const str = String(val).trim();

            if (str === "00") return "00";

            if (str === "0") return "0";

            const num = parseInt(str, 10);

            return isNaN(num) ? str : String(num);

        }



        function sortJerseyNumbers(a, b) {

            const numA = normalizeJerseyNumber(a);

            const numB = normalizeJerseyNumber(b);

            if (numA === numB) return 0;

            if (numA === "0") return -1;

            if (numB === "0") return 1;

            if (numA === "00") return -1;

            if (numB === "00") return 1;

            const intA = parseInt(numA, 10);

            const intB = parseInt(numB, 10);

            if (!isNaN(intA) && !isNaN(intB)) return intA - intB;

            return numA.localeCompare(numB);

        }



        // Demo Data Initialization

        function getDemoData() {

            return {

                teams: [

                    { id: 't1', name: 'Olimpia Basket' },

                    { id: 't2', name: 'Virtus Libertas' },

                    { id: 't3', name: 'Polisportiva Aurora' },

                    { id: 't4', name: 'Pallacanestro Adriatica' }

                ],

                matches: [

                    {

                        id: 'm1',

                        date: 'Giornata 1',

                        homeTeamId: 't1',

                        awayTeamId: 't2',

                        homeStats: [

                            { starter: true, number: '0', name: 'Marco Rossi', min: 32, pts: 22, fg2m: 5, fg3m: 3, ftm: 3, fta: 4, pf: 2 },

                            { starter: true, number: '00', name: 'Luca Bianchi', min: 28, pts: 14, fg2m: 4, fg3m: 1, ftm: 3, fta: 4, pf: 3 },

                            { starter: true, number: '11', name: 'Andrea Verdi', min: 30, pts: 18, fg2m: 3, fg3m: 4, ftm: 0, fta: 0, pf: 1 },

                            { starter: true, number: '15', name: 'Matteo Neri', min: 25, pts: 10, fg2m: 4, fg3m: 0, ftm: 2, fta: 2, pf: 4 },

                            { starter: true, number: '23', name: 'Davide Gialli', min: 27, pts: 12, fg2m: 6, fg3m: 0, ftm: 0, fta: 2, pf: 2 },

                            { starter: false, number: '8', name: 'Simone Conti', min: 18, pts: 6, fg2m: 0, fg3m: 2, ftm: 0, fta: 0, pf: 1 }

                        ],

                        awayStats: [

                            { starter: true, number: '00', name: 'Filippo Gallo', min: 34, pts: 24, fg2m: 6, fg3m: 3, ftm: 3, fta: 3, pf: 2 },

                            { starter: true, number: '7', name: 'Lorenzo Costa', min: 29, pts: 15, fg2m: 3, fg3m: 2, ftm: 3, fta: 4, pf: 3 },

                            { starter: true, number: '12', name: 'Giovanni Fontana', min: 31, pts: 11, fg2m: 4, fg3m: 1, ftm: 0, fta: 1, pf: 4 },

                            { starter: true, number: '21', name: 'Riccardo Moretti', min: 26, pts: 14, fg2m: 5, fg3m: 0, ftm: 4, fta: 6, pf: 3 },

                            { starter: true, number: '33', name: 'Alessandro Barbieri', min: 24, pts: 8, fg2m: 4, fg3m: 0, ftm: 0, fta: 0, pf: 5 },

                            { starter: false, number: '10', name: 'Federico Mariani', min: 16, pts: 5, fg2m: 1, fg3m: 1, ftm: 0, fta: 0, pf: 1 }

                        ]

                    },

                    {

                        id: 'm2',

                        date: 'Giornata 2',

                        homeTeamId: 't3',

                        awayTeamId: 't1',

                        homeStats: [

                            { starter: true, number: '5', name: 'Stefano Rinaldi', min: 33, pts: 19, fg2m: 4, fg3m: 3, ftm: 2, fta: 2, pf: 2 },

                            { starter: true, number: '9', name: 'Nicola Leone', min: 30, pts: 16, fg2m: 5, fg3m: 1, ftm: 3, fta: 5, pf: 3 },

                            { starter: true, number: '14', name: 'Emanuele Longo', min: 28, pts: 12, fg2m: 6, fg3m: 0, ftm: 0, fta: 2, pf: 4 },

                            { starter: true, number: '22', name: 'Daniele Gentile', min: 25, pts: 9, fg2m: 0, fg3m: 3, ftm: 0, fta: 0, pf: 2 },

                            { starter: true, number: '30', name: 'Gabriele Martinelli', min: 24, pts: 10, fg2m: 4, fg3m: 0, ftm: 2, fta: 2, pf: 3 }

                        ],

                        awayStats: [

                            { starter: true, number: '0', name: 'Marco Rossi', min: 35, pts: 26, fg2m: 6, fg3m: 4, ftm: 2, fta: 2, pf: 1 },

                            { starter: true, number: '00', name: 'Luca Bianchi', min: 30, pts: 12, fg2m: 3, fg3m: 2, ftm: 0, fta: 0, pf: 2 },

                            { starter: true, number: '11', name: 'Andrea Verdi', min: 28, pts: 15, fg2m: 2, fg3m: 3, ftm: 2, fta: 2, pf: 3 },

                            { starter: true, number: '15', name: 'Matteo Neri', min: 27, pts: 14, fg2m: 5, fg3m: 0, ftm: 4, fta: 5, pf: 3 },

                            { starter: true, number: '23', name: 'Davide Gialli', min: 22, pts: 8, fg2m: 4, fg3m: 0, ftm: 0, fta: 0, pf: 4 },

                            { starter: false, number: '8', name: 'Simone Conti', min: 18, pts: 9, fg2m: 0, fg3m: 3, ftm: 0, fta: 0, pf: 2 }

                        ]

                    }

                ]

            };

        }



        function loadData() {

            const raw = localStorage.getItem(STORAGE_KEY);

            if (raw) {

                try {

                    appData = JSON.parse(raw);

                    // Assicura normalizzazione numeri maglia su vecchi salvataggi

                    appData.matches.forEach(m => {

                        m.homeStats.forEach(p => p.number = normalizeJerseyNumber(p.number));

                        m.awayStats.forEach(p => p.number = normalizeJerseyNumber(p.number));

                    });

                } catch (e) {

                    appData = getDemoData();

                }

            } else {

                appData = getDemoData();

                saveDataToStorage();

            }

        }



        function saveDataToStorage() {

            localStorage.setItem(STORAGE_KEY, JSON.stringify(appData));

        }



        // ==================== NAVIGATION ====================

        function switchTab(tabId) {

            ['dashboard', 'teams', 'matches', 'scouting', 'data'].forEach(t => {

                document.getElementById(`tab-${t}`).classList.add('hidden');

                const navBtn = document.getElementById(`nav-${t}`);

                if (navBtn) navBtn.classList.remove('tab-active');

            });

            document.getElementById(`tab-${tabId}`).classList.remove('hidden');

            const activeNav = document.getElementById(`nav-${tabId}`);

            if (activeNav) activeNav.classList.add('tab-active');



            if (tabId === 'dashboard') renderDashboard();

            if (tabId === 'teams') { populateTeamSelectors(); renderTeamDetails(); }

            if (tabId === 'matches') { populateTeamSelectors(); renderMatchesList(); }

            if (tabId === 'scouting') { populateTeamSelectors(); renderScoutingReport(); }

        }



        function toggleMobileMenu() {

            document.getElementById('mobile-menu').classList.toggle('hidden');

        }



        // ==================== AGGREGATION HELPERS ====================

        function getTeamName(teamId) {

            const t = appData.teams.find(x => x.id === teamId);

            return t ? t.name : 'Squadra Sconosciuta';

        }



        function calcTeamScore(statsArray) {

            return statsArray.reduce((sum, p) => sum + (Number(p.pts) || 0), 0);

        }



        // Ricava il roster storico di una squadra (chiave univoca: numero normalizzato + nome)

        function getTeamKnownRoster(teamId) {

            const rosterMap = {};

            appData.matches.forEach(m => {

                let stats = null;

                if (m.homeTeamId === teamId) stats = m.homeStats;

                else if (m.awayTeamId === teamId) stats = m.awayStats;



                if (stats) {

                    stats.forEach(p => {

                        const num = normalizeJerseyNumber(p.number);

                        const name = (p.name || '').trim();

                        if (!name && !num) return;

                        const key = `${num}__${name.toLowerCase()}`;

                        if (!rosterMap[key]) {

                            rosterMap[key] = {

                                number: num,

                                name: name,

                                games: 0,

                                starts: 0

                            };

                        }

                        rosterMap[key].games += 1;

                        if (p.starter) rosterMap[key].starts += 1;

                    });

                }

            });



            return Object.values(rosterMap).sort((a, b) => sortJerseyNumbers(a.number, b.number));

        }



        function computeAllStats() {

            const standings = {};

            const playersMap = {}; // key: teamId + '_' + jerseyNumber + '_' + playerName



            appData.teams.forEach(t => {

                standings[t.id] = {

                    id: t.id, name: t.name,

                    gp: 0, w: 0, l: 0, pts: 0, pf: 0, pa: 0,

                    fg2m: 0, fg3m: 0, ftm: 0, fta: 0, fouls: 0

                };

            });



            appData.matches.forEach(m => {

                const homeScore = calcTeamScore(m.homeStats);

                const awayScore = calcTeamScore(m.awayStats);



                if (standings[m.homeTeamId]) {

                    standings[m.homeTeamId].gp++;

                    standings[m.homeTeamId].pf += homeScore;

                    standings[m.homeTeamId].pa += awayScore;

                    if (homeScore > awayScore) { standings[m.homeTeamId].w++; standings[m.homeTeamId].pts += 2; }

                    else { standings[m.homeTeamId].l++; }

                }



                if (standings[m.awayTeamId]) {

                    standings[m.awayTeamId].gp++;

                    standings[m.awayTeamId].pf += awayScore;

                    standings[m.awayTeamId].pa += homeScore;

                    if (awayScore > homeScore) { standings[m.awayTeamId].w++; standings[m.awayTeamId].pts += 2; }

                    else { standings[m.awayTeamId].l++; }

                }



                const processPlayerList = (teamId, list) => {

                    list.forEach(p => {

                        const num = normalizeJerseyNumber(p.number);

                        const cleanName = (p.name || 'Sconosciuto').trim();

                        if (standings[teamId]) {

                            standings[teamId].fg2m += Number(p.fg2m) || 0;

                            standings[teamId].fg3m += Number(p.fg3m) || 0;

                            standings[teamId].ftm += Number(p.ftm) || 0;

                            standings[teamId].fta += Number(p.fta) || 0;

                            standings[teamId].fouls += Number(p.pf) || 0;

                        }



                        // Chiave univoca che distingue 0 da 00

                        const pKey = `${teamId}__${num}__${cleanName.toLowerCase()}`;

                        if (!playersMap[pKey]) {

                            playersMap[pKey] = {

                                key: pKey,

                                teamId,

                                teamName: getTeamName(teamId),

                                number: num,

                                name: cleanName,

                                gp: 0, starts: 0, min: 0, pts: 0,

                                fg2m: 0, fg3m: 0, ftm: 0, fta: 0, pf: 0

                            };

                        }

                        const rec = playersMap[pKey];

                        rec.gp++;

                        if (p.starter) rec.starts++;

                        rec.min += Number(p.min) || 0;

                        rec.pts += Number(p.pts) || 0;

                        rec.fg2m += Number(p.fg2m) || 0;

                        rec.fg3m += Number(p.fg3m) || 0;

                        rec.ftm += Number(p.ftm) || 0;

                        rec.fta += Number(p.fta) || 0;

                        rec.pf += Number(p.pf) || 0;

                    });

                };



                processPlayerList(m.homeTeamId, m.homeStats);

                processPlayerList(m.awayTeamId, m.awayStats);

            });



            const standingsArray = Object.values(standings).sort((a, b) => {

                if (b.pts !== a.pts) return b.pts - a.pts;

                return (b.pf - b.pa) - (a.pf - a.pa);

            });



            const playersArray = Object.values(playersMap).map(p => ({

                ...p,

                ppg: p.gp ? (p.pts / p.gp) : 0,

                mpg: p.gp ? (p.min / p.gp) : 0,

                fg2pg: p.gp ? (p.fg2m / p.gp) : 0,

                fg3pg: p.gp ? (p.fg3m / p.gp) : 0,

                pfpg: p.gp ? (p.pf / p.gp) : 0,

                ftPct: p.fta ? ((p.ftm / p.fta) * 100) : 0

            }));



            return { standings: standingsArray, players: playersArray };

        }



        // ==================== DASHBOARD RENDER ====================

        function renderDashboard() {

            const { standings, players } = computeAllStats();



            // KPIs

            const totalMatches = appData.matches.length;

            const totalPoints = standings.reduce((acc, t) => acc + t.pf, 0);

            const avgPointsPerGame = totalMatches ? (totalPoints / (totalMatches * 2)).toFixed(1) : '0.0';

            const topScorer = [...players].sort((a, b) => b.ppg - a.ppg)[0];

            const bestOffense = [...standings].filter(t => t.gp > 0).sort((a, b) => (b.pf / b.gp) - (a.pf / a.gp))[0];



            document.getElementById('dashboard-kpis').innerHTML = `

                <div class="card p-4 border-l-4 border-orange-500">

                    <span class="text-xs font-bold text-slate-400 uppercase">Partite Registrate</span>

                    <div class="text-2xl font-black text-slate-800 mt-1">${totalMatches}</div>

                    <span class="text-xs text-slate-500">${appData.teams.length} squadre attive</span>

                </div>

                <div class="card p-4 border-l-4 border-blue-500">

                    <span class="text-xs font-bold text-slate-400 uppercase">Media Punti Squadra</span>

                    <div class="text-2xl font-black text-slate-800 mt-1">${avgPointsPerGame} <span class="text-sm font-normal text-slate-500">PPG</span></div>

                    <span class="text-xs text-slate-500">Media globale campionato</span>

                </div>

                <div class="card p-4 border-l-4 border-emerald-500">

                    <span class="text-xs font-bold text-slate-400 uppercase">Miglior Realizzatore</span>

                    <div class="text-lg font-black text-slate-800 mt-1 truncate">${topScorer ? topScorer.name : '-'}</div>

                    <span class="text-xs text-emerald-600 font-semibold">${topScorer ? topScorer.ppg.toFixed(1) + ' PPG (' + topScorer.teamName + ')' : ''}</span>

                </div>

                <div class="card p-4 border-l-4 border-purple-500">

                    <span class="text-xs font-bold text-slate-400 uppercase">Miglior Attacco</span>

                    <div class="text-lg font-black text-slate-800 mt-1 truncate">${bestOffense ? bestOffense.name : '-'}</div>

                    <span class="text-xs text-purple-600 font-semibold">${bestOffense ? (bestOffense.pf / bestOffense.gp).toFixed(1) + ' PPG' : ''}</span>

                </div>

            `;



            // Standings Table

            document.getElementById('standings-body').innerHTML = standings.map((t, idx) => {

                const diff = t.pf - t.pa;

                return `

                    <tr class="hover:bg-slate-50">

                        <td class="py-2.5 px-3 font-bold text-slate-700">${idx + 1}</td>

                        <td class="py-2.5 px-3 font-semibold text-slate-900">${t.name}</td>

                        <td class="py-2.5 px-2 text-center font-black text-orange-600">${t.pts}</td>

                        <td class="py-2.5 px-2 text-center">${t.gp}</td>

                        <td class="py-2.5 px-2 text-center text-emerald-600 font-medium">${t.w}</td>

                        <td class="py-2.5 px-2 text-center text-red-500">${t.l}</td>

                        <td class="py-2.5 px-2 text-center">${t.pf}</td>

                        <td class="py-2.5 px-2 text-center">${t.pa}</td>

                        <td class="py-2.5 px-2 text-center font-medium ${diff >= 0 ? 'text-emerald-600' : 'text-red-500'}">${diff > 0 ? '+' + diff : diff}</td>

                    </tr>

                `;

            }).join('');



            // Top 10 Scorers

            const top10 = [...players].filter(p => p.gp > 0).sort((a, b) => b.ppg - a.ppg).slice(0, 10);

            document.getElementById('top-scorers-list').innerHTML = top10.length ? top10.map((p, i) => `

                <div class="flex items-center justify-between p-2 rounded-lg bg-slate-50 border border-slate-100">

                    <div class="flex items-center space-x-3 overflow-hidden">

                        <span class="w-6 h-6 rounded-full bg-slate-800 text-white text-xs font-bold flex items-center justify-center flex-shrink-0">${i + 1}</span>

                        <div class="truncate">

                            <div class="text-sm font-bold text-slate-800 truncate">#${p.number} ${p.name}</div>

                            <div class="text-xs text-slate-500 truncate">${p.teamName} • ${p.gp} PG</div>

                        </div>

                    </div>

                    <div class="text-right flex-shrink-0 ml-2">

                        <span class="text-base font-black text-orange-600">${p.ppg.toFixed(1)}</span>

                        <span class="block text-[10px] text-slate-400 uppercase">PPG</span>

                    </div>

                </div>

            `).join('') : '<p class="text-sm text-slate-400">Nessun dato disponibile.</p>';

        }



        // ==================== TEAMS & ROSTER RENDER ====================

        function populateTeamSelectors() {

            const teamSel = document.getElementById('team-selector');

            const scoutSel = document.getElementById('scouting-team-selector');

            const filterSel = document.getElementById('match-filter-team');



            const currentTeamVal = teamSel.value;

            const currentScoutVal = scoutSel.value;

            const currentFilterVal = filterSel.value;



            const optionsHtml = appData.teams.map(t => `<option value="${t.id}">${t.name}</option>`).join('');

            teamSel.innerHTML = optionsHtml;

            scoutSel.innerHTML = optionsHtml;

            filterSel.innerHTML = `<option value="ALL">Tutte le squadre</option>` + optionsHtml;



            if (currentTeamVal && appData.teams.some(t => t.id === currentTeamVal)) teamSel.value = currentTeamVal;

            if (currentScoutVal && appData.teams.some(t => t.id === currentScoutVal)) scoutSel.value = currentScoutVal;

            if (currentFilterVal) filterSel.value = currentFilterVal;

        }



        function renderTeamDetails() {

            const teamId = document.getElementById('team-selector').value;

            if (!teamId) return;



            const { standings, players } = computeAllStats();

            const teamStat = standings.find(t => t.id === teamId);

            const teamPlayers = players.filter(p => p.teamId === teamId).sort((a, b) => sortJerseyNumbers(a.number, b.number));



            const ppg = teamStat.gp ? (teamStat.pf / teamStat.gp).toFixed(1) : '0.0';

            const papg = teamStat.gp ? (teamStat.pa / teamStat.gp).toFixed(1) : '0.0';

            const ftPct = teamStat.fta ? ((teamStat.ftm / teamStat.fta) * 100).toFixed(1) : '0.0';



            document.getElementById('team-header-stats').innerHTML = `

                <div class="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">

                    <div>

                        <h2 class="text-xl font-black text-slate-900">${teamStat.name}</h2>

                        <p class="text-sm text-slate-500">Bilancio: <strong class="text-emerald-600">${teamStat.w}V</strong> - <strong class="text-red-500">${teamStat.l}P</strong> (${teamStat.pts} Punti in classifica)</p>

                    </div>

                    <div class="grid grid-cols-2 sm:grid-cols-4 gap-4 w-full md:w-auto text-center">

                        <div class="bg-slate-50 px-4 py-2 rounded-lg border">

                            <span class="text-xs text-slate-500 block">Punti Fatti</span>

                            <span class="text-lg font-bold text-slate-800">${ppg}</span>

                        </div>

                        <div class="bg-slate-50 px-4 py-2 rounded-lg border">

                            <span class="text-xs text-slate-500 block">Punti Subiti</span>

                            <span class="text-lg font-bold text-slate-800">${papg}</span>

                        </div>

                        <div class="bg-slate-50 px-4 py-2 rounded-lg border">

                            <span class="text-xs text-slate-500 block">Triple/Partita</span>

                            <span class="text-lg font-bold text-orange-600">${teamStat.gp ? (teamStat.fg3m / teamStat.gp).toFixed(1) : '0.0'}</span>

                        </div>

                        <div class="bg-slate-50 px-4 py-2 rounded-lg border">

                            <span class="text-xs text-slate-500 block">% Tiri Liberi</span>

                            <span class="text-lg font-bold text-blue-600">${ftPct}%</span>

                        </div>

                    </div>

                </div>

            `;



            // Solo colonne derivabili dai dati effettivamente inseriti

            document.getElementById('team-players-body').innerHTML = teamPlayers.length ? teamPlayers.map(p => `

                <tr class="hover:bg-slate-50">

                    <td class="py-2.5 px-2 text-center font-bold text-slate-600">${p.number}</td>

                    <td class="py-2.5 px-3 font-semibold text-slate-900">${p.name}</td>

                    <td class="py-2.5 px-2 text-center">${p.gp}</td>

                    <td class="py-2.5 px-2 text-center"><span class="${p.starts > 0 ? 'badge-starter' : 'text-slate-400'}">${p.starts}</span></td>

                    <td class="py-2.5 px-2 text-center">${p.mpg.toFixed(1)}</td>

                    <td class="py-2.5 px-2 text-center font-black bg-orange-50/60 text-orange-700">${p.ppg.toFixed(1)}</td>

                    <td class="py-2.5 px-2 text-center font-medium text-slate-700">${p.pts}</td>

                    <td class="py-2.5 px-2 text-center">${p.fg2pg.toFixed(1)} <span class="text-[10px] text-slate-400">(${p.fg2m})</span></td>

                    <td class="py-2.5 px-2 text-center">${p.fg3pg.toFixed(1)} <span class="text-[10px] text-slate-400">(${p.fg3m})</span></td>

                    <td class="py-2.5 px-2 text-center">${p.ftm}/${p.fta}</td>

                    <td class="py-2.5 px-2 text-center font-medium">${p.fta > 0 ? p.ftPct.toFixed(0) + '%' : '-'}</td>

                    <td class="py-2.5 px-2 text-center text-slate-600">${p.pfpg.toFixed(1)}</td>

                </tr>

            `).join('') : `<tr><td colspan="12" class="py-6 text-center text-slate-400">Nessun giocatore registrato per questa squadra.</td></tr>`;

        }



        // ==================== MATCHES RENDER ====================

        function renderMatchesList() {

            const filterTeam = document.getElementById('match-filter-team').value;

            let list = [...appData.matches].reverse();

            if (filterTeam && filterTeam !== 'ALL') {

                list = list.filter(m => m.homeTeamId === filterTeam || m.awayTeamId === filterTeam);

            }



            const container = document.getElementById('matches-list');

            if (!list.length) {

                container.innerHTML = `<div class="col-span-full card p-8 text-center text-slate-400">Nessuna partita trovata.</div>`;

                return;

            }



            container.innerHTML = list.map(m => {

                const homeScore = calcTeamScore(m.homeStats);

                const awayScore = calcTeamScore(m.awayStats);

                const homeWin = homeScore > awayScore;



                return `

                    <div class="card p-4 flex flex-col justify-between hover:border-orange-300 transition-colors">

                        <div>

                            <div class="flex justify-between items-center text-xs text-slate-400 mb-3">

                                <span class="font-semibold uppercase tracking-wider bg-slate-100 text-slate-600 px-2 py-0.5 rounded">${m.date || 'Partita'}</span>

                                <div class="space-x-2">

                                    <button onclick="openMatchModal('${m.id}')" class="text-blue-600 hover:underline font-medium"><i class="fa-solid fa-pen-to-square"></i> Modifica</button>

                                    <button onclick="deleteMatch('${m.id}')" class="text-red-500 hover:underline font-medium"><i class="fa-solid fa-trash"></i></button>

                                </div>

                            </div>

                            <div class="flex items-center justify-between py-2">

                                <div class="flex-1">

                                    <div class="font-bold text-base ${homeWin ? 'text-slate-900' : 'text-slate-600'}">${getTeamName(m.homeTeamId)}</div>

                                    <span class="text-xs text-slate-400">Casa</span>

                                </div>

                                <div class="px-4 py-1.5 bg-slate-900 text-white rounded-lg font-black text-lg tracking-wider">

                                    ${homeScore} - ${awayScore}

                                </div>

                                <div class="flex-1 text-right">

                                    <div class="font-bold text-base ${!homeWin ? 'text-slate-900' : 'text-slate-600'}">${getTeamName(m.awayTeamId)}</div>

                                    <span class="text-xs text-slate-400">Trasferta</span>

                                </div>

                            </div>

                        </div>

                        <div class="mt-4 pt-3 border-t border-slate-100 flex justify-end">

                            <button onclick="viewMatchBoxscore('${m.id}')" class="text-xs font-bold text-orange-600 hover:text-orange-700 flex items-center">

                                Visualizza Tabellino Completo <i class="fa-solid fa-arrow-right ml-1.5"></i>

                            </button>

                        </div>

                    </div>

                `;

            }).join('');

        }



        function viewMatchBoxscore(matchId) {

            const m = appData.matches.find(x => x.id === matchId);

            if (!m) return;



            const renderTeamBox = (teamName, stats) => {

                const totalPts = calcTeamScore(stats);

                const sorted = [...stats].sort((a, b) => (b.starter - a.starter) || sortJerseyNumbers(a.number, b.number));

                return `

                    <div>

                        <div class="flex justify-between items-center mb-2">

                            <h4 class="font-bold text-base text-slate-800">${teamName}</h4>

                            <span class="font-black text-orange-600">Totale: ${totalPts} PT</span>

                        </div>

                        <div class="table-container border rounded-lg">

                            <table class="w-full text-xs text-left">

                                <thead class="bg-slate-100 text-slate-600 uppercase">

                                    <tr>

                                        <th class="py-2 px-2 text-center">#</th>

                                        <th class="py-2 px-2">Giocatore</th>

                                        <th class="py-2 px-2 text-center">MIN</th>

                                        <th class="py-2 px-2 text-center bg-orange-50 text-orange-800">PTS</th>

                                        <th class="py-2 px-2 text-center">2PM</th>

                                        <th class="py-2 px-2 text-center">3PM</th>

                                        <th class="py-2 px-2 text-center">FT</th>

                                        <th class="py-2 px-2 text-center">PF</th>

                                    </tr>

                                </thead>

                                <tbody class="divide-y divide-slate-100">

                                    ${sorted.map(p => `

                                        <tr>

                                            <td class="py-1.5 px-2 text-center font-bold">${normalizeJerseyNumber(p.number)}</td>

                                            <td class="py-1.5 px-2 font-medium">${p.name} ${p.starter ? '<span class="badge-starter ml-1">5B</span>' : ''}</td>

                                            <td class="py-1.5 px-2 text-center">${p.min}</td>

                                            <td class="py-1.5 px-2 text-center font-bold bg-orange-50/40">${p.pts}</td>

                                            <td class="py-1.5 px-2 text-center">${p.fg2m}</td>

                                            <td class="py-1.5 px-2 text-center">${p.fg3m}</td>

                                            <td class="py-1.5 px-2 text-center">${p.ftm}/${p.fta}</td>

                                            <td class="py-1.5 px-2 text-center">${p.pf}</td>

                                        </tr>

                                    `).join('')}

                                </tbody>

                            </table>

                        </div>

                    </div>

                `;

            };



            document.getElementById('view-match-title').innerText = `${m.date}: ${getTeamName(m.homeTeamId)} vs ${getTeamName(m.awayTeamId)}`;

            document.getElementById('view-match-body').innerHTML = `

                ${renderTeamBox(getTeamName(m.homeTeamId), m.homeStats)}

                ${renderTeamBox(getTeamName(m.awayTeamId), m.awayStats)}

            `;

            document.getElementById('view-match-modal').classList.remove('hidden');

        }



        // ==================== SCOUTING AVVERSARI (POTENZIATO) ====================

        function renderScoutingReport() {

            const teamId = document.getElementById('scouting-team-selector').value;

            const container = document.getElementById('scouting-content');

            if (!teamId) return;



            const { standings, players } = computeAllStats();

            const team = standings.find(t => t.id === teamId);

            const teamPlayers = players.filter(p => p.teamId === teamId);

            const teamMatches = appData.matches.filter(m => m.homeTeamId === teamId || m.awayTeamId === teamId);



            if (!team || team.gp === 0) {

                container.innerHTML = `<div class="card p-8 text-center text-slate-500">Nessuna partita disputata da questa squadra. Inserisci almeno un tabellino per generare il report di scouting.</div>`;

                return;

            }



            // 1. Quintetto Base Tipo (i 5 giocatori con più partenze in quintetto, poi minuti)

            const probableStarters = [...teamPlayers]

                .sort((a, b) => (b.starts - a.starts) || (b.mpg - a.mpg) || (b.ppg - a.ppg))

                .slice(0, 5);



            // 2. Quintetto Più Prolifico (i 5 giocatori con la media punti più alta)

            const mostProlificFive = [...teamPlayers]

                .sort((a, b) => (b.ppg - a.ppg) || (b.pts - a.pts))

                .slice(0, 5);

            const prolificCombinedPPG = mostProlificFive.reduce((sum, p) => sum + p.ppg, 0);



            // 3. Analisi Punti Quintetto vs Panchina e Distribuzione Tiri

            let starterPtsTotal = 0;

            let benchPtsTotal = 0;

            teamMatches.forEach(m => {

                const stats = m.homeTeamId === teamId ? m.homeStats : m.awayStats;

                stats.forEach(p => {

                    if (p.starter) starterPtsTotal += (Number(p.pts) || 0);

                    else benchPtsTotal += (Number(p.pts) || 0);

                });

            });

            const starterPtsPct = team.pf > 0 ? ((starterPtsTotal / team.pf) * 100).toFixed(0) : 0;

            const benchPtsPct = team.pf > 0 ? ((benchPtsTotal / team.pf) * 100).toFixed(0) : 0;



            const ptsFrom2 = team.fg2m * 2;

            const ptsFrom3 = team.fg3m * 3;

            const ptsFromFT = team.ftm;

            const totalCalcPts = ptsFrom2 + ptsFrom3 + ptsFromFT || 1;

            const pct2 = ((ptsFrom2 / totalCalcPts) * 100).toFixed(1);

            const pct3 = ((ptsFrom3 / totalCalcPts) * 100).toFixed(1);

            const pctFT = ((ptsFromFT / totalCalcPts) * 100).toFixed(1);



            // 4. Focus Individuali (Top Scorer, Cecchino da 3, Falloso)

            const topScorer = [...teamPlayers].sort((a, b) => b.ppg - a.ppg)[0];

            const best3PtShooter = [...teamPlayers].sort((a, b) => b.fg3m - a.fg3m)[0];

            const mostFoulsPlayer = [...teamPlayers].sort((a, b) => b.pfpg - a.pfpg)[0];



            // Ordinamento tabellino completo scouting

            const sortedRoster = [...teamPlayers].sort((a, b) => (b.ppg - a.ppg) || sortJerseyNumbers(a.number, b.number));



            container.innerHTML = `

                <!-- Riepilogo Tattico -->

                <div class="grid grid-cols-1 md:grid-cols-3 gap-4">

                    <div class="card p-5 border-t-4 border-orange-500">

                        <span class="text-xs font-bold text-slate-400 uppercase">Produzione Offensiva</span>

                        <div class="text-2xl font-black text-slate-900 mt-1">${(team.pf / team.gp).toFixed(1)} <span class="text-sm font-normal text-slate-500">PPG</span></div>

                        <p class="text-xs text-slate-600 mt-2">

                            Subiti: <strong>${(team.pa / team.gp).toFixed(1)} PPG</strong> • 

                            Quintetto Base: <strong>${starterPtsPct}%</strong> dei punti / Panchina: <strong>${benchPtsPct}%</strong>

                        </p>

                    </div>



                    <div class="card p-5 border-t-4 border-red-500">

                        <span class="text-xs font-bold text-slate-400 uppercase">Principale Terminale Offensivo</span>

                        <div class="text-lg font-black text-slate-900 mt-1">#${topScorer.number} ${topScorer.name}</div>

                        <p class="text-xs text-slate-600 mt-1">

                            Media di <strong class="text-red-600">${topScorer.ppg.toFixed(1)} PPG</strong> in ${topScorer.mpg.toFixed(1)} min (${topScorer.fg2pg.toFixed(1)} da 2PT, ${topScorer.fg3pg.toFixed(1)} da 3PT)

                        </p>

                    </div>



                    <div class="card p-5 border-t-4 border-blue-500">

                        <span class="text-xs font-bold text-slate-400 uppercase">Pericolo Perimetrale & Falli</span>

                        <div class="text-sm font-bold text-slate-800 mt-1">

                            <i class="fa-solid fa-bullseye text-blue-600 mr-1"></i> 3PT: #${best3PtShooter.number} ${best3PtShooter.name} (${best3PtShooter.fg3m} tot)

                        </div>

                        <div class="text-sm font-bold text-slate-800 mt-1">

                            <i class="fa-solid fa-triangle-exclamation text-amber-500 mr-1"></i> Falli: #${mostFoulsPlayer.number} ${mostFoulsPlayer.name} (${mostFoulsPlayer.pfpg.toFixed(1)}/g)

                        </div>

                    </div>

                </div>



                <!-- Quintetto Base Tipo vs Quintetto Più Prolifico -->

                <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">

                    <!-- Quintetto Base Tipo -->

                    <div class="card p-5">

                        <div class="flex justify-between items-center mb-3">

                            <h3 class="text-base font-bold text-slate-800">

                                <i class="fa-solid fa-users-line text-amber-500 mr-2"></i>Quintetto Base Tipo

                            </h3>

                            <span class="text-xs bg-amber-50 text-amber-800 border border-amber-200 px-2 py-0.5 rounded font-semibold">Più presenze in 5B</span>

                        </div>

                        <div class="space-y-2">

                            ${probableStarters.map(p => `

                                <div class="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 border border-slate-100">

                                    <div class="flex items-center space-x-3">

                                        <span class="w-7 h-7 rounded bg-slate-800 text-white text-xs font-bold flex items-center justify-center">${p.number}</span>

                                        <div>

                                            <div class="text-sm font-bold text-slate-900">${p.name}</div>

                                            <div class="text-xs text-slate-500">${p.starts}/${p.gp} in quintetto • ${p.mpg.toFixed(1)} min/g</div>

                                        </div>

                                    </div>

                                    <div class="text-right">

                                        <span class="text-sm font-black text-slate-800">${p.ppg.toFixed(1)} PPG</span>

                                        <span class="block text-[11px] text-slate-500">${p.fg3pg.toFixed(1)} triple/g</span>

                                    </div>

                                </div>

                            `).join('')}

                        </div>

                    </div>



                    <!-- Quintetto Più Prolifico -->

                    <div class="card p-5">

                        <div class="flex justify-between items-center mb-3">

                            <h3 class="text-base font-bold text-slate-800">

                                <i class="fa-solid fa-fire-flame-curved text-orange-600 mr-2"></i>Quintetto Più Prolifico

                            </h3>

                            <span class="text-xs bg-orange-50 text-orange-800 border border-orange-200 px-2 py-0.5 rounded font-semibold">Potenziale: ${prolificCombinedPPG.toFixed(1)} PPG</span>

                        </div>

                        <div class="space-y-2">

                            ${mostProlificFive.map((p, idx) => `

                                <div class="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 border border-slate-100">

                                    <div class="flex items-center space-x-3">

                                        <span class="w-7 h-7 rounded bg-orange-600 text-white text-xs font-bold flex items-center justify-center">${p.number}</span>

                                        <div>

                                            <div class="text-sm font-bold text-slate-900">${p.name}</div>

                                            <div class="text-xs text-slate-500">${p.fg2pg.toFixed(1)} (2PT) • ${p.fg3pg.toFixed(1)} (3PT) • ${p.fta > 0 ? p.ftPct.toFixed(0) + '% FT' : '0 FT'}</div>

                                        </div>

                                    </div>

                                    <div class="text-right">

                                        <span class="text-sm font-black text-orange-600">${p.ppg.toFixed(1)} PPG</span>

                                        <span class="block text-[11px] text-slate-500">${p.pts} pt totali</span>

                                    </div>

                                </div>

                            `).join('')}

                        </div>

                    </div>

                </div>



                <!-- Distribuzione Punti Chart & Storico Risultati -->

                <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">

                    <div class="card p-5 flex flex-col justify-between">

                        <div>

                            <h3 class="text-base font-bold text-slate-800 mb-1">Distribuzione Punti</h3>

                            <p class="text-xs text-slate-500 mb-4">Provenienza dei punti segnati dalla squadra</p>

                        </div>

                        <div class="h-48 flex items-center justify-center">

                            <canvas id="scouting-points-chart"></canvas>

                        </div>

                        <div class="grid grid-cols-3 gap-2 text-center mt-4 pt-3 border-t text-xs">

                            <div><span class="block font-bold text-slate-800">${pct2}%</span><span class="text-slate-500">Da 2 Punti</span></div>

                            <div><span class="block font-bold text-orange-600">${pct3}%</span><span class="text-slate-500">Da 3 Punti</span></div>

                            <div><span class="block font-bold text-blue-600">${pctFT}%</span><span class="text-slate-500">Tiri Liberi</span></div>

                        </div>

                    </div>



                    <div class="card p-5 lg:col-span-2">

                        <h3 class="text-base font-bold text-slate-800 mb-3">Ultime Partite Analizzate</h3>

                        <div class="space-y-2">

                            ${teamMatches.slice().reverse().map(m => {

                                const isHome = m.homeTeamId === teamId;

                                const teamScore = calcTeamScore(isHome ? m.homeStats : m.awayStats);

                                const oppScore = calcTeamScore(isHome ? m.awayStats : m.homeStats);

                                const oppName = getTeamName(isHome ? m.awayTeamId : m.homeTeamId);

                                const win = teamScore > oppScore;

                                return `

                                    <div class="flex items-center justify-between p-3 rounded-lg border border-slate-100 bg-slate-50/70">

                                        <div>

                                            <span class="text-xs font-bold text-slate-400 uppercase mr-2">${m.date}</span>

                                            <span class="text-sm font-bold text-slate-800">${isHome ? 'vs' : '@'} ${oppName}</span>

                                        </div>

                                        <div class="flex items-center space-x-3">

                                            <span class="px-2 py-0.5 rounded text-xs font-bold ${win ? 'bg-emerald-100 text-emerald-700' : 'bg-red-100 text-red-700'}">

                                                ${win ? 'V' : 'P'} ${teamScore} - ${oppScore}

                                            </span>

                                            <button onclick="viewMatchBoxscore('${m.id}')" class="text-xs text-slate-500 hover:text-orange-600">

                                                <i class="fa-solid fa-eye"></i>

                                            </button>

                                        </div>

                                    </div>

                                `;

                            }).join('')}

                        </div>

                    </div>

                </div>



                <!-- Tabellino Completo Giocatori (Aggiornato con sole colonne disponibili/derivabili) -->

                <div class="card p-5">

                    <div class="flex justify-between items-center mb-4">

                        <h3 class="text-lg font-bold text-slate-800">Tabellino Completo Giocatori (Scouting)</h3>

                        <span class="text-xs text-slate-500">Ordinato per media punti (PPG)</span>

                    </div>

                    <div class="table-container">

                        <table class="w-full text-left border-collapse">

                            <thead>

                                <tr class="border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase bg-slate-50">

                                    <th class="py-3 px-2 text-center">#</th>

                                    <th class="py-3 px-3">Giocatore</th>

                                    <th class="py-3 px-2 text-center" title="Partite Giocate">PG</th>

                                    <th class="py-3 px-2 text-center" title="Partenze in Quintetto Base">5B</th>

                                    <th class="py-3 px-2 text-center" title="Minuti a Partita">MIN</th>

                                    <th class="py-3 px-2 text-center bg-orange-50 text-orange-800" title="Punti a Partita">PPG</th>

                                    <th class="py-3 px-2 text-center" title="Punti Totali">PTS</th>

                                    <th class="py-3 px-2 text-center" title="Canestri da 2 Realizzati (Media / Totale)">2PM</th>

                                    <th class="py-3 px-2 text-center" title="Canestri da 3 Realizzati (Media / Totale)">3PM</th>

                                    <th class="py-3 px-2 text-center" title="Tiri Liberi Realizzati / Tentati">FT (R/T)</th>

                                    <th class="py-3 px-2 text-center" title="Percentuale Tiri Liberi">FT%</th>

                                    <th class="py-3 px-2 text-center" title="Falli Commessi a Partita">PF</th>

                                </tr>

                            </thead>

                            <tbody class="divide-y divide-slate-100 text-sm">

                                ${sortedRoster.map(p => `

                                    <tr class="hover:bg-slate-50">

                                        <td class="py-2.5 px-2 text-center font-bold text-slate-700">${p.number}</td>

                                        <td class="py-2.5 px-3 font-semibold text-slate-900">${p.name}</td>

                                        <td class="py-2.5 px-2 text-center">${p.gp}</td>

                                        <td class="py-2.5 px-2 text-center"><span class="${p.starts > 0 ? 'badge-starter' : 'text-slate-400'}">${p.starts}</span></td>

                                        <td class="py-2.5 px-2 text-center">${p.mpg.toFixed(1)}</td>

                                        <td class="py-2.5 px-2 text-center font-black bg-orange-50/60 text-orange-700">${p.ppg.toFixed(1)}</td>

                                        <td class="py-2.5 px-2 text-center">${p.pts}</td>

                                        <td class="py-2.5 px-2 text-center">${p.fg2pg.toFixed(1)} <span class="text-[11px] text-slate-400">(${p.fg2m})</span></td>

                                        <td class="py-2.5 px-2 text-center">${p.fg3pg.toFixed(1)} <span class="text-[11px] text-slate-400">(${p.fg3m})</span></td>

                                        <td class="py-2.5 px-2 text-center">${p.ftm}/${p.fta}</td>

                                        <td class="py-2.5 px-2 text-center font-medium">${p.fta > 0 ? p.ftPct.toFixed(0) + '%' : '-'}</td>

                                        <td class="py-2.5 px-2 text-center">${p.pfpg.toFixed(1)}</td>

                                    </tr>

                                `).join('')}

                            </tbody>

                        </table>

                    </div>

                </div>

            `;



            // Render Chart

            const ctx = document.getElementById('scouting-points-chart');

            if (ctx) {

                if (scoutingChartInstance) scoutingChartInstance.destroy();

                scoutingChartInstance = new Chart(ctx, {

                    type: 'doughnut',

                    data: {

                        labels: ['Da 2 Punti', 'Da 3 Punti', 'Tiri Liberi'],

                        datasets: [{

                            data: [ptsFrom2, ptsFrom3, ptsFromFT],

                            backgroundColor: ['#1e293b', '#ea580c', '#2563eb'],

                            borderWidth: 0

                        }]

                    },

                    options: {

                        responsive: true,

                        maintainAspectRatio: false,

                        plugins: {

                            legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 11 } } }

                        }

                    }

                });

            }

        }



        // ==================== MATCH MODAL & ROSTER AUTO-FILL ====================

        function openMatchModal(matchId = null) {

            const homeSel = document.getElementById('match-home-team');

            const awaySel = document.getElementById('match-away-team');

            const options = appData.teams.map(t => `<option value="${t.id}">${t.name}</option>`).join('');

            homeSel.innerHTML = options;

            awaySel.innerHTML = options;



            document.getElementById('home-players-inputs').innerHTML = '';

            document.getElementById('away-players-inputs').innerHTML = '';



            if (matchId) {

                const m = appData.matches.find(x => x.id === matchId);

                document.getElementById('match-modal-title').innerText = 'Modifica Tabellino Partita';

                document.getElementById('edit-match-id').value = m.id;

                document.getElementById('match-date').value = m.date;

                homeSel.value = m.homeTeamId;

                awaySel.value = m.awayTeamId;



                updateModalTeamLabels();

                populateRosterDropdown('home', m.homeTeamId);

                populateRosterDropdown('away', m.awayTeamId);



                m.homeStats.forEach(p => addPlayerRow('home', p));

                m.awayStats.forEach(p => addPlayerRow('away', p));

            } else {

                document.getElementById('match-modal-title').innerText = 'Inserisci Nuovo Tabellino';

                document.getElementById('edit-match-id').value = '';

                document.getElementById('match-date').value = `Giornata ${appData.matches.length + 1}`;

                if (appData.teams.length > 1) awaySel.selectedIndex = 1;



                updateModalTeamLabels();

                populateRosterDropdown('home', homeSel.value);

                populateRosterDropdown('away', awaySel.value);



                // Pre-carica automaticamente il roster conosciuto se presente, altrimenti 5 righe vuote

                const homeRoster = getTeamKnownRoster(homeSel.value);

                if (homeRoster.length > 0) {

                    homeRoster.forEach(p => addPlayerRow('home', { number: p.number, name: p.name }));

                } else {

                    for (let i = 0; i < 5; i++) addPlayerRow('home');

                }



                const awayRoster = getTeamKnownRoster(awaySel.value);

                if (awayRoster.length > 0) {

                    awayRoster.forEach(p => addPlayerRow('away', { number: p.number, name: p.name }));

                } else {

                    for (let i = 0; i < 5; i++) addPlayerRow('away');

                }

            }



            updateLiveScore();

            document.getElementById('match-modal').classList.remove('hidden');

        }



        function closeMatchModal() {

            document.getElementById('match-modal').classList.add('hidden');

        }



        function updateModalTeamLabels() {

            const homeId = document.getElementById('match-home-team').value;

            const awayId = document.getElementById('match-away-team').value;

            document.getElementById('home-boxscore-title').innerText = getTeamName(homeId);

            document.getElementById('away-boxscore-title').innerText = getTeamName(awayId);

        }



        function onTeamSelectChange(side) {

            updateModalTeamLabels();

            const teamId = document.getElementById(`match-${side}-team`).value;

            populateRosterDropdown(side, teamId);

        }



        function populateRosterDropdown(side, teamId) {

            const selectEl = document.getElementById(`${side}-roster-quick-select`);

            const roster = getTeamKnownRoster(teamId);

            if (!roster.length) {

                selectEl.innerHTML = `<option value="">-- Nessun giocatore salvato nel roster --</option>`;

                return;

            }

            selectEl.innerHTML = `<option value="">-- Aggiungi singolo giocatore dal roster (${roster.length}) --</option>` +

                roster.map(p => `<option value="${encodeURIComponent(JSON.stringify({ number: p.number, name: p.name }))}">#${p.number} - ${p.name}</option>`).join('');

        }



        function addSelectedRosterPlayer(side) {

            const selectEl = document.getElementById(`${side}-roster-quick-select`);

            if (!selectEl.value) return;

            try {

                const playerObj = JSON.parse(decodeURIComponent(selectEl.value));

                // Evita duplicati già presenti nella tabella corrente

                const existingRows = document.querySelectorAll(`#${side}-players-inputs tr`);

                for (const row of existingRows) {

                    const num = normalizeJerseyNumber(row.querySelector('.p-num').value);

                    const name = row.querySelector('.p-name').value.trim().toLowerCase();

                    if (num === normalizeJerseyNumber(playerObj.number) && name === playerObj.name.toLowerCase()) {

                        alert(`Il giocatore #${playerObj.number} ${playerObj.name} è già presente nel tabellino.`);

                        selectEl.value = '';

                        return;

                    }

                }

                addPlayerRow(side, { number: playerObj.number, name: playerObj.name });

                selectEl.value = '';

            } catch (e) {

                console.error(e);

            }

        }



        function loadRosterIntoBoxscore(side) {

            const teamId = document.getElementById(`match-${side}-team`).value;

            const roster = getTeamKnownRoster(teamId);

            if (!roster.length) {

                alert('Nessun giocatore trovato nello storico di questa squadra. Inseriscili manualmente.');

                return;

            }



            const tbody = document.getElementById(`${side}-players-inputs`);

            const existingKeys = new Set();



            // Rimuovi righe completamente vuote prima di caricare il roster

            tbody.querySelectorAll('tr').forEach(row => {

                const num = normalizeJerseyNumber(row.querySelector('.p-num').value);

                const name = row.querySelector('.p-name').value.trim();

                if (!num && !name) {

                    row.remove();

                } else {

                    existingKeys.add(`${num}__${name.toLowerCase()}`);

                }

            });



            let addedCount = 0;

            roster.forEach(p => {

                const key = `${normalizeJerseyNumber(p.number)}__${p.name.toLowerCase()}`;

                if (!existingKeys.has(key)) {

                    addPlayerRow(side, { number: p.number, name: p.name });

                    addedCount++;

                }

            });



            if (addedCount === 0) {

                alert('Tutti i giocatori del roster sono già presenti nel tabellino.');

            }

        }



        function addPlayerRow(side, data = {}) {

            const tbody = document.getElementById(`${side}-players-inputs`);

            const tr = document.createElement('tr');

            const numVal = data.number !== undefined ? normalizeJerseyNumber(data.number) : '';



            tr.innerHTML = `

                <td class="py-1 px-1 text-center">

                    <input type="checkbox" class="p-starter rounded text-orange-600" ${data.starter ? 'checked' : ''}>

                </td>

                <td class="py-1 px-1">

                    <input type="text" maxlength="3" value="${numVal}" placeholder="00" class="p-num w-11 border border-slate-300 rounded px-1 py-1 text-center font-bold">

                </td>

                <td class="py-1 px-1">

                    <input type="text" value="${data.name || ''}" placeholder="Nome Cognome" class="p-name w-32 sm:w-36 border border-slate-300 rounded px-1.5 py-1">

                </td>

                <td class="py-1 px-1">

                    <input type="number" min="0" value="${data.min || ''}" placeholder="0" class="p-min w-11 border border-slate-300 rounded px-1 py-1 text-center">

                </td>

                <td class="py-1 px-1">

                    <input type="number" min="0" value="${data.pts !== undefined ? data.pts : ''}" placeholder="0" oninput="updateLiveScore()" class="p-pts w-11 border border-orange-300 bg-orange-50/40 font-bold rounded px-1 py-1 text-center">

                </td>

                <td class="py-1 px-1">

                    <input type="number" min="0" value="${data.fg2m || ''}" placeholder="0" onchange="autoCalcRowPoints(this)" class="p-fg2m w-10 border border-slate-300 rounded px-1 py-1 text-center">

                </td>

                <td class="py-1 px-1">

                    <input type="number" min="0" value="${data.fg3m || ''}" placeholder="0" onchange="autoCalcRowPoints(this)" class="p-fg3m w-10 border border-slate-300 rounded px-1 py-1 text-center">

                </td>

                <td class="py-1 px-1">

                    <input type="number" min="0" value="${data.ftm || ''}" placeholder="0" onchange="autoCalcRowPoints(this)" class="p-ftm w-10 border border-slate-300 rounded px-1 py-1 text-center">

                </td>

                <td class="py-1 px-1">

                    <input type="number" min="0" value="${data.fta || ''}" placeholder="0" class="p-fta w-10 border border-slate-300 rounded px-1 py-1 text-center">

                </td>

                <td class="py-1 px-1">

                    <input type="number" min="0" max="5" value="${data.pf || ''}" placeholder="0" class="p-pf w-10 border border-slate-300 rounded px-1 py-1 text-center">

                </td>

                <td class="py-1 px-1 text-center">

                    <button type="button" onclick="this.closest('tr').remove(); updateLiveScore();" class="text-slate-400 hover:text-red-500 px-1">&times;</button>

                </td>

            `;

            tbody.appendChild(tr);

        }



        function autoCalcRowPoints(inputEl) {

            const tr = inputEl.closest('tr');

            const fg2m = Number(tr.querySelector('.p-fg2m').value) || 0;

            const fg3m = Number(tr.querySelector('.p-fg3m').value) || 0;

            const ftm = Number(tr.querySelector('.p-ftm').value) || 0;

            const ptsInput = tr.querySelector('.p-pts');

            const calculated = (fg2m * 2) + (fg3m * 3) + ftm;

            if (calculated > 0 || ptsInput.value === '') {

                ptsInput.value = calculated;

                updateLiveScore();

            }

        }



        function updateLiveScore() {

            const sumInputs = (selector) => {

                let total = 0;

                document.querySelectorAll(selector).forEach(inp => {

                    total += Number(inp.value) || 0;

                });

                return total;

            };

            const homePts = sumInputs('#home-players-inputs .p-pts');

            const awayPts = sumInputs('#away-players-inputs .p-pts');

            document.getElementById('live-score-display').innerText = `${homePts} - ${awayPts}`;

        }



        function saveMatch() {

            const editId = document.getElementById('edit-match-id').value;

            const date = document.getElementById('match-date').value.trim() || 'Partita';

            const homeTeamId = document.getElementById('match-home-team').value;

            const awayTeamId = document.getElementById('match-away-team').value;



            if (homeTeamId === awayTeamId) {

                alert('La squadra di casa e quella in trasferta devono essere diverse!');

                return;

            }



            const extractStats = (tbodyId) => {

                const list = [];

                document.querySelectorAll(`#${tbodyId} tr`).forEach(tr => {

                    const name = tr.querySelector('.p-name').value.trim();

                    const rawNum = tr.querySelector('.p-num').value;

                    const number = normalizeJerseyNumber(rawNum);

                    if (!name && !number) return;



                    list.push({

                        starter: tr.querySelector('.p-starter').checked,

                        number: number || '0',

                        name: name || `Giocatore #${number}`,

                        min: Number(tr.querySelector('.p-min').value) || 0,

                        pts: Number(tr.querySelector('.p-pts').value) || 0,

                        fg2m: Number(tr.querySelector('.p-fg2m').value) || 0,

                        fg3m: Number(tr.querySelector('.p-fg3m').value) || 0,

                        ftm: Number(tr.querySelector('.p-ftm').value) || 0,

                        fta: Number(tr.querySelector('.p-fta').value) || 0,

                        pf: Number(tr.querySelector('.p-pf').value) || 0

                    });

                });

                return list;

            };



            const homeStats = extractStats('home-players-inputs');

            const awayStats = extractStats('away-players-inputs');



            if (!homeStats.length || !awayStats.length) {

                alert('Inserisci almeno un giocatore per entrambe le squadre.');

                return;

            }



            if (editId) {

                const idx = appData.matches.findIndex(m => m.id === editId);

                if (idx !== -1) {

                    appData.matches[idx] = { id: editId, date, homeTeamId, awayTeamId, homeStats, awayStats };

                }

            } else {

                appData.matches.push({

                    id: 'm_' + Date.now(),

                    date,

                    homeTeamId,

                    awayTeamId,

                    homeStats,

                    awayStats

                });

            }



            saveDataToStorage();

            closeMatchModal();

            renderDashboard();

            renderMatchesList();

            renderTeamDetails();

            renderScoutingReport();

        }



        function deleteMatch(matchId) {

            if (!confirm('Sei sicuro di voler eliminare questo tabellino?')) return;

            appData.matches = appData.matches.filter(m => m.id !== matchId);

            saveDataToStorage();

            renderDashboard();

            renderMatchesList();

        }



        // ==================== TEAMS MANAGEMENT ====================

        function openNewTeamModal() {

            document.getElementById('new-team-name').value = '';

            document.getElementById('team-modal').classList.remove('hidden');

        }



        function saveNewTeam() {

            const name = document.getElementById('new-team-name').value.trim();

            if (!name) return;

            const newId = 't_' + Date.now();

            appData.teams.push({ id: newId, name });

            saveDataToStorage();

            document.getElementById('team-modal').classList.add('hidden');

            populateTeamSelectors();

            document.getElementById('team-selector').value = newId;

            renderTeamDetails();

        }



        // ==================== BACKUP & RESET ====================

        function exportData() {

            const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(appData, null, 2));

            const dlAnchor = document.createElement('a');

            dlAnchor.setAttribute("href", dataStr);

            dlAnchor.setAttribute("download", `basket_stats_backup_${new Date().toISOString().slice(0,10)}.json`);

            document.body.appendChild(dlAnchor);

            dlAnchor.click();

            dlAnchor.remove();

        }



        function importData() {

            const fileInput = document.getElementById('import-file');

            if (!fileInput.files.length) {

                alert('Seleziona un file JSON prima di importare.');

                return;

            }

            const reader = new FileReader();

            reader.onload = function(e) {

                try {

                    const parsed = JSON.parse(e.target.result);

                    if (parsed && Array.isArray(parsed.teams) && Array.isArray(parsed.matches)) {

                        // Normalizza i numeri maglia anche sui file importati

                        parsed.matches.forEach(m => {

                            m.homeStats.forEach(p => p.number = normalizeJerseyNumber(p.number));

                            m.awayStats.forEach(p => p.number = normalizeJerseyNumber(p.number));

                        });

                        appData = parsed;

                        saveDataToStorage();

                        alert('Dati importati con successo!');

                        switchTab('dashboard');

                    } else {

                        alert('Formato file non valido.');

                    }

                } catch (err) {

                    alert('Errore durante la lettura del file JSON.');

                }

            };

            reader.readAsText(fileInput.files[0]);

        }



        function resetToDemoData() {

            if (!confirm('Ripristinare i dati demo? I dati attuali verranno sovrascritti.')) return;

            appData = getDemoData();

            saveDataToStorage();

            switchTab('dashboard');

        }



        function clearAllData() {

            if (!confirm('Cancellare TUTTI i dati salvati? L\'operazione è irreversibile.')) return;

            appData = { teams: [], matches: [] };

            saveDataToStorage();

            switchTab('dashboard');

        }



        // ==================== INIT ====================

        window.addEventListener('DOMContentLoaded', () => {

            loadData();

            populateTeamSelectors();

            renderDashboard();

        });

    </script>

</body>

</html>

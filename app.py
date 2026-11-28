<!DOCTYPE html>

<html lang="it">

<head>

    <meta charset="UTF-8">

    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>Serie C Puglia - Basket Stats & Scouting</title>

    <script src="https://cdn.tailwindcss.com"></script>

    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">

    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;900&family=Oswald:wght@500;700&display=swap" rel="stylesheet">

    <script>

        tailwind.config = {

            theme: {

                extend: {

                    fontFamily: {

                        sans: ['Inter', 'sans-serif'],

                        display: ['Oswald', 'sans-serif'],

                    },

                    colors: {

                        court: {

                            dark: '#0f172a',

                            card: '#1e293b',

                            accent: '#f97316',

                            accentHover: '#ea580c',

                            highlight: '#38bdf8'

                        }

                    }

                }

            }

        }

    </script>

    <style>

        body {

            background-color: #0b1120;

            color: #f8fafc;

        }

        .tab-active {

            border-bottom: 3px solid #f97316;

            color: #f97316;

        }

        ::-webkit-scrollbar {

            width: 8px;

            height: 8px;

        }

        ::-webkit-scrollbar-track {

            background: #0f172a;

        }

        ::-webkit-scrollbar-thumb {

            background: #334155;

            border-radius: 4px;

        }

        ::-webkit-scrollbar-thumb:hover {

            background: #f97316;

        }

    </style>

</head>

<body class="min-h-screen flex flex-col">



    <!-- Navbar -->

    <header class="bg-slate-900 border-b border-slate-800 sticky top-0 z-40 shadow-lg">

        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">

            <div class="flex justify-between items-center h-16">

                <div class="flex items-center space-x-3 cursor-pointer" onclick="switchTab('dashboard')">

                    <div class="bg-orange-500 p-2 rounded-lg text-white shadow-md shadow-orange-500/20">

                        <i class="fas fa-basketball-ball text-xl"></i>

                    </div>

                    <div>

                        <span class="font-display font-bold text-xl tracking-wider uppercase text-white">Serie C <span class="text-orange-500">Puglia</span></span>

                        <span class="block text-[10px] text-slate-400 uppercase tracking-widest -mt-1">Stats & Scouting Hub</span>

                    </div>

                </div>

                

                <!-- Desktop Navigation -->

                <nav class="hidden md:flex space-x-6 h-full">

                    <button onclick="switchTab('dashboard')" id="nav-dashboard" class="nav-btn tab-active flex items-center px-1 pt-1 text-sm font-semibold transition-colors">

                        <i class="fas fa-chart-line mr-2"></i> Dashboard

                    </button>

                    <button onclick="switchTab('standings')" id="nav-standings" class="nav-btn text-slate-300 hover:text-white flex items-center px-1 pt-1 text-sm font-semibold transition-colors">

                        <i class="fas fa-trophy mr-2"></i> Classifica

                    </button>

                    <button onclick="switchTab('matches')" id="nav-matches" class="nav-btn text-slate-300 hover:text-white flex items-center px-1 pt-1 text-sm font-semibold transition-colors">

                        <i class="fas fa-calendar-alt mr-2"></i> Risultati & Tabellini

                    </button>

                    <button onclick="switchTab('scouting')" id="nav-scouting" class="nav-btn text-slate-300 hover:text-white flex items-center px-1 pt-1 text-sm font-semibold transition-colors">

                        <i class="fas fa-search-plus mr-2"></i> Scouting Squadre

                    </button>

                    <button onclick="switchTab('teams')" id="nav-teams" class="nav-btn text-slate-300 hover:text-white flex items-center px-1 pt-1 text-sm font-semibold transition-colors">

                        <i class="fas fa-users mr-2"></i> Roster & Squadre

                    </button>

                </nav>



                <!-- Action / Data Management -->

                <div class="flex items-center space-x-2">

                    <button onclick="openModal('dataModal')" class="bg-slate-800 hover:bg-slate-700 text-slate-200 px-3 py-1.5 rounded-lg text-xs font-semibold border border-slate-700 flex items-center transition" title="Esporta o Importa i dati">

                        <i class="fas fa-database mr-1.5 text-orange-400"></i> Gestione Dati

                    </button>

                </div>

            </div>

        </div>

        

        <!-- Mobile Navigation -->

        <div class="md:hidden flex overflow-x-auto bg-slate-900 border-t border-slate-800 px-2 py-2 space-x-2">

            <button onclick="switchTab('dashboard')" class="mob-nav-btn bg-orange-500 text-white px-3 py-1.5 rounded text-xs font-semibold whitespace-nowrap">Dashboard</button>

            <button onclick="switchTab('standings')" class="mob-nav-btn bg-slate-800 text-slate-300 px-3 py-1.5 rounded text-xs font-semibold whitespace-nowrap">Classifica</button>

            <button onclick="switchTab('matches')" class="mob-nav-btn bg-slate-800 text-slate-300 px-3 py-1.5 rounded text-xs font-semibold whitespace-nowrap">Partite</button>

            <button onclick="switchTab('scouting')" class="mob-nav-btn bg-slate-800 text-slate-300 px-3 py-1.5 rounded text-xs font-semibold whitespace-nowrap">Scouting</button>

            <button onclick="switchTab('teams')" class="mob-nav-btn bg-slate-800 text-slate-300 px-3 py-1.5 rounded text-xs font-semibold whitespace-nowrap">Squadre</button>

        </div>

    </header>



    <!-- Main Content -->

    <main class="flex-grow max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">

        

        <!-- TAB 1: DASHBOARD -->

        <section id="tab-dashboard" class="tab-content space-y-6">

            <div class="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">

                <div>

                    <h1 class="text-2xl sm:text-3xl font-display font-bold uppercase tracking-wide text-white">Panoramica Campionato</h1>

                    <p class="text-slate-400 text-sm">Statistiche aggregate, top scorer e analisi rapida della Serie C Puglia.</p>

                </div>

                <button onclick="openNewMatchModal()" class="bg-orange-500 hover:bg-orange-600 text-white px-4 py-2 rounded-lg font-semibold text-sm shadow-lg shadow-orange-500/20 flex items-center transition">

                    <i class="fas fa-plus mr-2"></i> Nuova Partita / Tabellino

                </button>

            </div>



            <!-- KPI Cards -->

            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4" id="dashboard-kpis">

                <!-- Populated by JS -->

            </div>



            <!-- Leaders & Recent Matches -->

            <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">

                <!-- Top Scorers -->

                <div class="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg lg:col-span-2">

                    <div class="flex justify-between items-center mb-4">

                        <h2 class="font-display text-lg font-bold uppercase tracking-wider text-white flex items-center">

                            <i class="fas fa-fire text-orange-500 mr-2"></i> Top Scorer Campionato (PPG)

                        </h2>

                        <span class="text-xs text-slate-400 bg-slate-800 px-2.5 py-1 rounded-full">Min. 1 partita</span>

                    </div>

                    <div class="overflow-x-auto">

                        <table class="w-full text-left border-collapse">

                            <thead>

                                <tr class="border-b border-slate-800 text-xs text-slate-400 uppercase">

                                    <th class="py-2.5 px-3">#</th>

                                    <th class="py-2.5 px-3">Giocatore</th>

                                    <th class="py-2.5 px-3">Squadra</th>

                                    <th class="py-2.5 px-3 text-center">PG</th>

                                    <th class="py-2.5 px-3 text-center">PTS Tot</th>

                                    <th class="py-2.5 px-3 text-right text-orange-400">PPG</th>

                                </tr>

                            </thead>

                            <tbody id="top-scorers-body" class="divide-y divide-slate-800/60 text-sm">

                                <!-- Populated by JS -->

                            </tbody>

                        </table>

                    </div>

                </div>



                <!-- Ultimi Risultati -->

                <div class="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg">

                    <div class="flex justify-between items-center mb-4">

                        <h2 class="font-display text-lg font-bold uppercase tracking-wider text-white flex items-center">

                            <i class="fas fa-history text-sky-400 mr-2"></i> Ultime Partite

                        </h2>

                        <button onclick="switchTab('matches')" class="text-xs text-orange-400 hover:underline">Vedi tutte</button>

                    </div>

                    <div id="recent-matches-list" class="space-y-3">

                        <!-- Populated by JS -->

                    </div>

                </div>

            </div>

        </section>



        <!-- TAB 2: CLASSIFICA -->

        <section id="tab-standings" class="tab-content hidden space-y-6">

            <div>

                <h1 class="text-2xl sm:text-3xl font-display font-bold uppercase tracking-wide text-white">Classifica Serie C Puglia</h1>

                <p class="text-slate-400 text-sm">Calcolata automaticamente dai risultati inseriti (2 pt vittoria, 0 pt sconfitta).</p>

            </div>



            <div class="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">

                <div class="overflow-x-auto">

                    <table class="w-full text-left border-collapse">

                        <thead>

                            <tr class="bg-slate-950/60 border-b border-slate-800 text-xs text-slate-400 uppercase">

                                <th class="py-3.5 px-4 w-12 text-center">Pos</th>

                                <th class="py-3.5 px-4">Squadra</th>

                                <th class="py-3.5 px-3 text-center font-bold text-white">PT</th>

                                <th class="py-3.5 px-3 text-center">G</th>

                                <th class="py-3.5 px-3 text-center text-emerald-400">V</th>

                                <th class="py-3.5 px-3 text-center text-rose-400">P</th>

                                <th class="py-3.5 px-3 text-center hidden sm:table-cell">PF</th>

                                <th class="py-3.5 px-3 text-center hidden sm:table-cell">PS</th>

                                <th class="py-3.5 px-3 text-center hidden md:table-cell">Diff</th>

                                <th class="py-3.5 px-3 text-center hidden lg:table-cell">PF/G</th>

                                <th class="py-3.5 px-3 text-center hidden lg:table-cell">PS/G</th>

                                <th class="py-3.5 px-4 text-right">Azioni</th>

                            </tr>

                        </thead>

                        <tbody id="standings-body" class="divide-y divide-slate-800 text-sm">

                            <!-- Populated by JS -->

                        </tbody>

                    </table>

                </div>

            </div>

        </section>



        <!-- TAB 3: RISULTATI & TABELLINI -->

        <section id="tab-matches" class="tab-content hidden space-y-6">

            <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">

                <div>

                    <h1 class="text-2xl sm:text-3xl font-display font-bold uppercase tracking-wide text-white">Partite & Tabellini</h1>

                    <p class="text-slate-400 text-sm">Consulta i boxscore dettagliati o inserisci nuove gare.</p>

                </div>

                <div class="flex flex-wrap gap-2 w-full sm:w-auto">

                    <select id="filter-match-team" onchange="renderMatches()" class="bg-slate-800 border border-slate-700 text-white text-sm rounded-lg px-3 py-2 focus:outline-none focus:border-orange-500">

                        <option value="ALL">Tutte le squadre</option>

                    </select>

                    <button onclick="openNewMatchModal()" class="bg-orange-500 hover:bg-orange-600 text-white px-4 py-2 rounded-lg font-semibold text-sm flex items-center transition">

                        <i class="fas fa-plus mr-2"></i> Aggiungi Partita

                    </button>

                </div>

            </div>



            <div id="matches-container" class="grid grid-cols-1 md:grid-cols-2 gap-4">

                <!-- Populated by JS -->

            </div>

        </section>



        <!-- TAB 4: SCOUTING SQUADRE -->

        <section id="tab-scouting" class="tab-content hidden space-y-6">

            <div class="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-slate-900 p-5 rounded-xl border border-slate-800">

                <div>

                    <h1 class="text-2xl font-display font-bold uppercase tracking-wide text-white flex items-center">

                        <i class="fas fa-binoculars text-orange-500 mr-2.5"></i> Report Scouting Avversari

                    </h1>

                    <p class="text-slate-400 text-sm">Analisi dettagliata di quintetti, medie squadra, punti di forza e statistiche individuali.</p>

                </div>

                <div class="w-full md:w-72">

                    <label class="block text-xs text-slate-400 uppercase mb-1">Seleziona Squadra da Analizzare</label>

                    <select id="scouting-team-select" onchange="renderScoutingReport()" class="w-full bg-slate-800 border border-slate-700 text-white font-semibold rounded-lg px-3 py-2.5 focus:outline-none focus:border-orange-500">

                        <!-- Populated by JS -->

                    </select>

                </div>

            </div>



            <div id="scouting-content" class="space-y-6">

                <!-- Populated by JS -->

            </div>

        </section>



        <!-- TAB 5: ROSTER & SQUADRE -->

        <section id="tab-teams" class="tab-content hidden space-y-6">

            <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">

                <div>

                    <h1 class="text-2xl sm:text-3xl font-display font-bold uppercase tracking-wide text-white">Squadre Iscritte</h1>

                    <p class="text-slate-400 text-sm">Gestisci le società partecipanti al campionato di Serie C Puglia.</p>

                </div>

                <button onclick="openAddTeamModal()" class="bg-slate-800 hover:bg-slate-700 border border-slate-700 text-white px-4 py-2 rounded-lg font-semibold text-sm flex items-center transition">

                    <i class="fas fa-plus mr-2 text-orange-500"></i> Nuova Squadra

                </button>

            </div>



            <div id="teams-grid" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">

                <!-- Populated by JS -->

            </div>

        </section>



    </main>



    <!-- MODAL: VISUALIZZA TABELLINO PARTITA -->

    <div id="boxscoreModal" class="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 hidden flex items-center justify-center p-4">

        <div class="bg-slate-900 border border-slate-700 rounded-2xl max-w-5xl w-full max-h-[90vh] flex flex-col shadow-2xl">

            <div class="p-5 border-b border-slate-800 flex justify-between items-center bg-slate-950/50 rounded-t-2xl">

                <div>

                    <span id="bs-date-round" class="text-xs font-semibold text-orange-400 uppercase tracking-wider">Giornata 1</span>

                    <h3 id="bs-title" class="text-xl sm:text-2xl font-display font-bold text-white mt-0.5">Squadra A vs Squadra B</h3>

                </div>

                <div class="flex items-center space-x-2">

                    <button id="bs-edit-btn" class="bg-slate-800 hover:bg-slate-700 text-sky-400 px-3 py-1.5 rounded-lg text-xs font-semibold border border-slate-700 transition">

                        <i class="fas fa-edit mr-1"></i> Modifica

                    </button>

                    <button onclick="closeModal('boxscoreModal')" class="text-slate-400 hover:text-white p-2">

                        <i class="fas fa-times text-xl"></i>

                    </button>

                </div>

            </div>

            

            <div id="bs-body" class="p-5 overflow-y-auto space-y-6">

                <!-- Populated by JS -->

            </div>

        </div>

    </div>



    <!-- MODAL: NUOVA / MODIFICA PARTITA E TABELLINO -->

    <div id="matchFormModal" class="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 hidden flex items-center justify-center p-2 sm:p-4">

        <div class="bg-slate-900 border border-slate-700 rounded-2xl max-w-6xl w-full max-h-[95vh] flex flex-col shadow-2xl">

            <div class="p-4 sm:p-5 border-b border-slate-800 flex justify-between items-center bg-slate-950/50 rounded-t-2xl">

                <h3 id="match-form-title" class="text-xl font-display font-bold uppercase text-white">Inserisci Nuovo Tabellino</h3>

                <button onclick="closeModal('matchFormModal')" class="text-slate-400 hover:text-white p-1">

                    <i class="fas fa-times text-xl"></i>

                </button>

            </div>



            <form id="matchForm" onsubmit="saveMatch(event)" class="p-4 sm:p-6 overflow-y-auto space-y-6 flex-grow">

                <input type="hidden" id="edit-match-id">

                

                <!-- Match Info -->

                <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 bg-slate-800/50 p-4 rounded-xl border border-slate-800">

                    <div>

                        <label class="block text-xs text-slate-400 uppercase mb-1">Giornata</label>

                        <input type="number" id="form-round" min="1" required value="1" class="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:border-orange-500 focus:outline-none">

                    </div>

                    <div>

                        <label class="block text-xs text-slate-400 uppercase mb-1">Data Partita</label>

                        <input type="date" id="form-date" required class="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:border-orange-500 focus:outline-none">

                    </div>

                    <div>

                        <label class="block text-xs text-slate-400 uppercase mb-1">Squadra Casa</label>

                        <select id="form-home-team" onchange="updateFormTeamNames()" required class="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:border-orange-500 focus:outline-none"></select>

                    </div>

                    <div>

                        <label class="block text-xs text-slate-400 uppercase mb-1">Squadra Ospite</label>

                        <select id="form-away-team" onchange="updateFormTeamNames()" required class="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:border-orange-500 focus:outline-none"></select>

                    </div>

                </div>



                <!-- Scoreboard Override / Auto-calc -->

                <div class="flex flex-col sm:flex-row items-center justify-center gap-4 bg-slate-950 p-4 rounded-xl border border-slate-800">

                    <div class="text-center">

                        <span id="label-home-name" class="block text-xs text-slate-400 uppercase mb-1">Casa</span>

                        <input type="number" id="form-home-score" min="0" required class="w-24 text-center text-2xl font-display font-bold bg-slate-900 border border-slate-700 rounded-lg py-1.5 text-orange-400">

                    </div>

                    <div class="text-slate-500 font-bold text-xl pt-4">-</div>

                    <div class="text-center">

                        <span id="label-away-name" class="block text-xs text-slate-400 uppercase mb-1">Ospite</span>

                        <input type="number" id="form-away-score" min="0" required class="w-24 text-center text-2xl font-display font-bold bg-slate-900 border border-slate-700 rounded-lg py-1.5 text-sky-400">

                    </div>

                    <div class="sm:ml-6 pt-3 sm:pt-4">

                        <button type="button" onclick="autoCalculateScores()" class="text-xs bg-slate-800 hover:bg-slate-700 text-slate-300 px-3 py-2 rounded-lg border border-slate-700 transition">

                            <i class="fas fa-calculator mr-1 text-orange-400"></i> Calcola Punti da Tabellini

                        </button>

                    </div>

                </div>



                <!-- Boxscore Editors -->

                <div class="space-y-6">

                    <!-- Home Boxscore -->

                    <div class="border border-slate-800 rounded-xl overflow-hidden">

                        <div class="bg-slate-800/80 px-4 py-3 flex flex-wrap justify-between items-center gap-2">

                            <h4 class="font-display font-bold uppercase text-orange-400 flex items-center">

                                <i class="fas fa-home mr-2"></i> Tabellino <span id="box-home-title" class="ml-1">Casa</span>

                            </h4>

                            <div class="flex flex-wrap items-center gap-2">

                                <select id="quick-select-home" onchange="addSelectedRosterPlayer('home')" class="bg-slate-900 border border-slate-700 text-white text-xs rounded px-2.5 py-1.5 focus:outline-none focus:border-orange-500">

                                    <option value="">+ Seleziona da Roster...</option>

                                </select>

                                <button type="button" onclick="importAllRosterPlayers('home')" class="bg-slate-700 hover:bg-slate-600 text-white text-xs px-2.5 py-1.5 rounded font-semibold transition" title="Carica tutti i giocatori conosciuti della squadra">

                                    <i class="fas fa-users mr-1 text-orange-400"></i> Importa Roster

                                </button>

                                <button type="button" onclick="addPlayerRow('home')" class="bg-orange-500 hover:bg-orange-600 text-white text-xs px-3 py-1.5 rounded font-semibold transition">

                                    + Nuovo Giocatore

                                </button>

                            </div>

                        </div>

                        <div class="overflow-x-auto">

                            <table class="w-full text-left border-collapse text-xs">

                                <thead>

                                    <tr class="bg-slate-950 text-slate-400 border-b border-slate-800">

                                        <th class="p-2 w-16" title="Supporta 0, 00 e numeri">N°</th>

                                        <th class="p-2 min-w-[160px]">Giocatore</th>

                                        <th class="p-2 w-12 text-center" title="Quintetto Base">5+</th>

                                        <th class="p-2 w-16 text-center">MIN</th>

                                        <th class="p-2 w-16 text-center">PTS</th>

                                        <th class="p-2 w-16 text-center" title="Tiri da 2 Realizzati">2PT R</th>

                                        <th class="p-2 w-16 text-center" title="Tiri da 3 Realizzati">3PT R</th>

                                        <th class="p-2 w-24 text-center" title="Tiri Liberi Realizzati / Tentati">TL (R/T)</th>

                                        <th class="p-2 w-16 text-center">FALLI</th>

                                        <th class="p-2 w-10 text-center"></th>

                                    </tr>

                                </thead>

                                <tbody id="home-players-tbody" class="divide-y divide-slate-800/60"></tbody>

                            </table>

                        </div>

                    </div>



                    <!-- Away Boxscore -->

                    <div class="border border-slate-800 rounded-xl overflow-hidden">

                        <div class="bg-slate-800/80 px-4 py-3 flex flex-wrap justify-between items-center gap-2">

                            <h4 class="font-display font-bold uppercase text-sky-400 flex items-center">

                                <i class="fas fa-plane mr-2"></i> Tabellino <span id="box-away-title" class="ml-1">Ospite</span>

                            </h4>

                            <div class="flex flex-wrap items-center gap-2">

                                <select id="quick-select-away" onchange="addSelectedRosterPlayer('away')" class="bg-slate-900 border border-slate-700 text-white text-xs rounded px-2.5 py-1.5 focus:outline-none focus:border-sky-500">

                                    <option value="">+ Seleziona da Roster...</option>

                                </select>

                                <button type="button" onclick="importAllRosterPlayers('away')" class="bg-slate-700 hover:bg-slate-600 text-white text-xs px-2.5 py-1.5 rounded font-semibold transition" title="Carica tutti i giocatori conosciuti della squadra">

                                    <i class="fas fa-users mr-1 text-sky-400"></i> Importa Roster

                                </button>

                                <button type="button" onclick="addPlayerRow('away')" class="bg-sky-500 hover:bg-sky-600 text-white text-xs px-3 py-1.5 rounded font-semibold transition">

                                    + Nuovo Giocatore

                                </button>

                            </div>

                        </div>

                        <div class="overflow-x-auto">

                            <table class="w-full text-left border-collapse text-xs">

                                <thead>

                                    <tr class="bg-slate-950 text-slate-400 border-b border-slate-800">

                                        <th class="p-2 w-16" title="Supporta 0, 00 e numeri">N°</th>

                                        <th class="p-2 min-w-[160px]">Giocatore</th>

                                        <th class="p-2 w-12 text-center" title="Quintetto Base">5+</th>

                                        <th class="p-2 w-16 text-center">MIN</th>

                                        <th class="p-2 w-16 text-center">PTS</th>

                                        <th class="p-2 w-16 text-center" title="Tiri da 2 Realizzati">2PT R</th>

                                        <th class="p-2 w-16 text-center" title="Tiri da 3 Realizzati">3PT R</th>

                                        <th class="p-2 w-24 text-center" title="Tiri Liberi Realizzati / Tentati">TL (R/T)</th>

                                        <th class="p-2 w-16 text-center">FALLI</th>

                                        <th class="p-2 w-10 text-center"></th>

                                    </tr>

                                </thead>

                                <tbody id="away-players-tbody" class="divide-y divide-slate-800/60"></tbody>

                            </table>

                        </div>

                    </div>

                </div>



                <!-- Match Notes -->

                <div>

                    <label class="block text-xs text-slate-400 uppercase mb-1">Note Tattiche / Osservazioni Scouting sulla Partita</label>

                    <textarea id="form-notes" rows="2" placeholder="Es. Ottima difesa a zona nel 3° quarto, problema falli per i lunghi..." class="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:border-orange-500 focus:outline-none"></textarea>

                </div>



                <div class="flex justify-end space-x-3 pt-4 border-t border-slate-800">

                    <button type="button" onclick="closeModal('matchFormModal')" class="px-4 py-2 rounded-lg bg-slate-800 text-slate-300 hover:bg-slate-700 text-sm font-semibold">Annulla</button>

                    <button type="submit" class="px-6 py-2 rounded-lg bg-orange-500 hover:bg-orange-600 text-white text-sm font-semibold shadow-lg shadow-orange-500/20">Salva Partita e Tabellino</button>

                </div>

            </form>

        </div>

    </div>



    <!-- MODAL: AGGIUNGI SQUADRA -->

    <div id="addTeamModal" class="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 hidden flex items-center justify-center p-4">

        <div class="bg-slate-900 border border-slate-700 rounded-2xl max-w-md w-full p-6 shadow-2xl">

            <div class="flex justify-between items-center mb-4">

                <h3 class="text-xl font-display font-bold uppercase text-white">Aggiungi Squadra</h3>

                <button onclick="closeModal('addTeamModal')" class="text-slate-400 hover:text-white"><i class="fas fa-times"></i></button>

            </div>

            <form onsubmit="saveNewTeam(event)" class="space-y-4">

                <div>

                    <label class="block text-xs text-slate-400 uppercase mb-1">Nome Società</label>

                    <input type="text" id="new-team-name" required placeholder="Es. Virtus Molfetta" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:border-orange-500 focus:outline-none">

                </div>

                <div>

                    <label class="block text-xs text-slate-400 uppercase mb-1">Città / Provincia</label>

                    <input type="text" id="new-team-city" required placeholder="Es. Molfetta (BA)" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:border-orange-500 focus:outline-none">

                </div>

                <div>

                    <label class="block text-xs text-slate-400 uppercase mb-1">Colore Sociale</label>

                    <input type="color" id="new-team-color" value="#f97316" class="w-full h-10 bg-slate-950 border border-slate-700 rounded-lg cursor-pointer">

                </div>

                <div class="flex justify-end space-x-2 pt-2">

                    <button type="button" onclick="closeModal('addTeamModal')" class="px-4 py-2 rounded-lg bg-slate-800 text-slate-300 text-sm">Annulla</button>

                    <button type="submit" class="px-4 py-2 rounded-lg bg-orange-500 text-white text-sm font-semibold">Salva Squadra</button>

                </div>

            </form>

        </div>

    </div>



    <!-- MODAL: GESTIONE DATI (EXPORT / IMPORT / RESET) -->

    <div id="dataModal" class="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 hidden flex items-center justify-center p-4">

        <div class="bg-slate-900 border border-slate-700 rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-5">

            <div class="flex justify-between items-center border-b border-slate-800 pb-3">

                <h3 class="text-xl font-display font-bold uppercase text-white flex items-center">

                    <i class="fas fa-database text-orange-500 mr-2"></i> Backup & Gestione Dati

                </h3>

                <button onclick="closeModal('dataModal')" class="text-slate-400 hover:text-white"><i class="fas fa-times"></i></button>

            </div>

            

            <p class="text-sm text-slate-400">

                I dati inseriti vengono salvati automaticamente nel browser. Puoi esportare un file di backup (JSON) per condividerlo con lo staff o ripristinarlo su un altro dispositivo.

            </p>



            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">

                <button onclick="exportData()" class="bg-emerald-600 hover:bg-emerald-500 text-white py-2.5 px-4 rounded-xl font-semibold text-sm flex items-center justify-center transition">

                    <i class="fas fa-download mr-2"></i> Esporta Backup JSON

                </button>

                <label class="bg-sky-600 hover:bg-sky-500 text-white py-2.5 px-4 rounded-xl font-semibold text-sm flex items-center justify-center cursor-pointer transition">

                    <i class="fas fa-upload mr-2"></i> Importa Backup JSON

                    <input type="file" accept=".json" onchange="importData(event)" class="hidden">

                </label>

            </div>



            <div class="pt-4 border-t border-slate-800 flex justify-between items-center">

                <span class="text-xs text-slate-500">Vuoi ripartire dai dati demo iniziali?</span>

                <button onclick="resetToDemoData()" class="text-xs text-rose-400 hover:text-rose-300 underline">Ripristina Dati Demo</button>

            </div>

        </div>

    </div>



    <script>

        // ==========================================

        // 1. INITIAL DEMO DATA (SERIE C PUGLIA)

        // ==========================================

        const DEFAULT_DATA = {

            teams: [

                { id: 't1', name: 'New Virtus Mesagne', city: 'Mesagne (BR)', color: '#eab308' },

                { id: 't2', name: 'Cestistica Barletta', city: 'Barletta (BT)', color: '#ef4444' },

                { id: 't3', name: 'Action Now Monopoli', city: 'Monopoli (BA)', color: '#06b6d4' },

                { id: 't4', name: 'Libertas Altamura', city: 'Altamura (BA)', color: '#ef4444' },

                { id: 't5', name: 'Cus Foggia Basket', city: 'Foggia (FG)', color: '#3b82f6' },

                { id: 't6', name: 'Valentino Castellaneta', city: 'Castellaneta (TA)', color: '#f97316' },

                { id: 't7', name: 'LSB Lecce', city: 'Lecce (LE)', color: '#facc15' },

                { id: 't8', name: 'Sveva Pall. Lucera', city: 'Lucera (FG)', color: '#38bdf8' }

            ],

            matches: [

                {

                    id: 'm1',

                    round: 1,

                    date: '2024-10-06',

                    homeTeamId: 't1',

                    awayTeamId: 't2',

                    homeScore: 78,

                    awayScore: 72,

                    notes: 'Mesagne domina a rimbalzo nel finale. Ottima prova balistica di Gallo.',

                    homeStats: [

                        { num: '0', name: 'Gallo M.', starter: true, min: 34, pts: 24, fg2m: 6, fg3m: 3, ftm: 3, fta: 4, pf: 2 },

                        { num: '00', name: 'Rizzo A.', starter: true, min: 31, pts: 18, fg2m: 5, fg3m: 2, ftm: 2, fta: 2, pf: 3 },

                        { num: '11', name: 'Potì G.', starter: true, min: 28, pts: 14, fg2m: 5, fg3m: 0, ftm: 4, fta: 6, pf: 4 },

                        { num: '15', name: 'Stella F.', starter: true, min: 25, pts: 10, fg2m: 3, fg3m: 1, ftm: 1, fta: 2, pf: 2 },

                        { num: '23', name: 'Carriero L.', starter: true, min: 22, pts: 6, fg2m: 3, fg3m: 0, ftm: 0, fta: 0, pf: 3 },

                        { num: '9', name: 'Gualano D.', starter: false, min: 18, pts: 6, fg2m: 1, fg3m: 1, ftm: 1, fta: 2, pf: 1 }

                    ],

                    awayStats: [

                        { num: '5', name: 'Falcone C.', starter: true, min: 35, pts: 22, fg2m: 5, fg3m: 3, ftm: 3, fta: 3, pf: 2 },

                        { num: '10', name: 'Gambarota G.', starter: true, min: 32, pts: 16, fg2m: 4, fg3m: 2, ftm: 2, fta: 4, pf: 3 },

                        { num: '14', name: 'Serino M.', starter: true, min: 29, pts: 14, fg2m: 6, fg3m: 0, ftm: 2, fta: 3, pf: 4 },

                        { num: '21', name: 'Whelan P.', starter: true, min: 27, pts: 11, fg2m: 4, fg3m: 1, ftm: 0, fta: 0, pf: 2 },

                        { num: '33', name: 'Mastrodonato L.', starter: true, min: 20, pts: 5, fg2m: 2, fg3m: 0, ftm: 1, fta: 2, pf: 5 },

                        { num: '8', name: 'Doronzo R.', starter: false, min: 15, pts: 4, fg2m: 2, fg3m: 0, ftm: 0, fta: 0, pf: 1 }

                    ]

                },

                {

                    id: 'm2',

                    round: 1,

                    date: '2024-10-06',

                    homeTeamId: 't3',

                    awayTeamId: 't4',

                    homeScore: 84,

                    awayScore: 79,

                    notes: 'Ritmo altissimo imposto da Monopoli, Altamura resta a contatto grazie ai tiri da 3.',

                    homeStats: [

                        { num: '7', name: 'Laquintana G.', starter: true, min: 33, pts: 21, fg2m: 5, fg3m: 2, ftm: 5, fta: 6, pf: 2 },

                        { num: '12', name: 'Annese A.', starter: true, min: 30, pts: 19, fg2m: 4, fg3m: 3, ftm: 2, fta: 2, pf: 3 },

                        { num: '24', name: 'Vanni M.', starter: true, min: 28, pts: 16, fg2m: 6, fg3m: 0, ftm: 4, fta: 5, pf: 3 },

                        { num: '3', name: 'Formica D.', starter: true, min: 26, pts: 12, fg2m: 2, fg3m: 2, ftm: 2, fta: 2, pf: 2 },

                        { num: '19', name: 'Bellantuono S.', starter: true, min: 24, pts: 9, fg2m: 3, fg3m: 1, ftm: 0, fta: 0, pf: 4 },

                        { num: '11', name: 'Spatti A.', starter: false, min: 19, pts: 7, fg2m: 2, fg3m: 1, ftm: 0, fta: 0, pf: 1 }

                    ],

                    awayStats: [

                        { num: '1', name: 'Radovic N.', starter: true, min: 36, pts: 25, fg2m: 7, fg3m: 2, ftm: 5, fta: 6, pf: 2 },

                        { num: '9', name: 'De Bartolo G.', starter: true, min: 31, pts: 18, fg2m: 3, fg3m: 4, ftm: 0, fta: 0, pf: 3 },

                        { num: '13', name: 'Maietta F.', starter: true, min: 29, pts: 14, fg2m: 5, fg3m: 1, ftm: 1, fta: 2, pf: 3 },

                        { num: '20', name: 'Fui D.', starter: true, min: 25, pts: 10, fg2m: 2, fg3m: 2, ftm: 0, fta: 0, pf: 4 },

                        { num: '32', name: 'Manicone P.', starter: true, min: 22, pts: 8, fg2m: 4, fg3m: 0, ftm: 0, fta: 2, pf: 3 },

                        { num: '6', name: 'Castoro L.', starter: false, min: 17, pts: 4, fg2m: 2, fg3m: 0, ftm: 0, fta: 0, pf: 2 }

                    ]

                },

                {

                    id: 'm3',

                    round: 2,

                    date: '2024-10-13',

                    homeTeamId: 't2',

                    awayTeamId: 't3',

                    homeScore: 75,

                    awayScore: 81,

                    notes: 'Colpo esterno di Monopoli al PalaDisfida. Falcone ancora top scorer per Barletta.',

                    homeStats: [

                        { num: '5', name: 'Falcone C.', starter: true, min: 36, pts: 26, fg2m: 6, fg3m: 3, ftm: 5, fta: 6, pf: 3 },

                        { num: '10', name: 'Gambarota G.', starter: true, min: 33, pts: 15, fg2m: 4, fg3m: 1, ftm: 4, fta: 4, pf: 2 },

                        { num: '14', name: 'Serino M.', starter: true, min: 30, pts: 14, fg2m: 5, fg3m: 0, ftm: 4, fta: 6, pf: 4 },

                        { num: '21', name: 'Whelan P.', starter: true, min: 28, pts: 12, fg2m: 3, fg3m: 2, ftm: 0, fta: 0, pf: 3 },

                        { num: '33', name: 'Mastrodonato L.', starter: true, min: 21, pts: 8, fg2m: 3, fg3m: 0, ftm: 2, fta: 2, pf: 4 }

                    ],

                    awayStats: [

                        { num: '7', name: 'Laquintana G.', starter: true, min: 34, pts: 23, fg2m: 6, fg3m: 2, ftm: 5, fta: 5, pf: 2 },

                        { num: '24', name: 'Vanni M.', starter: true, min: 31, pts: 20, fg2m: 8, fg3m: 0, ftm: 4, fta: 5, pf: 3 },

                        { num: '12', name: 'Annese A.', starter: true, min: 29, pts: 15, fg2m: 3, fg3m: 3, ftm: 0, fta: 0, pf: 2 },

                        { num: '3', name: 'Formica D.', starter: true, min: 27, pts: 13, fg2m: 4, fg3m: 1, ftm: 2, fta: 2, pf: 3 },

                        { num: '19', name: 'Bellantuono S.', starter: true, min: 23, pts: 10, fg2m: 4, fg3m: 0, ftm: 2, fta: 4, pf: 3 }

                    ]

                }

            ]

        };



        // ==========================================

        // 2. STATE MANAGEMENT

        // ==========================================

        let appData = loadData();



        function loadData() {

            const saved = localStorage.getItem('serieCPugliaStats_v1');

            if (saved) {

                try {

                    const parsed = JSON.parse(saved);

                    // Assicura che i numeri di maglia siano sempre trattati come stringhe (es. "0" vs "00")

                    if (parsed.matches) {

                        parsed.matches.forEach(m => {

                            (m.homeStats || []).forEach(p => { p.num = normalizeJerseyNum(p.num); });

                            (m.awayStats || []).forEach(p => { p.num = normalizeJerseyNum(p.num); });

                        });

                    }

                    return parsed;

                } catch (e) {

                    console.error("Errore caricamento dati:", e);

                }

            }

            return JSON.parse(JSON.stringify(DEFAULT_DATA));

        }



        function saveData() {

            localStorage.setItem('serieCPugliaStats_v1', JSON.stringify(appData));

            refreshAllViews();

        }



        function resetToDemoData() {

            if (confirm("Sei sicuro di voler cancellare i dati attuali e ripristinare quelli dimostrativi?")) {

                appData = JSON.parse(JSON.stringify(DEFAULT_DATA));

                saveData();

                closeModal('dataModal');

            }

        }



        // ==========================================

        // 3. HELPER FUNCTIONS (NUMERO 0 vs 00 & ROSTER)

        // ==========================================

        function normalizeJerseyNum(val) {

            if (val === null || val === undefined) return '';

            return String(val).trim();

        }



        // Ordinamento cestistico: "0" prima di "00", poi in ordine numerico crescente ("1", "2", "10"...)

        function compareJerseyNumbers(a, b) {

            const numA = normalizeJerseyNum(a);

            const numB = normalizeJerseyNum(b);

            if (numA === numB) return 0;

            if (numA === '0') return -1;

            if (numB === '0') return 1;

            if (numA === '00') return -1;

            if (numB === '00') return 1;

            const intA = parseInt(numA, 10);

            const intB = parseInt(numB, 10);

            if (!isNaN(intA) && !isNaN(intB)) {

                return intA - intB;

            }

            return numA.localeCompare(numB);

        }



        // Estrae tutti i giocatori univoci che hanno già giocato per una specifica squadra

        function getKnownRosterForTeam(teamId) {

            const rosterMap = {};

            appData.matches.forEach(m => {

                let statsList = [];

                if (m.homeTeamId === teamId) statsList = m.homeStats || [];

                else if (m.awayTeamId === teamId) statsList = m.awayStats || [];



                statsList.forEach(p => {

                    const num = normalizeJerseyNum(p.num);

                    const name = (p.name || '').trim();

                    if (!name) return;

                    // Chiave univoca che distingue chiaramente '0' da '00'

                    const key = `${name.toLowerCase()}__#${num}`;

                    if (!rosterMap[key]) {

                        rosterMap[key] = {

                            num: num,

                            name: name,

                            games: 0

                        };

                    }

                    rosterMap[key].games += 1;

                });

            });



            return Object.values(rosterMap).sort((a, b) => compareJerseyNumbers(a.num, b.num));

        }



        // ==========================================

        // 4. NAVIGATION & UI HELPERS

        // ==========================================

        function switchTab(tabId) {

            document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));

            document.getElementById(`tab-${tabId}`).classList.remove('hidden');



            document.querySelectorAll('.nav-btn').forEach(btn => {

                btn.classList.remove('tab-active', 'text-orange-500');

                btn.classList.add('text-slate-300');

            });

            const activeNav = document.getElementById(`nav-${tabId}`);

            if (activeNav) {

                activeNav.classList.add('tab-active');

                activeNav.classList.remove('text-slate-300');

            }



            if (tabId === 'scouting') renderScoutingReport();

        }



        function openModal(id) {

            document.getElementById(id).classList.remove('hidden');

        }



        function closeModal(id) {

            document.getElementById(id).classList.add('hidden');

        }



        function getTeam(id) {

            return appData.teams.find(t => t.id === id) || { id, name: 'Squadra Sconosciuta', city: '', color: '#64748b' };

        }



        function calcPct(made, att) {

            if (!att || att === 0) return '0.0%';

            return ((made / att) * 100).toFixed(1) + '%';

        }



        // ==========================================

        // 5. CORE ANALYTICS ENGINE

        // ==========================================

        function computeStandings() {

            const table = {};

            appData.teams.forEach(t => {

                table[t.id] = {

                    team: t,

                    pts: 0,

                    gp: 0,

                    w: 0,

                    l: 0,

                    pf: 0,

                    pa: 0

                };

            });



            appData.matches.forEach(m => {

                if (!table[m.homeTeamId] || !table[m.awayTeamId]) return;

                const h = table[m.homeTeamId];

                const a = table[m.awayTeamId];



                h.gp++;

                a.gp++;

                h.pf += Number(m.homeScore);

                h.pa += Number(m.awayScore);

                a.pf += Number(m.awayScore);

                a.pa += Number(m.homeScore);



                if (Number(m.homeScore) > Number(m.awayScore)) {

                    h.w++;

                    h.pts += 2;

                    a.l++;

                } else if (Number(m.awayScore) > Number(m.homeScore)) {

                    a.w++;

                    a.pts += 2;

                    h.l++;

                }

            });



            return Object.values(table).sort((a, b) => {

                if (b.pts !== a.pts) return b.pts - a.pts;

                const diffA = a.pf - a.pa;

                const diffB = b.pf - b.pa;

                if (diffB !== diffA) return diffB - diffA;

                return b.pf - a.pf;

            });

        }



        function computeAllPlayerStats() {

            const players = {};



            appData.matches.forEach(m => {

                const processTeamStats = (statsList, teamId) => {

                    (statsList || []).forEach(p => {

                        const num = normalizeJerseyNum(p.num);

                        const name = (p.name || '').trim();

                        // Chiave che mantiene distinti numero 0 e 00 nella stessa squadra

                        const key = `${teamId}_${name.toLowerCase()}_#${num}`;

                        if (!players[key]) {

                            players[key] = {

                                num: num,

                                name: name,

                                teamId: teamId,

                                gp: 0,

                                gs: 0,

                                min: 0,

                                pts: 0,

                                fg2m: 0,

                                fg3m: 0,

                                ftm: 0,

                                fta: 0,

                                pf: 0

                            };

                        }

                        const rec = players[key];

                        rec.gp += 1;

                        if (p.starter) rec.gs += 1;

                        rec.min += Number(p.min || 0);

                        rec.pts += Number(p.pts || 0);

                        rec.fg2m += Number(p.fg2m || 0);

                        rec.fg3m += Number(p.fg3m || 0);

                        rec.ftm += Number(p.ftm || 0);

                        rec.fta += Number(p.fta || 0);

                        rec.pf += Number(p.pf || 0);

                    });

                };



                processTeamStats(m.homeStats, m.homeTeamId);

                processTeamStats(m.awayStats, m.awayTeamId);

            });



            return Object.values(players);

        }



        // ==========================================

        // 6. RENDER FUNCTIONS

        // ==========================================

        function refreshAllViews() {

            populateSelectDropdowns();

            renderDashboard();

            renderStandings();

            renderMatches();

            renderScoutingReport();

            renderTeams();

        }



        function populateSelectDropdowns() {

            const filterSelect = document.getElementById('filter-match-team');

            const scoutSelect = document.getElementById('scouting-team-select');

            const currentFilter = filterSelect.value;

            const currentScout = scoutSelect.value;



            let optionsHtml = `<option value="ALL">Tutte le squadre</option>`;

            let teamOnlyOptions = ``;



            appData.teams.forEach(t => {

                optionsHtml += `<option value="${t.id}">${t.name}</option>`;

                teamOnlyOptions += `<option value="${t.id}">${t.name}</option>`;

            });



            filterSelect.innerHTML = optionsHtml;

            if (currentFilter) filterSelect.value = currentFilter;



            scoutSelect.innerHTML = teamOnlyOptions;

            if (currentScout && appData.teams.some(t => t.id === currentScout)) {

                scoutSelect.value = currentScout;

            }

        }



        function renderDashboard() {

            const totalMatches = appData.matches.length;

            let totalPoints = 0;

            appData.matches.forEach(m => totalPoints += (Number(m.homeScore) + Number(m.awayScore)));

            const avgGamePts = totalMatches ? (totalPoints / totalMatches).toFixed(1) : '0.0';



            const allPlayers = computeAllPlayerStats();

            const topScorer = [...allPlayers].sort((a, b) => (b.pts / b.gp) - (a.pts / a.gp))[0];



            const kpiHtml = `

                <div class="bg-slate-900 border border-slate-800 p-4 rounded-xl shadow">

                    <div class="text-slate-400 text-xs uppercase font-semibold">Squadre Iscritte</div>

                    <div class="text-3xl font-display font-bold text-white mt-1">${appData.teams.length}</div>

                    <div class="text-xs text-emerald-400 mt-1"><i class="fas fa-check-circle mr-1"></i> Girone Unico Puglia</div>

                </div>

                <div class="bg-slate-900 border border-slate-800 p-4 rounded-xl shadow">

                    <div class="text-slate-400 text-xs uppercase font-semibold">Partite Registrate</div>

                    <div class="text-3xl font-display font-bold text-white mt-1">${totalMatches}</div>

                    <div class="text-xs text-slate-400 mt-1">Con tabellini completi</div>

                </div>

                <div class="bg-slate-900 border border-slate-800 p-4 rounded-xl shadow">

                    <div class="text-slate-400 text-xs uppercase font-semibold">Media Punti / Gara</div>

                    <div class="text-3xl font-display font-bold text-sky-400 mt-1">${avgGamePts}</div>

                    <div class="text-xs text-slate-400 mt-1">Somma entrambe le squadre</div>

                </div>

                <div class="bg-slate-900 border border-slate-800 p-4 rounded-xl shadow">

                    <div class="text-slate-400 text-xs uppercase font-semibold">Capocannoniere (PPG)</div>

                    <div class="text-2xl font-display font-bold text-orange-500 mt-1 truncate">${topScorer ? `#${topScorer.num} ${topScorer.name}` : '-'}</div>

                    <div class="text-xs text-slate-300 mt-1">${topScorer ? `${(topScorer.pts / topScorer.gp).toFixed(1)} PPG (${getTeam(topScorer.teamId).name})` : 'Nessun dato'}</div>

                </div>

            `;

            document.getElementById('dashboard-kpis').innerHTML = kpiHtml;



            // Top Scorers Table

            const sortedScorers = [...allPlayers]

                .filter(p => p.gp > 0)

                .sort((a, b) => (b.pts / b.gp) - (a.pts / a.gp))

                .slice(0, 7);



            const scorersBody = document.getElementById('top-scorers-body');

            if (sortedScorers.length === 0) {

                scorersBody.innerHTML = `<tr><td colspan="6" class="py-6 text-center text-slate-500">Nessun dato giocatore disponibile.</td></tr>`;

            } else {

                scorersBody.innerHTML = sortedScorers.map((p, idx) => {

                    const team = getTeam(p.teamId);

                    const ppg = (p.pts / p.gp).toFixed(1);

                    return `

                        <tr class="hover:bg-slate-800/40 transition">

                            <td class="py-2.5 px-3 font-bold text-slate-400">${idx + 1}</td>

                            <td class="py-2.5 px-3 font-semibold text-white">

                                <span class="text-xs bg-slate-800 text-slate-300 px-1.5 py-0.5 rounded mr-1.5 font-mono">#${p.num}</span>

                                ${p.name}

                            </td>

                            <td class="py-2.5 px-3 text-slate-300 text-xs">

                                <span class="inline-block w-2 h-2 rounded-full mr-1.5" style="background:${team.color}"></span>

                                ${team.name}

                            </td>

                            <td class="py-2.5 px-3 text-center text-slate-400">${p.gp}</td>

                            <td class="py-2.5 px-3 text-center text-slate-300">${p.pts}</td>

                            <td class="py-2.5 px-3 text-right font-display font-bold text-orange-400 text-base">${ppg}</td>

                        </tr>

                    `;

                }).join('');

            }



            // Recent Matches

            const recentMatches = [...appData.matches].sort((a, b) => new Date(b.date) - new Date(a.date)).slice(0, 4);

            const recentList = document.getElementById('recent-matches-list');

            if (recentMatches.length === 0) {

                recentList.innerHTML = `<p class="text-sm text-slate-500 text-center py-4">Nessuna partita inserita.</p>`;

            } else {

                recentList.innerHTML = recentMatches.map(m => {

                    const h = getTeam(m.homeTeamId);

                    const a = getTeam(m.awayTeamId);

                    const hWin = Number(m.homeScore) > Number(m.awayScore);

                    return `

                        <div onclick="openBoxscoreModal('${m.id}')" class="bg-slate-950/70 hover:bg-slate-800/80 border border-slate-800 p-3 rounded-lg cursor-pointer transition">

                            <div class="flex justify-between text-[11px] text-slate-400 mb-1.5">

                                <span>Giornata ${m.round}</span>

                                <span>${m.date}</span>

                            </div>

                            <div class="flex justify-between items-center text-sm">

                                <span class="${hWin ? 'font-bold text-white' : 'text-slate-300'}">${h.name}</span>

                                <span class="font-display font-bold ${hWin ? 'text-orange-400' : 'text-slate-400'}">${m.homeScore}</span>

                            </div>

                            <div class="flex justify-between items-center text-sm mt-1">

                                <span class="${!hWin ? 'font-bold text-white' : 'text-slate-300'}">${a.name}</span>

                                <span class="font-display font-bold ${!hWin ? 'text-sky-400' : 'text-slate-400'}">${m.awayScore}</span>

                            </div>

                        </div>

                    `;

                }).join('');

            }

        }



        function renderStandings() {

            const standings = computeStandings();

            const tbody = document.getElementById('standings-body');



            tbody.innerHTML = standings.map((row, idx) => {

                const diff = row.pf - row.pa;

                const diffStr = diff > 0 ? `+${diff}` : diff;

                const pfg = row.gp ? (row.pf / row.gp).toFixed(1) : '0.0';

                const psg = row.gp ? (row.pa / row.gp).toFixed(1) : '0.0';



                return `

                    <tr class="hover:bg-slate-800/40 transition">

                        <td class="py-3 px-4 text-center font-bold ${idx < 4 ? 'text-orange-400' : 'text-slate-400'}">${idx + 1}</td>

                        <td class="py-3 px-4 font-semibold text-white flex items-center">

                            <span class="w-3 h-3 rounded-full mr-2.5 flex-shrink-0" style="background-color: ${row.team.color}"></span>

                            <div>

                                <div>${row.team.name}</div>

                                <div class="text-[11px] text-slate-500 font-normal">${row.team.city}</div>

                            </div>

                        </td>

                        <td class="py-3 px-3 text-center font-display font-bold text-base text-white bg-slate-800/30">${row.pts}</td>

                        <td class="py-3 px-3 text-center text-slate-300">${row.gp}</td>

                        <td class="py-3 px-3 text-center text-emerald-400 font-semibold">${row.w}</td>

                        <td class="py-3 px-3 text-center text-rose-400">${row.l}</td>

                        <td class="py-3 px-3 text-center text-slate-300 hidden sm:table-cell">${row.pf}</td>

                        <td class="py-3 px-3 text-center text-slate-300 hidden sm:table-cell">${row.pa}</td>

                        <td class="py-3 px-3 text-center font-semibold ${diff >= 0 ? 'text-emerald-400' : 'text-rose-400'} hidden md:table-cell">${diffStr}</td>

                        <td class="py-3 px-3 text-center text-slate-400 hidden lg:table-cell">${pfg}</td>

                        <td class="py-3 px-3 text-center text-slate-400 hidden lg:table-cell">${psg}</td>

                        <td class="py-3 px-4 text-right">

                            <button onclick="goToTeamScouting('${row.team.id}')" class="text-xs bg-slate-800 hover:bg-orange-500 text-slate-200 hover:text-white px-2.5 py-1.5 rounded transition">

                                <i class="fas fa-search mr-1"></i> Scout

                            </button>

                        </td>

                    </tr>

                `;

            }).join('');

        }



        function goToTeamScouting(teamId) {

            document.getElementById('scouting-team-select').value = teamId;

            switchTab('scouting');

        }



        function renderMatches() {

            const filterTeam = document.getElementById('filter-match-team').value;

            let filtered = [...appData.matches].sort((a, b) => new Date(b.date) - new Date(a.date));



            if (filterTeam !== 'ALL') {

                filtered = filtered.filter(m => m.homeTeamId === filterTeam || m.awayTeamId === filterTeam);

            }



            const container = document.getElementById('matches-container');

            if (filtered.length === 0) {

                container.innerHTML = `<div class="col-span-full text-center py-12 bg-slate-900 rounded-xl border border-slate-800 text-slate-400">Nessuna partita trovata per i criteri selezionati.</div>`;

                return;

            }



            container.innerHTML = filtered.map(m => {

                const h = getTeam(m.homeTeamId);

                const a = getTeam(m.awayTeamId);

                const hWin = Number(m.homeScore) > Number(m.awayScore);



                return `

                    <div class="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg hover:border-slate-700 transition flex flex-col justify-between">

                        <div>

                            <div class="flex justify-between items-center text-xs text-slate-400 mb-3 pb-2 border-b border-slate-800">

                                <span class="bg-slate-800 text-orange-400 font-semibold px-2.5 py-0.5 rounded">Giornata ${m.round}</span>

                                <span><i class="far fa-calendar mr-1"></i> ${m.date}</span>

                            </div>

                            

                            <div class="space-y-2.5 my-3">

                                <div class="flex justify-between items-center">

                                    <div class="flex items-center space-x-2.5">

                                        <span class="w-3 h-3 rounded-full" style="background:${h.color}"></span>

                                        <span class="text-base ${hWin ? 'font-bold text-white' : 'text-slate-300'}">${h.name}</span>

                                    </div>

                                    <span class="text-2xl font-display font-bold ${hWin ? 'text-orange-400' : 'text-slate-400'}">${m.homeScore}</span>

                                </div>

                                <div class="flex justify-between items-center">

                                    <div class="flex items-center space-x-2.5">

                                        <span class="w-3 h-3 rounded-full" style="background:${a.color}"></span>

                                        <span class="text-base ${!hWin ? 'font-bold text-white' : 'text-slate-300'}">${a.name}</span>

                                    </div>

                                    <span class="text-2xl font-display font-bold ${!hWin ? 'text-sky-400' : 'text-slate-400'}">${m.awayScore}</span>

                                </div>

                            </div>



                            ${m.notes ? `<p class="text-xs text-slate-400 italic bg-slate-950/60 p-2.5 rounded-lg border border-slate-800/80 mt-3">"${m.notes}"</p>` : ''}

                        </div>



                        <div class="flex justify-between items-center mt-4 pt-3 border-t border-slate-800">

                            <button onclick="deleteMatch('${m.id}')" class="text-xs text-rose-400 hover:text-rose-300">

                                <i class="fas fa-trash-alt mr-1"></i> Elimina

                            </button>

                            <div class="space-x-2">

                                <button onclick="openEditMatchModal('${m.id}')" class="text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 px-3 py-1.5 rounded-lg transition">

                                    <i class="fas fa-edit mr-1"></i> Modifica

                                </button>

                                <button onclick="openBoxscoreModal('${m.id}')" class="text-xs bg-orange-500 hover:bg-orange-600 text-white font-semibold px-3 py-1.5 rounded-lg transition">

                                    <i class="fas fa-list-ol mr-1"></i> Tabellino

                                </button>

                            </div>

                        </div>

                    </div>

                `;

            }).join('');

        }



        // ==========================================

        // 7. SCOUTING REPORT ENGINE (POTENZIATO)

        // ==========================================

        function renderScoutingReport() {

            const teamId = document.getElementById('scouting-team-select').value;

            const container = document.getElementById('scouting-content');

            if (!teamId) {

                container.innerHTML = `<p class="text-slate-400">Seleziona una squadra.</p>`;

                return;

            }



            const team = getTeam(teamId);

            const teamMatches = appData.matches.filter(m => m.homeTeamId === teamId || m.awayTeamId === teamId);

            const allPlayers = computeAllPlayerStats().filter(p => p.teamId === teamId);



            if (teamMatches.length === 0) {

                container.innerHTML = `

                    <div class="bg-slate-900 border border-slate-800 rounded-xl p-8 text-center">

                        <i class="fas fa-folder-open text-4xl text-slate-600 mb-3"></i>

                        <h3 class="text-lg font-bold text-white">Nessuna partita disputata da ${team.name}</h3>

                        <p class="text-sm text-slate-400 mt-1">Inserisci almeno un tabellino per generare il report di scouting automatico.</p>

                    </div>

                `;

                return;

            }



            // Aggregate Team Totals & Averages (Solo dati disponibili!)

            let gp = teamMatches.length;

            let wins = 0, ptsFor = 0, ptsAgainst = 0;

            let tot2m = 0, tot3m = 0, totFtm = 0, totFta = 0, totPf = 0;



            teamMatches.forEach(m => {

                const isHome = m.homeTeamId === teamId;

                const myScore = Number(isHome ? m.homeScore : m.awayScore);

                const oppScore = Number(isHome ? m.awayScore : m.homeScore);

                const myStats = isHome ? m.homeStats : m.awayStats;



                if (myScore > oppScore) wins++;

                ptsFor += myScore;

                ptsAgainst += oppScore;



                (myStats || []).forEach(p => {

                    tot2m += Number(p.fg2m || 0);

                    tot3m += Number(p.fg3m || 0);

                    totFtm += Number(p.ftm || 0);

                    totFta += Number(p.fta || 0);

                    totPf += Number(p.pf || 0);

                });

            });



            const avgPtsFor = (ptsFor / gp).toFixed(1);

            const avgPtsAgainst = (ptsAgainst / gp).toFixed(1);

            const avg2m = (tot2m / gp).toFixed(1);

            const avg3m = (tot3m / gp).toFixed(1);

            const ftPct = calcPct(totFtm, totFta);

            const avgPf = (totPf / gp).toFixed(1);



            // Distribuzione punti per tipologia di tiro

            const ptsFrom2 = tot2m * 2;

            const ptsFrom3 = tot3m * 3;

            const ptsFromFt = totFtm;

            const totalShotPts = ptsFrom2 + ptsFrom3 + ptsFromFt;

            const share2 = totalShotPts ? ((ptsFrom2 / totalShotPts) * 100).toFixed(0) : 0;

            const share3 = totalShotPts ? ((ptsFrom3 / totalShotPts) * 100).toFixed(0) : 0;

            const shareFt = totalShotPts ? ((ptsFromFt / totalShotPts) * 100).toFixed(0) : 0;



            // --- ANALISI QUINTETTI ---

            // 1. Quintetto Base Tipo: i 5 giocatori con più partenze in quintetto (gs), a parità minutaggio totale

            const startingFive = [...allPlayers]

                .sort((a, b) => {

                    if (b.gs !== a.gs) return b.gs - a.gs;

                    return b.min - a.min;

                })

                .slice(0, 5);



            // 2. Quintetto Più Prolifico: i 5 giocatori con la media punti (PPG) più alta della squadra

            const prolificFive = [...allPlayers]

                .filter(p => p.gp > 0)

                .sort((a, b) => (b.pts / b.gp) - (a.pts / a.gp))

                .slice(0, 5);



            const startingFiveCombinedPPG = startingFive.reduce((sum, p) => sum + (p.pts / p.gp), 0).toFixed(1);

            const prolificFiveCombinedPPG = prolificFive.reduce((sum, p) => sum + (p.pts / p.gp), 0).toFixed(1);



            // Best individual performers

            const byPPG = [...allPlayers].sort((a, b) => (b.pts / b.gp) - (a.pts / a.gp));

            const by3PM = [...allPlayers].sort((a, b) => (b.fg3m / b.gp) - (a.fg3m / a.gp));

            const byFouls = [...allPlayers].sort((a, b) => (b.pf / b.gp) - (a.pf / a.gp));

            const rosterSorted = [...allPlayers].sort((a, b) => (b.pts / b.gp) - (a.pts / a.gp));



            container.innerHTML = `

                <!-- Team Overview Banner -->

                <div class="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-lg">

                    <div class="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 pb-5 border-b border-slate-800">

                        <div class="flex items-center space-x-3">

                            <span class="w-5 h-5 rounded-full shadow" style="background:${team.color}"></span>

                            <div>

                                <h2 class="text-2xl font-display font-bold text-white uppercase">${team.name}</h2>

                                <p class="text-xs text-slate-400">${team.city} • Record: <strong class="text-white">${wins}V - ${gp - wins}P</strong> (${gp} gare)</p>

                            </div>

                        </div>

                        <div class="flex flex-wrap gap-2 text-xs">

                            <span class="bg-slate-800 px-3 py-1.5 rounded-lg text-slate-300">Attacco: <strong class="text-orange-400">${avgPtsFor} PPG</strong></span>

                            <span class="bg-slate-800 px-3 py-1.5 rounded-lg text-slate-300">Difesa: <strong class="text-sky-400">${avgPtsAgainst} PPG</strong></span>

                            <span class="bg-slate-800 px-3 py-1.5 rounded-lg text-slate-300">Falli/Gara: <strong class="text-rose-400">${avgPf}</strong></span>

                        </div>

                    </div>



                    <!-- Team Shooting & Metrics -->

                    <div class="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-5">

                        <div class="bg-slate-950/60 p-3.5 rounded-lg border border-slate-800/80 text-center">

                            <div class="text-xs text-slate-400 uppercase">Canestri da 2 / Gara</div>

                            <div class="text-xl font-display font-bold text-white mt-1">${avg2m}</div>

                            <div class="text-[11px] text-slate-500">${share2}% dei punti segnati</div>

                        </div>

                        <div class="bg-slate-950/60 p-3.5 rounded-lg border border-slate-800/80 text-center">

                            <div class="text-xs text-slate-400 uppercase">Triple / Gara</div>

                            <div class="text-xl font-display font-bold text-orange-400 mt-1">${avg3m}</div>

                            <div class="text-[11px] text-slate-500">${share3}% dei punti segnati</div>

                        </div>

                        <div class="bg-slate-950/60 p-3.5 rounded-lg border border-slate-800/80 text-center">

                            <div class="text-xs text-slate-400 uppercase">Tiri Liberi (%)</div>

                            <div class="text-xl font-display font-bold text-emerald-400 mt-1">${ftPct}</div>

                            <div class="text-[11px] text-slate-500">${totFtm}/${totFta} (${shareFt}% dei punti)</div>

                        </div>

                        <div class="bg-slate-950/60 p-3.5 rounded-lg border border-slate-800/80 text-center">

                            <div class="text-xs text-slate-400 uppercase">Differenziale Punti</div>

                            <div class="text-xl font-display font-bold ${(ptsFor - ptsAgainst) >= 0 ? 'text-emerald-400' : 'text-rose-400'} mt-1">

                                ${(ptsFor - ptsAgainst) >= 0 ? '+' : ''}${((ptsFor - ptsAgainst) / gp).toFixed(1)}

                            </div>

                            <div class="text-[11px] text-slate-500">Media scarto per partita</div>

                        </div>

                    </div>

                </div>



                <!-- ANALISI QUINTETTI (NUOVA SEZIONE) -->

                <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">

                    <!-- Quintetto Base Tipo -->

                    <div class="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg">

                        <div class="flex justify-between items-start mb-4 pb-3 border-b border-slate-800">

                            <div>

                                <h3 class="font-display font-bold uppercase text-white flex items-center text-lg">

                                    <i class="fas fa-chess-knight text-sky-400 mr-2"></i> Quintetto Base Tipo

                                </h3>

                                <p class="text-xs text-slate-400">I 5 atleti partiti più spesso in quintetto base (5+)</p>

                            </div>

                            <span class="bg-sky-500/10 border border-sky-500/30 text-sky-400 text-xs font-semibold px-2.5 py-1 rounded-lg">

                                ${startingFiveCombinedPPG} PPG comb.

                            </span>

                        </div>

                        <div class="space-y-2">

                            ${startingFive.map((p, idx) => `

                                <div class="flex items-center justify-between bg-slate-950/60 px-3 py-2 rounded-lg border border-slate-800/80">

                                    <div class="flex items-center space-x-2.5">

                                        <span class="text-xs font-bold text-slate-500 w-4">${idx + 1}.</span>

                                        <span class="bg-slate-800 text-sky-300 font-mono text-xs px-2 py-0.5 rounded font-bold">#${p.num}</span>

                                        <span class="text-sm font-semibold text-white">${p.name}</span>

                                    </div>

                                    <div class="flex items-center space-x-3 text-xs">

                                        <span class="text-slate-400" title="Partenze in Quintetto Base"><strong class="text-sky-400">${p.gs}</strong>/${p.gp} in 5+</span>

                                        <span class="text-slate-400">${(p.min / p.gp).toFixed(1)} min</span>

                                        <span class="font-bold text-white w-14 text-right">${(p.pts / p.gp).toFixed(1)} PPG</span>

                                    </div>

                                </div>

                            `).join('')}

                        </div>

                    </div>



                    <!-- Quintetto Più Prolifico -->

                    <div class="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg">

                        <div class="flex justify-between items-start mb-4 pb-3 border-b border-slate-800">

                            <div>

                                <h3 class="font-display font-bold uppercase text-white flex items-center text-lg">

                                    <i class="fas fa-bolt text-orange-500 mr-2"></i> Quintetto Più Prolifico

                                </h3>

                                <p class="text-xs text-slate-400">I 5 migliori realizzatori della squadra per media punti</p>

                            </div>

                            <span class="bg-orange-500/10 border border-orange-500/30 text-orange-400 text-xs font-semibold px-2.5 py-1 rounded-lg">

                                ${prolificFiveCombinedPPG} PPG comb.

                            </span>

                        </div>

                        <div class="space-y-2">

                            ${prolificFive.map((p, idx) => `

                                <div class="flex items-center justify-between bg-slate-950/60 px-3 py-2 rounded-lg border border-slate-800/80">

                                    <div class="flex items-center space-x-2.5">

                                        <span class="text-xs font-bold text-slate-500 w-4">${idx + 1}.</span>

                                        <span class="bg-slate-800 text-orange-300 font-mono text-xs px-2 py-0.5 rounded font-bold">#${p.num}</span>

                                        <span class="text-sm font-semibold text-white">${p.name}</span>

                                    </div>

                                    <div class="flex items-center space-x-3 text-xs">

                                        <span class="text-slate-400">${(p.fg3m / p.gp).toFixed(1)} 3PT/G</span>

                                        <span class="text-slate-400">${(p.min / p.gp).toFixed(1)} min</span>

                                        <span class="font-bold text-orange-400 w-14 text-right">${(p.pts / p.gp).toFixed(1)} PPG</span>

                                    </div>

                                </div>

                            `).join('')}

                        </div>

                    </div>

                </div>



                <!-- Key Players Cards -->

                <div class="grid grid-cols-1 md:grid-cols-3 gap-4">

                    <div class="bg-slate-900 border border-slate-800 rounded-xl p-4">

                        <div class="text-xs text-orange-400 uppercase font-bold mb-2 flex items-center">

                            <i class="fas fa-crosshairs mr-1.5"></i> Terminale Offensivo N°1

                        </div>

                        ${byPPG[0] ? `

                            <div class="text-lg font-bold text-white">#${byPPG[0].num} ${byPPG[0].name}</div>

                            <div class="text-2xl font-display font-bold text-orange-400 mt-1">${(byPPG[0].pts / byPPG[0].gp).toFixed(1)} <span class="text-xs font-sans text-slate-400">PTS/G</span></div>

                            <p class="text-xs text-slate-400 mt-2">Minuti: ${(byPPG[0].min / byPPG[0].gp).toFixed(1)}/g • TL: ${calcPct(byPPG[0].ftm, byPPG[0].fta)}</p>

                        ` : '-'}

                    </div>



                    <div class="bg-slate-900 border border-slate-800 rounded-xl p-4">

                        <div class="text-xs text-sky-400 uppercase font-bold mb-2 flex items-center">

                            <i class="fas fa-bullseye mr-1.5"></i> Tiratore Perimetrale

                        </div>

                        ${by3PM[0] ? `

                            <div class="text-lg font-bold text-white">#${by3PM[0].num} ${by3PM[0].name}</div>

                            <div class="text-2xl font-display font-bold text-sky-400 mt-1">${(by3PM[0].fg3m / by3PM[0].gp).toFixed(1)} <span class="text-xs font-sans text-slate-400">Triple/G</span></div>

                            <p class="text-xs text-slate-400 mt-2">Totale triple segnate: ${by3PM[0].fg3m} in ${by3PM[0].gp} partite</p>

                        ` : '-'}

                    </div>



                    <div class="bg-slate-900 border border-slate-800 rounded-xl p-4">

                        <div class="text-xs text-rose-400 uppercase font-bold mb-2 flex items-center">

                            <i class="fas fa-exclamation-triangle mr-1.5"></i> Giocatore Più Falloso

                        </div>

                        ${byFouls[0] ? `

                            <div class="text-lg font-bold text-white">#${byFouls[0].num} ${byFouls[0].name}</div>

                            <div class="text-2xl font-display font-bold text-rose-400 mt-1">${(byFouls[0].pf / byFouls[0].gp).toFixed(1)} <span class="text-xs font-sans text-slate-400">Falli/G</span></div>

                            <p class="text-xs text-slate-400 mt-2">Attaccabile in 1c1 per provocare falli (${byFouls[0].pf} tot)</p>

                        ` : '-'}

                    </div>

                </div>



                <!-- Full Roster Stats Table (SOLO COLONNE DISPONIBILI E DERIVATE) -->

                <div class="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-lg">

                    <div class="p-4 border-b border-slate-800 flex justify-between items-center">

                        <h3 class="font-display font-bold uppercase text-white">Statistiche Giocatori (Medie e Totali)</h3>

                        <span class="text-xs text-slate-400">Ordinati per PPG</span>

                    </div>

                    <div class="overflow-x-auto">

                        <table class="w-full text-left border-collapse text-xs sm:text-sm">

                            <thead>

                                <tr class="bg-slate-950 text-slate-400 border-b border-slate-800 uppercase text-[11px]">

                                    <th class="py-3 px-3">N°</th>

                                    <th class="py-3 px-3">Giocatore</th>

                                    <th class="py-3 px-2 text-center" title="Partite Giocate">PG</th>

                                    <th class="py-3 px-2 text-center" title="Partenze in Quintetto Base">5+</th>

                                    <th class="py-3 px-2 text-center" title="Minuti Medi">MIN/G</th>

                                    <th class="py-3 px-2 text-center text-orange-400 font-bold" title="Punti Medi a Partita">PPG</th>

                                    <th class="py-3 px-2 text-center" title="Punti Totali">PTS</th>

                                    <th class="py-3 px-2 text-center" title="Tiri da 2 Realizzati (Tot / Media)">2PT R</th>

                                    <th class="py-3 px-2 text-center" title="Tiri da 3 Realizzati (Tot / Media)">3PT R</th>

                                    <th class="py-3 px-2 text-center" title="Tiri Liberi Realizzati/Tentati">TL (R/T)</th>

                                    <th class="py-3 px-2 text-center" title="Percentuale Tiri Liberi">TL%</th>

                                    <th class="py-3 px-2 text-center" title="Falli Medi a Partita">FALLI/G</th>

                                </tr>

                            </thead>

                            <tbody class="divide-y divide-slate-800/60">

                                ${rosterSorted.map(p => `

                                    <tr class="hover:bg-slate-800/40">

                                        <td class="py-2.5 px-3 font-mono font-bold text-slate-300">${p.num}</td>

                                        <td class="py-2.5 px-3 font-semibold text-white">${p.name}</td>

                                        <td class="py-2.5 px-2 text-center text-slate-400">${p.gp}</td>

                                        <td class="py-2.5 px-2 text-center text-sky-400">${p.gs}</td>

                                        <td class="py-2.5 px-2 text-center text-slate-300">${(p.min / p.gp).toFixed(1)}</td>

                                        <td class="py-2.5 px-2 text-center font-bold text-orange-400 bg-slate-800/20">${(p.pts / p.gp).toFixed(1)}</td>

                                        <td class="py-2.5 px-2 text-center text-slate-300">${p.pts}</td>

                                        <td class="py-2.5 px-2 text-center text-slate-300">${p.fg2m} <span class="text-[11px] text-slate-500">(${(p.fg2m / p.gp).toFixed(1)})</span></td>

                                        <td class="py-2.5 px-2 text-center text-slate-300">${p.fg3m} <span class="text-[11px] text-slate-500">(${(p.fg3m / p.gp).toFixed(1)})</span></td>

                                        <td class="py-2.5 px-2 text-center text-slate-300">${p.ftm}/${p.fta}</td>

                                        <td class="py-2.5 px-2 text-center text-emerald-400">${calcPct(p.ftm, p.fta)}</td>

                                        <td class="py-2.5 px-2 text-center text-rose-400">${(p.pf / p.gp).toFixed(1)}</td>

                                    </tr>

                                `).join('')}

                            </tbody>

                        </table>

                    </div>

                </div>

            `;

        }



        function renderTeams() {

            const grid = document.getElementById('teams-grid');

            const allPlayers = computeAllPlayerStats();



            grid.innerHTML = appData.teams.map(t => {

                const rosterCount = allPlayers.filter(p => p.teamId === t.id).length;

                const matchesCount = appData.matches.filter(m => m.homeTeamId === t.id || m.awayTeamId === t.id).length;



                return `

                    <div class="bg-slate-900 border border-slate-800 rounded-xl p-5 flex flex-col justify-between shadow-lg">

                        <div class="flex items-start justify-between">

                            <div class="flex items-center space-x-3">

                                <div class="w-10 h-10 rounded-lg flex items-center justify-center font-display font-bold text-slate-950 text-lg shadow" style="background:${t.color}">

                                    ${t.name.substring(0, 2).toUpperCase()}

                                </div>

                                <div>

                                    <h3 class="font-bold text-white text-base">${t.name}</h3>

                                    <p class="text-xs text-slate-400"><i class="fas fa-map-marker-alt mr-1 text-slate-500"></i> ${t.city}</p>

                                </div>

                            </div>

                        </div>

                        <div class="mt-4 pt-3 border-t border-slate-800 flex justify-between items-center text-xs text-slate-400">

                            <span>${matchesCount} partite • ${rosterCount} giocatori censiti</span>

                            <button onclick="goToTeamScouting('${t.id}')" class="text-orange-400 hover:text-orange-300 font-semibold">

                                Apri Scouting →

                            </button>

                        </div>

                    </div>

                `;

            }).join('');

        }



        // ==========================================

        // 8. BOXSCORE VIEWER & FORM EDITOR

        // ==========================================

        function openBoxscoreModal(matchId) {

            const m = appData.matches.find(x => x.id === matchId);

            if (!m) return;



            const h = getTeam(m.homeTeamId);

            const a = getTeam(m.awayTeamId);



            document.getElementById('bs-date-round').innerText = `Giornata ${m.round} • ${m.date}`;

            document.getElementById('bs-title').innerHTML = `

                <span class="text-orange-400">${h.name}</span> ${m.homeScore} - ${m.awayScore} <span class="text-sky-400">${a.name}</span>

            `;



            const editBtn = document.getElementById('bs-edit-btn');

            editBtn.onclick = () => {

                closeModal('boxscoreModal');

                openEditMatchModal(matchId);

            };



            // Tabellino completo con SOLO le colonne disponibili

            const renderTeamTable = (team, stats, accentClass) => {

                const sortedStats = [...(stats || [])].sort((x, y) => {

                    if (x.starter !== y.starter) return x.starter ? -1 : 1;

                    return compareJerseyNumbers(x.num, y.num);

                });



                const rows = sortedStats.map(p => `

                    <tr class="hover:bg-slate-800/40 ${p.starter ? 'bg-slate-800/20' : ''}">

                        <td class="py-2 px-2.5 font-mono text-slate-400">${normalizeJerseyNum(p.num)}</td>

                        <td class="py-2 px-2.5 font-semibold text-white">

                            ${p.name} ${p.starter ? '<span class="text-[10px] bg-slate-700 text-slate-300 px-1 rounded ml-1" title="Quintetto Base">5+</span>' : ''}

                        </td>

                        <td class="py-2 px-2 text-center text-slate-400">${p.min}</td>

                        <td class="py-2 px-2 text-center font-bold ${accentClass}">${p.pts}</td>

                        <td class="py-2 px-2 text-center text-slate-300">${p.fg2m}</td>

                        <td class="py-2 px-2 text-center text-slate-300">${p.fg3m}</td>

                        <td class="py-2 px-2 text-center text-slate-300">${p.ftm}/${p.fta}</td>

                        <td class="py-2 px-2 text-center text-emerald-400">${calcPct(p.ftm, p.fta)}</td>

                        <td class="py-2 px-2 text-center text-rose-400">${p.pf}</td>

                    </tr>

                `).join('');



                return `

                    <div class="border border-slate-800 rounded-xl overflow-hidden">

                        <div class="bg-slate-800/70 px-4 py-2.5 font-display font-bold uppercase ${accentClass}">

                            ${team.name}

                        </div>

                        <div class="overflow-x-auto">

                            <table class="w-full text-left border-collapse text-xs">

                                <thead>

                                    <tr class="bg-slate-950 text-slate-400 border-b border-slate-800">

                                        <th class="py-2 px-2.5">N°</th>

                                        <th class="py-2 px-2.5">Giocatore</th>

                                        <th class="py-2 px-2 text-center">MIN</th>

                                        <th class="py-2 px-2 text-center">PTS</th>

                                        <th class="py-2 px-2 text-center">2PT R</th>

                                        <th class="py-2 px-2 text-center">3PT R</th>

                                        <th class="py-2 px-2 text-center">TL (R/T)</th>

                                        <th class="py-2 px-2 text-center">TL%</th>

                                        <th class="py-2 px-2 text-center">FALLI</th>

                                    </tr>

                                </thead>

                                <tbody class="divide-y divide-slate-800/60">

                                    ${rows || '<tr><td colspan="9" class="p-4 text-center text-slate-500">Nessun dato giocatore inserito.</td></tr>'}

                                </tbody>

                            </table>

                        </div>

                    </div>

                `;

            };



            document.getElementById('bs-body').innerHTML = `

                ${m.notes ? `<div class="bg-slate-800/50 border-l-4 border-orange-500 p-3 rounded text-sm text-slate-300"><strong>Note Scouting:</strong> ${m.notes}</div>` : ''}

                ${renderTeamTable(h, m.homeStats, 'text-orange-400')}

                ${renderTeamTable(a, m.awayStats, 'text-sky-400')}

            `;



            openModal('boxscoreModal');

        }



        function populateMatchTeamSelects() {

            const hSel = document.getElementById('form-home-team');

            const aSel = document.getElementById('form-away-team');

            const opts = appData.teams.map(t => `<option value="${t.id}">${t.name}</option>`).join('');

            hSel.innerHTML = opts;

            aSel.innerHTML = opts;

            if (appData.teams.length > 1) aSel.selectedIndex = 1;

        }



        function updateFormTeamNames() {

            const hId = document.getElementById('form-home-team').value;

            const aId = document.getElementById('form-away-team').value;

            const hName = getTeam(hId).name;

            const aName = getTeam(aId).name;

            document.getElementById('label-home-name').innerText = hName;

            document.getElementById('label-away-name').innerText = aName;

            document.getElementById('box-home-title').innerText = hName;

            document.getElementById('box-away-title').innerText = aName;



            populateRosterQuickSelect('home', hId);

            populateRosterQuickSelect('away', aId);

        }



        // Popola il menu a tendina rapido con i giocatori conosciuti della squadra selezionata

        function populateRosterQuickSelect(side, teamId) {

            const selectEl = document.getElementById(`quick-select-${side}`);

            if (!selectEl) return;

            const knownPlayers = getKnownRosterForTeam(teamId);



            if (knownPlayers.length === 0) {

                selectEl.innerHTML = `<option value="">Nessun giocatore in storico</option>`;

                return;

            }



            let html = `<option value="">+ Seleziona da Roster (${knownPlayers.length})...</option>`;

            knownPlayers.forEach(p => {

                // Codifica JSON sicura per preservare esattamente il numero "0" o "00"

                const val = encodeURIComponent(JSON.stringify({ num: p.num, name: p.name }));

                html += `<option value="${val}">#${p.num} - ${p.name}</option>`;

            });

            selectEl.innerHTML = html;

        }



        // Aggiunge al tabellino il singolo giocatore selezionato dal menu rapido

        function addSelectedRosterPlayer(side) {

            const selectEl = document.getElementById(`quick-select-${side}`);

            if (!selectEl || !selectEl.value) return;



            try {

                const playerInfo = JSON.parse(decodeURIComponent(selectEl.value));

                if (!isPlayerAlreadyInFormTable(side, playerInfo.num, playerInfo.name)) {

                    addPlayerRow(side, {

                        num: playerInfo.num,

                        name: playerInfo.name,

                        starter: false,

                        min: 0,

                        pts: 0,

                        fg2m: 0,

                        fg3m: 0,

                        ftm: 0,

                        fta: 0,

                        pf: 0

                    });

                } else {

                    alert(`Il giocatore #${playerInfo.num} ${playerInfo.name} è già presente nel tabellino.`);

                }

            } catch (e) {

                console.error("Errore selezione giocatore:", e);

            }



            selectEl.value = "";

        }



        // Importa in un solo clic tutti i giocatori conosciuti del roster della squadra nel tabellino

        function importAllRosterPlayers(side) {

            const teamId = document.getElementById(`form-${side}-team`).value;

            const knownPlayers = getKnownRosterForTeam(teamId);



            if (knownPlayers.length === 0) {

                alert("Non ci sono ancora giocatori registrati per questa squadra nelle partite precedenti.");

                return;

            }



            let addedCount = 0;

            knownPlayers.forEach(p => {

                if (!isPlayerAlreadyInFormTable(side, p.num, p.name)) {

                    addPlayerRow(side, {

                        num: p.num,

                        name: p.name,

                        starter: false,

                        min: 0,

                        pts: 0,

                        fg2m: 0,

                        fg3m: 0,

                        ftm: 0,

                        fta: 0,

                        pf: 0

                    });

                    addedCount++;

                }

            });



            if (addedCount === 0) {

                alert("Tutti i giocatori del roster sono già presenti nel tabellino.");

            }

        }



        // Controlla se un giocatore con lo stesso numero (distinguendo 0 da 00) e nome è già nella tabella

        function isPlayerAlreadyInFormTable(side, num, name) {

            const tbody = document.getElementById(`${side}-players-tbody`);

            const normNum = normalizeJerseyNum(num);

            const normName = name.trim().toLowerCase();



            for (const tr of tbody.querySelectorAll('tr')) {

                const rowNum = normalizeJerseyNum(tr.querySelector('.p-num').value);

                const rowName = tr.querySelector('.p-name').value.trim().toLowerCase();

                if (rowNum === normNum && rowName === normName) {

                    return true;

                }

            }

            return false;

        }



        function addPlayerRow(side, data = {}) {

            const tbody = document.getElementById(`${side}-players-tbody`);

            const tr = document.createElement('tr');

            tr.className = 'hover:bg-slate-800/30';

            const displayNum = data.num !== undefined ? normalizeJerseyNum(data.num) : '';



            tr.innerHTML = `

                <td class="p-1.5"><input type="text" maxlength="3" placeholder="0/00" value="${displayNum}" class="p-num w-full bg-slate-950 border border-slate-700 rounded px-1.5 py-1 text-white text-center font-mono"></td>

                <td class="p-1.5"><input type="text" required placeholder="Cognome N." value="${data.name || ''}" class="p-name w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-white"></td>

                <td class="p-1.5 text-center"><input type="checkbox" ${data.starter ? 'checked' : ''} class="p-starter accent-orange-500 w-4 h-4"></td>

                <td class="p-1.5"><input type="number" min="0" max="60" value="${data.min || 0}" class="p-min w-full bg-slate-950 border border-slate-700 rounded px-1 py-1 text-center text-white"></td>

                <td class="p-1.5"><input type="number" min="0" value="${data.pts || 0}" class="p-pts w-full bg-slate-950 border border-slate-700 rounded px-1 py-1 text-center font-bold text-orange-400"></td>

                <td class="p-1.5"><input type="number" min="0" value="${data.fg2m || 0}" onchange="recalcRowPoints(this)" class="p-fg2m w-full bg-slate-950 border border-slate-700 rounded px-1 py-1 text-center text-white"></td>

                <td class="p-1.5"><input type="number" min="0" value="${data.fg3m || 0}" onchange="recalcRowPoints(this)" class="p-fg3m w-full bg-slate-950 border border-slate-700 rounded px-1 py-1 text-center text-white"></td>

                <td class="p-1.5 flex items-center space-x-1">

                    <input type="number" min="0" value="${data.ftm || 0}" onchange="recalcRowPoints(this)" class="p-ftm w-1/2 bg-slate-950 border border-slate-700 rounded px-1 py-1 text-center text-white" title="TL Realizzati">

                    <span class="text-slate-500">/</span>

                    <input type="number" min="0" value="${data.fta || 0}" class="p-fta w-1/2 bg-slate-950 border border-slate-700 rounded px-1 py-1 text-center text-white" title="TL Tentati">

                </td>

                <td class="p-1.5"><input type="number" min="0" max="5" value="${data.pf || 0}" class="p-pf w-full bg-slate-950 border border-slate-700 rounded px-1 py-1 text-center text-rose-400"></td>

                <td class="p-1.5 text-center">

                    <button type="button" onclick="this.closest('tr').remove()" class="text-slate-500 hover:text-rose-400"><i class="fas fa-times"></i></button>

                </td>

            `;

            tbody.appendChild(tr);

        }



        // Aggiorna automaticamente i punti del giocatore quando vengono modificati 2PT R, 3PT R o TL R

        function recalcRowPoints(inputEl) {

            const tr = inputEl.closest('tr');

            if (!tr) return;

            const fg2m = Number(tr.querySelector('.p-fg2m').value || 0);

            const fg3m = Number(tr.querySelector('.p-fg3m').value || 0);

            const ftm = Number(tr.querySelector('.p-ftm').value || 0);

            tr.querySelector('.p-pts').value = (fg2m * 2) + (fg3m * 3) + ftm;

        }



        function openNewMatchModal() {

            document.getElementById('match-form-title').innerText = 'Inserisci Nuovo Tabellino';

            document.getElementById('edit-match-id').value = '';

            document.getElementById('matchForm').reset();

            document.getElementById('form-date').valueAsDate = new Date();

            populateMatchTeamSelects();

            updateFormTeamNames();



            document.getElementById('home-players-tbody').innerHTML = '';

            document.getElementById('away-players-tbody').innerHTML = '';



            // Aggiungi 5 righe vuote per lato come base

            for (let i = 0; i < 5; i++) {

                addPlayerRow('home', { starter: true });

                addPlayerRow('away', { starter: true });

            }



            openModal('matchFormModal');

        }



        function openEditMatchModal(matchId) {

            const m = appData.matches.find(x => x.id === matchId);

            if (!m) return;



            document.getElementById('match-form-title').innerText = 'Modifica Tabellino Partita';

            document.getElementById('edit-match-id').value = m.id;

            populateMatchTeamSelects();



            document.getElementById('form-round').value = m.round;

            document.getElementById('form-date').value = m.date;

            document.getElementById('form-home-team').value = m.homeTeamId;

            document.getElementById('form-away-team').value = m.awayTeamId;

            document.getElementById('form-home-score').value = m.homeScore;

            document.getElementById('form-away-score').value = m.awayScore;

            document.getElementById('form-notes').value = m.notes || '';



            updateFormTeamNames();



            document.getElementById('home-players-tbody').innerHTML = '';

            document.getElementById('away-players-tbody').innerHTML = '';



            (m.homeStats || []).forEach(p => addPlayerRow('home', p));

            (m.awayStats || []).forEach(p => addPlayerRow('away', p));



            openModal('matchFormModal');

        }



        function extractStatsFromTable(tbodyId) {

            const rows = document.querySelectorAll(`#${tbodyId} tr`);

            const stats = [];

            rows.forEach(tr => {

                const name = tr.querySelector('.p-name').value.trim();

                if (!name) return;

                // Preserva esattamente "0" o "00" come stringa

                const rawNum = normalizeJerseyNum(tr.querySelector('.p-num').value);

                stats.push({

                    num: rawNum === '' ? '0' : rawNum,

                    name: name,

                    starter: tr.querySelector('.p-starter').checked,

                    min: Number(tr.querySelector('.p-min').value || 0),

                    pts: Number(tr.querySelector('.p-pts').value || 0),

                    fg2m: Number(tr.querySelector('.p-fg2m').value || 0),

                    fg3m: Number(tr.querySelector('.p-fg3m').value || 0),

                    ftm: Number(tr.querySelector('.p-ftm').value || 0),

                    fta: Number(tr.querySelector('.p-fta').value || 0),

                    pf: Number(tr.querySelector('.p-pf').value || 0)

                });

            });

            return stats;

        }



        function autoCalculateScores() {

            const homeStats = extractStatsFromTable('home-players-tbody');

            const awayStats = extractStatsFromTable('away-players-tbody');

            const hSum = homeStats.reduce((acc, p) => acc + p.pts, 0);

            const aSum = awayStats.reduce((acc, p) => acc + p.pts, 0);

            document.getElementById('form-home-score').value = hSum;

            document.getElementById('form-away-score').value = aSum;

        }



        function saveMatch(e) {

            e.preventDefault();

            const homeTeamId = document.getElementById('form-home-team').value;

            const awayTeamId = document.getElementById('form-away-team').value;



            if (homeTeamId === awayTeamId) {

                alert("La squadra di casa e la squadra ospite devono essere diverse!");

                return;

            }



            const editId = document.getElementById('edit-match-id').value;

            const matchObj = {

                id: editId || 'm_' + Date.now(),

                round: Number(document.getElementById('form-round').value),

                date: document.getElementById('form-date').value,

                homeTeamId: homeTeamId,

                awayTeamId: awayTeamId,

                homeScore: Number(document.getElementById('form-home-score').value),

                awayScore: Number(document.getElementById('form-away-score').value),

                notes: document.getElementById('form-notes').value.trim(),

                homeStats: extractStatsFromTable('home-players-tbody'),

                awayStats: extractStatsFromTable('away-players-tbody')

            };



            if (editId) {

                const idx = appData.matches.findIndex(m => m.id === editId);

                if (idx !== -1) appData.matches[idx] = matchObj;

            } else {

                appData.matches.push(matchObj);

            }



            saveData();

            closeModal('matchFormModal');

        }



        function deleteMatch(matchId) {

            if (confirm("Vuoi davvero eliminare questa partita e il relativo tabellino?")) {

                appData.matches = appData.matches.filter(m => m.id !== matchId);

                saveData();

            }

        }



        // ==========================================

        // 9. TEAM MANAGEMENT & BACKUP

        // ==========================================

        function openAddTeamModal() {

            document.getElementById('new-team-name').value = '';

            document.getElementById('new-team-city').value = '';

            openModal('addTeamModal');

        }



        function saveNewTeam(e) {

            e.preventDefault();

            const name = document.getElementById('new-team-name').value.trim();

            const city = document.getElementById('new-team-city').value.trim();

            const color = document.getElementById('new-team-color').value;



            if (!name) return;



            appData.teams.push({

                id: 't_' + Date.now(),

                name,

                city,

                color

            });



            saveData();

            closeModal('addTeamModal');

        }



        function exportData() {

            const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(appData, null, 2));

            const dlAnchor = document.createElement('a');

            dlAnchor.setAttribute("href", dataStr);

            dlAnchor.setAttribute("download", `serie_c_puglia_backup_${new Date().toISOString().slice(0, 10)}.json`);

            document.body.appendChild(dlAnchor);

            dlAnchor.click();

            dlAnchor.remove();

        }



        function importData(event) {

            const file = event.target.files[0];

            if (!file) return;



            const reader = new FileReader();

            reader.onload = function(e) {

                try {

                    const imported = JSON.parse(e.target.result);

                    if (imported.teams && imported.matches) {

                        imported.matches.forEach(m => {

                            (m.homeStats || []).forEach(p => { p.num = normalizeJerseyNum(p.num); });

                            (m.awayStats || []).forEach(p => { p.num = normalizeJerseyNum(p.num); });

                        });

                        appData = imported;

                        saveData();

                        closeModal('dataModal');

                        alert("Dati importati con successo!");

                    } else {

                        alert("File JSON non valido.");

                    }

                } catch (err) {

                    alert("Errore durante la lettura del file.");

                }

            };

            reader.readAsText(file);

        }



        // ==========================================

        // 10. INITIALIZATION

        // ==========================================

        window.addEventListener('DOMContentLoaded', () => {

            refreshAllViews();

        });

    </script>

</body>

</html>

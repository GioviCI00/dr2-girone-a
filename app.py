<!DOCTYPE html>

<html lang="it">

<head>

    <meta charset="UTF-8">

    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>Serie B Interregionale - Conference Sud (Stats & Scouting)</title>

    <!-- Tailwind CSS -->

    <script src="https://cdn.tailwindcss.com"></script>

    <!-- Lucide Icons -->

    <script src="https://unpkg.com/lucide@latest"></script>

    <style>

        /* Stili Custom per scrollbar e transizioni */

        ::-webkit-scrollbar {

            width: 8px;

            height: 8px;

        }

        ::-webkit-scrollbar-track {

            background: #f1f5f9;

        }

        ::-webkit-scrollbar-thumb {

            background: #cbd5e1;

            border-radius: 4px;

        }

        ::-webkit-scrollbar-thumb:hover {

            background: #94a3b8;

        }

        .fade-in {

            animation: fadeIn 0.25s ease-in-out;

        }

        @keyframes fadeIn {

            from { opacity: 0; transform: translateY(4px); }

            to { opacity: 1; transform: translateY(0); }

        }

        .tab-active {

            border-bottom: 3px solid #ea580c;

            color: #ea580c;

            font-weight: 700;

        }

    </style>

</head>

<body class="bg-slate-50 text-slate-800 font-sans min-h-screen flex flex-col">



    <!-- NAVBAR SUPERIORE -->

    <header class="bg-slate-900 text-white shadow-lg sticky top-0 z-40">

        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">

            <div class="flex flex-col md:flex-row md:items-center md:justify-between py-3 gap-3">

                <!-- Logo & Titolo -->

                <div class="flex items-center justify-between">

                    <div class="flex items-center space-x-3 cursor-pointer" onclick="app.navigate('dashboard')">

                        <div class="bg-orange-600 p-2 rounded-lg shadow-inner">

                            <i data-lucide="trophy" class="w-6 h-6 text-white"></i>

                        </div>

                        <div>

                            <h1 class="font-bold text-lg sm:text-xl tracking-tight leading-none text-white">

                                SERIE B <span class="text-orange-500">INTERREGIONALE</span>

                            </h1>

                            <p class="text-xs text-slate-400 font-medium tracking-wider uppercase mt-0.5">

                                Conference Sud • Stats & Scouting Hub

                            </p>

                        </div>

                    </div>

                    <!-- Pulsante Reset Dati / Backup Mobile -->

                    <div class="flex md:hidden items-center space-x-2">

                        <button onclick="app.openImportModal()" title="Importa Dati" class="p-2 bg-slate-800 hover:bg-slate-700 rounded-lg text-slate-300">

                            <i data-lucide="upload" class="w-4 h-4"></i>

                        </button>

                        <button onclick="app.exportData()" title="Esporta Backup" class="p-2 bg-slate-800 hover:bg-slate-700 rounded-lg text-slate-300">

                            <i data-lucide="download" class="w-4 h-4"></i>

                        </button>

                        <button onclick="app.resetData()" title="Ripristina Dati Iniziali" class="p-2 bg-slate-800 hover:bg-red-900/50 text-red-400 rounded-lg">

                            <i data-lucide="rotate-ccw" class="w-4 h-4"></i>

                        </button>

                    </div>

                </div>



                <!-- Navigazione Principale -->

                <nav class="flex items-center space-x-1 sm:space-x-2 overflow-x-auto pb-1 md:pb-0">

                    <button onclick="app.navigate('dashboard')" id="nav-dashboard" class="nav-btn px-3 py-2 rounded-md text-sm font-medium bg-orange-600 text-white flex items-center space-x-1.5 whitespace-nowrap transition">

                        <i data-lucide="layout-dashboard" class="w-4 h-4"></i>

                        <span>Dashboard</span>

                    </button>

                    <button onclick="app.navigate('teams')" id="nav-teams" class="nav-btn px-3 py-2 rounded-md text-sm font-medium text-slate-300 hover:bg-slate-800 hover:text-white flex items-center space-x-1.5 whitespace-nowrap transition">

                        <i data-lucide="shield" class="w-4 h-4"></i>

                        <span>Squadre</span>

                    </button>

                    <button onclick="app.navigate('calendar')" id="nav-calendar" class="nav-btn px-3 py-2 rounded-md text-sm font-medium text-slate-300 hover:bg-slate-800 hover:text-white flex items-center space-x-1.5 whitespace-nowrap transition">

                        <i data-lucide="calendar" class="w-4 h-4"></i>

                        <span>Calendario & Tabellini</span>

                    </button>

                    <button onclick="app.navigate('scouting')" id="nav-scouting" class="nav-btn px-3 py-2 rounded-md text-sm font-medium text-slate-300 hover:bg-slate-800 hover:text-white flex items-center space-x-1.5 whitespace-nowrap transition">

                        <i data-lucide="crosshair" class="w-4 h-4"></i>

                        <span>Scouting & Confronto</span>

                    </button>

                </nav>



                <!-- Azioni Backup Desktop -->

                <div class="hidden md:flex items-center space-x-2 border-l border-slate-700 pl-3">

                    <button onclick="app.openImportModal()" title="Importa JSON" class="p-2 bg-slate-800 hover:bg-slate-700 rounded-lg text-slate-300 transition flex items-center gap-1.5 text-xs">

                        <i data-lucide="upload" class="w-3.5 h-3.5"></i>

                        <span>Importa</span>

                    </button>

                    <button onclick="app.exportData()" title="Esporta Backup JSON" class="p-2 bg-slate-800 hover:bg-slate-700 rounded-lg text-slate-300 transition flex items-center gap-1.5 text-xs">

                        <i data-lucide="download" class="w-3.5 h-3.5"></i>

                        <span>Backup</span>

                    </button>

                    <button onclick="app.resetData()" title="Ripristina dati di fabbrica" class="p-2 bg-slate-800 hover:bg-red-900/60 text-red-400 rounded-lg transition">

                        <i data-lucide="rotate-ccw" class="w-3.5 h-3.5"></i>

                    </button>

                </div>

            </div>

        </div>

    </header>



    <!-- CONTENUTO PRINCIPALE -->

    <main id="app-content" class="flex-grow max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">

        <!-- Le viste verranno iniettate dinamicamente qui -->

    </main>



    <!-- FOOTER -->

    <footer class="bg-slate-900 text-slate-400 py-4 border-t border-slate-800 text-xs mt-auto">

        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row justify-between items-center gap-2">

            <div>

                <span class="font-semibold text-slate-300">Serie B Interregionale - Conference Sud</span> • Piattaforma Analisi & Scouting

            </div>

            <div>

                Dati salvati automaticamente nel browser (LocalStorage) • Stagione 2025/2026

            </div>

        </div>

    </footer>



    <!-- MODALE: DETTAGLIO PARTITA / TABELLINO -->

    <div id="modal-match" class="fixed inset-0 bg-slate-900/75 backdrop-blur-sm z-50 hidden flex items-center justify-center p-2 sm:p-4 overflow-y-auto">

        <div class="bg-white rounded-xl shadow-2xl max-w-5xl w-full max-h-[92vh] flex flex-col overflow-hidden animate-fade-in">

            <!-- Header Modale -->

            <div class="bg-slate-900 text-white px-6 py-4 flex justify-between items-center shrink-0">

                <div class="flex items-center space-x-2">

                    <span id="modal-match-badge" class="bg-orange-600 text-white text-xs font-bold px-2.5 py-1 rounded uppercase">Giornata 1</span>

                    <span id="modal-match-date" class="text-slate-300 text-sm">Data</span>

                </div>

                <div class="flex items-center space-x-2">

                    <button id="btn-edit-match-mode" onclick="app.toggleEditMatchMode()" class="bg-slate-700 hover:bg-orange-600 text-white px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-1.5 transition">

                        <i data-lucide="edit-3" class="w-3.5 h-3.5"></i>

                        <span>Modifica Tabellino</span>

                    </button>

                    <button onclick="app.closeModal('modal-match')" class="text-slate-400 hover:text-white p-1">

                        <i data-lucide="x" class="w-6 h-6"></i>

                    </button>

                </div>

            </div>

            <!-- Body Modale -->

            <div id="modal-match-body" class="p-4 sm:p-6 overflow-y-auto flex-grow">

                <!-- Contenuto dinamico -->

            </div>

        </div>

    </div>



    <!-- MODALE: AGGIUNGI / MODIFICA PARTITA -->

    <div id="modal-match-form" class="fixed inset-0 bg-slate-900/75 backdrop-blur-sm z-50 hidden flex items-center justify-center p-2 sm:p-4 overflow-y-auto">

        <div class="bg-white rounded-xl shadow-2xl max-w-5xl w-full max-h-[92vh] flex flex-col overflow-hidden">

            <div class="bg-slate-900 text-white px-6 py-4 flex justify-between items-center shrink-0">

                <h3 id="form-match-title" class="font-bold text-lg flex items-center gap-2">

                    <i data-lucide="file-plus" class="w-5 h-5 text-orange-500"></i>

                    <span>Inserisci Nuova Partita e Tabellino</span>

                </h3>

                <button onclick="app.closeModal('modal-match-form')" class="text-slate-400 hover:text-white p-1">

                    <i data-lucide="x" class="w-6 h-6"></i>

                </button>

            </div>

            <div id="modal-match-form-body" class="p-4 sm:p-6 overflow-y-auto flex-grow">

                <!-- Form dinamico -->

            </div>

        </div>

    </div>



    <!-- MODALE: AGGIUNGI / MODIFICA GIOCATORE ROSTER -->

    <div id="modal-player-form" class="fixed inset-0 bg-slate-900/75 backdrop-blur-sm z-50 hidden flex items-center justify-center p-4">

        <div class="bg-white rounded-xl shadow-2xl max-w-md w-full overflow-hidden">

            <div class="bg-slate-900 text-white px-6 py-4 flex justify-between items-center">

                <h3 class="font-bold text-base flex items-center gap-2">

                    <i data-lucide="user-plus" class="w-4 h-4 text-orange-500"></i>

                    <span>Aggiungi Giocatore al Roster</span>

                </h3>

                <button onclick="app.closeModal('modal-player-form')" class="text-slate-400 hover:text-white">

                    <i data-lucide="x" class="w-5 h-5"></i>

                </button>

            </div>

            <form id="form-add-player" onsubmit="app.saveNewPlayer(event)" class="p-6 space-y-4">

                <input type="hidden" id="player-team-id">

                <div class="grid grid-cols-3 gap-4">

                    <div>

                        <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Numero *</label>

                        <input type="text" id="player-number" required placeholder="Es. 0, 00, 12" maxlength="3" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-orange-500 focus:border-orange-500 outline-none">

                    </div>

                    <div class="col-span-2">

                        <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Nome e Cognome *</label>

                        <input type="text" id="player-name" required placeholder="Es. Mario Rossi" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-orange-500 focus:border-orange-500 outline-none">

                    </div>

                </div>

                <div class="grid grid-cols-3 gap-4">

                    <div>

                        <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Ruolo</label>

                        <select id="player-role" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-orange-500 outline-none">

                            <option value="Playmaker">Playmaker</option>

                            <option value="Guardia">Guardia</option>

                            <option value="Ala">Ala</option>

                            <option value="Ala Grande">Ala Grande</option>

                            <option value="Centro">Centro</option>

                        </select>

                    </div>

                    <div>

                        <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Anno Nascita</label>

                        <input type="number" id="player-birth" value="2000" min="1980" max="2010" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-orange-500 outline-none">

                    </div>

                    <div>

                        <label class="block text-xs font-semibold text-slate-600 uppercase mb-1">Altezza (cm)</label>

                        <input type="number" id="player-height" value="195" min="160" max="225" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-orange-500 outline-none">

                    </div>

                </div>

                <div class="pt-2 flex justify-end space-x-2">

                    <button type="button" onclick="app.closeModal('modal-player-form')" class="px-4 py-2 text-sm text-slate-600 hover:bg-slate-100 rounded-lg">Annulla</button>

                    <button type="submit" class="px-4 py-2 text-sm bg-orange-600 hover:bg-orange-700 text-white font-medium rounded-lg shadow">Salva Giocatore</button>

                </div>

            </form>

        </div>

    </div>



    <!-- MODALE: IMPORTA DATI JSON -->

    <div id="modal-import" class="fixed inset-0 bg-slate-900/75 backdrop-blur-sm z-50 hidden flex items-center justify-center p-4">

        <div class="bg-white rounded-xl shadow-2xl max-w-lg w-full overflow-hidden">

            <div class="bg-slate-900 text-white px-6 py-4 flex justify-between items-center">

                <h3 class="font-bold text-base flex items-center gap-2">

                    <i data-lucide="upload" class="w-4 h-4 text-orange-500"></i>

                    <span>Importa Backup Dati (JSON)</span>

                </h3>

                <button onclick="app.closeModal('modal-import')" class="text-slate-400 hover:text-white">

                    <i data-lucide="x" class="w-5 h-5"></i>

                </button>

            </div>

            <div class="p-6 space-y-4">

                <p class="text-xs text-slate-600">Seleziona un file <code>.json</code> precedentemente esportato o incolla il contenuto JSON qui sotto per ripristinare tutte le partite, i tabellini e i roster.</p>

                <input type="file" id="import-file-input" accept=".json" onchange="app.handleFileUpload(event)" class="block w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-orange-50 file:text-orange-700 hover:file:bg-orange-100">

                <textarea id="import-json-text" rows="5" placeholder='{"teams": [...], "matches": [...]}' class="w-full border border-slate-300 rounded-lg p-2.5 text-xs font-mono focus:ring-2 focus:ring-orange-500 outline-none"></textarea>

                <div class="flex justify-end space-x-2">

                    <button onclick="app.closeModal('modal-import')" class="px-4 py-2 text-sm text-slate-600 hover:bg-slate-100 rounded-lg">Annulla</button>

                    <button onclick="app.processImport()" class="px-4 py-2 text-sm bg-orange-600 hover:bg-orange-700 text-white font-medium rounded-lg">Ripristina Dati</button>

                </div>

            </div>

        </div>

    </div>



    <!-- TOAST NOTIFICHE -->

    <div id="toast-container" class="fixed bottom-4 right-4 z-50 flex flex-col gap-2"></div>



    <!-- LOGICA APPLICATIVA JAVASCRIPT -->

    <script>

        // ==========================================

        // 1. DATABASE INIZIALE (SERIE B INTERREGIONALE - CONFERENCE SUD)

        // ==========================================

        const INITIAL_DATA = {

            season: "2025/2026",

            conference: "Conference Sud - Girone G / H",

            teams: [

                {

                    id: "corato",

                    name: "Basket Corato",

                    shortName: "COR",

                    city: "Corato (BA)",

                    arena: "PalaLosito",

                    coach: "Juan Manuel Gattone",

                    color: "#16a34a",

                    secondaryColor: "#0f172a",

                    roster: [

                        { id: "cor_1", number: "4", name: "Corral Diego", role: "Ala Grande", birth: 1995, height: 202 },

                        { id: "cor_2", number: "7", name: "Cabodevilla Joaquin", role: "Guardia", birth: 2001, height: 190 },

                        { id: "cor_3", number: "10", name: "Manisi Marco", role: "Playmaker", birth: 2003, height: 182 },

                        { id: "cor_4", number: "12", name: "Basile Francesco", role: "Ala", birth: 1999, height: 196 },

                        { id: "cor_5", number: "15", name: "Bavaro Andrea", role: "Centro", birth: 1998, height: 205 },

                        { id: "cor_6", number: "21", name: "Paoletti Luca", role: "Guardia", birth: 2004, height: 188 },

                        { id: "cor_7", number: "33", name: "Mulevicius Tadas", role: "Ala", birth: 1997, height: 199 }

                    ]

                },

                {

                    id: "canosa",

                    name: "Canusium Basket Canosa",

                    shortName: "CAN",

                    city: "Canosa di Puglia (BT)",

                    arena: "Palazzetto dello Sport",

                    coach: "Dimitri Patella",

                    color: "#dc2626",

                    secondaryColor: "#1e293b",

                    roster: [

                        { id: "can_1", number: "3", name: "Karavdic Amar", role: "Ala", birth: 1998, height: 200 },

                        { id: "can_2", number: "8", name: "Monacelli Matteo", role: "Playmaker", birth: 2002, height: 184 },

                        { id: "can_3", number: "11", name: "Jelic Milos", role: "Centro", birth: 1996, height: 206 },

                        { id: "can_4", number: "14", name: "Cerruti Lorenzo", role: "Guardia", birth: 2000, height: 191 },

                        { id: "can_5", number: "22", name: "D'Amico Gabriele", role: "Ala Grande", birth: 2001, height: 198 },

                        { id: "can_6", number: "24", name: "Sipovac Nikola", role: "Guardia", birth: 1999, height: 193 }

                    ]

                },

                {

                    id: "molfetta",

                    name: "Dai Optical Virtus Molfetta",

                    shortName: "MOL",

                    city: "Molfetta (BA)",

                    arena: "PalaPoli",

                    coach: "Gianluca Gallo",

                    color: "#2563eb",

                    secondaryColor: "#f8fafc",

                    roster: [

                        { id: "mol_1", number: "1", name: "Sirakov Georgi", role: "Guardia", birth: 1992, height: 187 },

                        { id: "mol_2", number: "5", name: "Bertoni Filippo", role: "Ala", birth: 2000, height: 196 },

                        { id: "mol_3", number: "9", name: "Filtness Samuel", role: "Centro", birth: 1997, height: 204 },

                        { id: "mol_4", number: "13", name: "Calisi Alessandro", role: "Playmaker", birth: 2001, height: 183 },

                        { id: "mol_5", number: "18", name: "Natalini Riccardo", role: "Ala Grande", birth: 1999, height: 200 },

                        { id: "mol_6", number: "25", name: "Guastamacchia Pietro", role: "Guardia", birth: 2004, height: 189 }

                    ]

                },

                {

                    id: "bisceglie",

                    name: "Lions Bisceglie",

                    shortName: "BIS",

                    city: "Bisceglie (BT)",

                    arena: "PalaDolmen",

                    coach: "Fabio Saputo",

                    color: "#ea580c",

                    secondaryColor: "#1e3a8a",

                    roster: [

                        { id: "bis_1", number: "2", name: "Rodriguez Juan", role: "Playmaker", birth: 1994, height: 181 },

                        { id: "bis_2", number: "6", name: "Dip Marcelo", role: "Centro", birth: 1988, height: 205 },

                        { id: "bis_3", number: "10", name: "El Agbani Yassine", role: "Guardia", birth: 2001, height: 191 },

                        { id: "bis_4", number: "16", name: "Colombo Simone", role: "Ala", birth: 1999, height: 197 },

                        { id: "bis_5", number: "20", name: "Amo Francesco", role: "Ala Grande", birth: 2002, height: 199 },

                        { id: "bis_6", number: "30", name: "Cavalieri Mattia", role: "Guardia", birth: 2005, height: 186 }

                    ]

                },

                {

                    id: "monopoli",

                    name: "Action Now! Monopoli",

                    shortName: "MON",

                    city: "Monopoli (BA)",

                    arena: "Tensostruttura Via Amleto Pesce",

                    coach: "Sergio Carolillo",

                    color: "#0284c7",

                    secondaryColor: "#0f172a",

                    roster: [

                        { id: "mon_1", number: "4", name: "Laquintana Tommaso", role: "Playmaker", birth: 1995, height: 188 },

                        { id: "mon_2", number: "7", name: "Vitale Stefano", role: "Guardia", birth: 1998, height: 192 },

                        { id: "mon_3", number: "12", name: "Pazin Djordje", role: "Ala", birth: 2001, height: 200 },

                        { id: "mon_4", number: "19", name: "Preira Abdou", role: "Centro", birth: 1999, height: 206 },

                        { id: "mon_5", number: "23", name: "Spatti Alessandro", role: "Ala Grande", birth: 1995, height: 202 }

                    ]

                },

                {

                    id: "brindisi",

                    name: "Dinamo Basket Brindisi",

                    shortName: "BRI",

                    city: "Brindisi (BR)",

                    arena: "PalaZumbo",

                    coach: "Antonio Cristofaro",

                    color: "#4f46e5",

                    secondaryColor: "#f59e0b",

                    roster: [

                        { id: "bri_1", number: "0", name: "Stankovic Lazar", role: "Ala", birth: 1999, height: 198 },

                        { id: "bri_2", number: "00", name: "Pulli Dario", role: "Playmaker", birth: 2001, height: 185 },

                        { id: "bri_3", number: "11", name: "Di Ianni Marco", role: "Guardia", birth: 2000, height: 190 },

                        { id: "bri_4", number: "15", name: "Calò Giovanni", role: "Centro", birth: 1997, height: 204 },

                        { id: "bri_5", number: "27", name: "Beltadze Nika", role: "Ala Grande", birth: 1998, height: 201 }

                    ]

                },

                {

                    id: "bari",

                    name: "Adria Pallacanestro Bari",

                    shortName: "BAR",

                    city: "Bari (BA)",

                    arena: "PalaBalestrazzi",

                    coach: "Roberto Miriello",

                    color: "#b91c1c",

                    secondaryColor: "#ffffff",

                    roster: [

                        { id: "bar_1", number: "3", name: "Callara Lorenzo", role: "Guardia", birth: 2000, height: 191 },

                        { id: "bar_2", number: "8", name: "Preite Federico", role: "Playmaker", birth: 2002, height: 184 },

                        { id: "bar_3", number: "14", name: "Lupetti Andrea", role: "Centro", birth: 1996, height: 205 },

                        { id: "bar_4", number: "21", name: "Peluso Matteo", role: "Ala", birth: 1999, height: 196 },

                        { id: "bar_5", number: "32", name: "Traore Moussa", role: "Ala Grande", birth: 2001, height: 202 }

                    ]

                },

                {

                    id: "taranto",

                    name: "CJ Basket Taranto",

                    shortName: "TAR",

                    city: "Taranto (TA)",

                    arena: "PalaMazzola",

                    coach: "Mario Cottignoli",

                    color: "#991b1b",

                    secondaryColor: "#1e3a8a",

                    roster: [

                        { id: "tar_1", number: "5", name: "Conte Gianluca", role: "Guardia", birth: 1998, height: 190 },

                        { id: "tar_2", number: "10", name: "Ragagnin Matteo", role: "Ala", birth: 2000, height: 197 },

                        { id: "tar_3", number: "15", name: "Kovachev Martin", role: "Centro", birth: 1997, height: 206 },

                        { id: "tar_4", number: "22", name: "Gigante Luca", role: "Playmaker", birth: 2003, height: 182 },

                        { id: "tar_5", number: "34", name: "Bitetti Davide", role: "Ala Grande", birth: 2001, height: 199 }

                    ]

                },

                {

                    id: "benevento",

                    name: "Miwa Energia Cestistica Benevento",

                    shortName: "BEN",

                    city: "Benevento (BN)",

                    arena: "PalaTedeschi",

                    coach: "Adolfo Parrillo",

                    color: "#d97706",

                    secondaryColor: "#0f172a",

                    roster: [

                        { id: "ben_1", number: "1", name: "Rianna Michele", role: "Playmaker", birth: 2001, height: 183 },

                        { id: "ben_2", number: "6", name: "Ordine Salvatore", role: "Guardia", birth: 1999, height: 191 },

                        { id: "ben_3", number: "12", name: "Ndour Papa", role: "Centro", birth: 1998, height: 207 },

                        { id: "ben_4", number: "17", name: "Murolo Antonio", role: "Ala", birth: 1996, height: 198 },

                        { id: "ben_5", number: "24", name: "Iommelli Carmine", role: "Ala Grande", birth: 2000, height: 200 }

                    ]

                },

                {

                    id: "avellino",

                    name: "Scandone Avellino",

                    shortName: "AVE",

                    city: "Avellino (AV)",

                    arena: "PalaDelMauro",

                    coach: "Sanfilippo",

                    color: "#15803d",

                    secondaryColor: "#ffffff",

                    roster: [

                        { id: "ave_1", number: "4", name: "Trapani Bianco", role: "Playmaker", birth: 1999, height: 185 },

                        { id: "ave_2", number: "9", name: "Sanchez Janko", role: "Guardia", birth: 1997, height: 193 },

                        { id: "ave_3", number: "14", name: "Soliani Fabio", role: "Ala", birth: 2000, height: 197 },

                        { id: "ave_4", number: "20", name: "Pichi Riccardo", role: "Ala Grande", birth: 1996, height: 201 },

                        { id: "ave_5", number: "28", name: "D'Offizi Matteo", role: "Centro", birth: 1998, height: 205 }

                    ]

                },

                {

                    id: "marigliano",

                    name: "Promobasket Marigliano",

                    shortName: "MAR",

                    city: "Marigliano (NA)",

                    arena: "PalaNapolitano",

                    coach: "Massaro",

                    color: "#0d9488",

                    secondaryColor: "#0f172a",

                    roster: [

                        { id: "mar_1", number: "2", name: "Longobardi Ciro", role: "Playmaker", birth: 2000, height: 182 },

                        { id: "mar_2", number: "7", name: "Spera Giuseppe", role: "Guardia", birth: 1998, height: 190 },

                        { id: "mar_3", number: "11", name: "Filipovic Luka", role: "Ala", birth: 1999, height: 198 },

                        { id: "mar_4", number: "18", name: "De Riggi Gennaro", role: "Centro", birth: 1997, height: 204 },

                        { id: "mar_5", number: "25", name: "Matrone Vincenzo", role: "Ala Grande", birth: 2001, height: 199 }

                    ]

                },

                {

                    id: "angri",

                    name: "Angri Pallacanestro",

                    shortName: "ANG",

                    city: "Angri (SA)",

                    arena: "PalaGalvani",

                    coach: "Chiavazzo",

                    color: "#7c3aed",

                    secondaryColor: "#facc15",

                    roster: [

                        { id: "ang_1", number: "5", name: "Izzo Antonio", role: "Playmaker", birth: 1997, height: 184 },

                        { id: "ang_2", number: "10", name: "Martinez Fernando", role: "Guardia", birth: 1996, height: 192 },

                        { id: "ang_3", number: "15", name: "Bonanni Riccardo", role: "Ala", birth: 2000, height: 197 },

                        { id: "ang_4", number: "21", name: "Granata Enrico", role: "Ala Grande", birth: 1999, height: 201 },

                        { id: "ang_5", number: "30", name: "Ruggiero Raffaele", role: "Centro", birth: 1998, height: 205 }

                    ]

                }

            ],

            matches: [

                // GIORNATA 1

                {

                    id: "m_101",

                    round: 1,

                    date: "2025-09-28",

                    time: "18:00",

                    homeTeamId: "corato",

                    awayTeamId: "molfetta",

                    homeScore: 78,

                    awayScore: 72,

                    quarters: { home: [20, 18, 22, 18], away: [16, 21, 15, 20] },

                    boxScore: {

                        home: [

                            { number: "4", name: "Corral Diego", starter: true, min: 32, pts: 21, fg2m: 6, fg2a: 10, fg3m: 1, fg3a: 3, ftm: 6, fta: 7, reb: 9, ast: 3, tov: 2, stl: 1, pf: 2 },

                            { number: "7", name: "Cabodevilla Joaquin", starter: true, min: 30, pts: 16, fg2m: 4, fg2a: 8, fg3m: 2, fg3a: 6, ftm: 2, fta: 2, reb: 4, ast: 5, tov: 3, stl: 2, pf: 3 },

                            { number: "10", name: "Manisi Marco", starter: true, min: 28, pts: 11, fg2m: 2, fg2a: 5, fg3m: 2, fg3a: 4, ftm: 1, fta: 2, reb: 2, ast: 6, tov: 1, stl: 2, pf: 2 },

                            { number: "12", name: "Basile Francesco", starter: true, min: 26, pts: 9, fg2m: 3, fg2a: 6, fg3m: 1, fg3a: 3, ftm: 0, fta: 0, reb: 5, ast: 1, tov: 1, stl: 0, pf: 4 },

                            { number: "15", name: "Bavaro Andrea", starter: true, min: 29, pts: 12, fg2m: 5, fg2a: 8, fg3m: 0, fg3a: 0, ftm: 2, fta: 4, reb: 8, ast: 1, tov: 2, stl: 1, pf: 3 },

                            { number: "21", name: "Paoletti Luca", starter: false, min: 15, pts: 5, fg2m: 1, fg2a: 3, fg3m: 1, fg3a: 2, ftm: 0, fta: 0, reb: 1, ast: 2, tov: 1, stl: 0, pf: 1 },

                            { number: "33", name: "Mulevicius Tadas", starter: false, min: 20, pts: 4, fg2m: 2, fg2a: 4, fg3m: 0, fg3a: 1, ftm: 0, fta: 0, reb: 4, ast: 0, tov: 1, stl: 1, pf: 2 }

                        ],

                        away: [

                            { number: "1", name: "Sirakov Georgi", starter: true, min: 34, pts: 24, fg2m: 3, fg2a: 7, fg3m: 5, fg3a: 11, ftm: 3, fta: 3, reb: 3, ast: 4, tov: 3, stl: 1, pf: 2 },

                            { number: "9", name: "Filtness Samuel", starter: true, min: 31, pts: 15, fg2m: 6, fg2a: 11, fg3m: 0, fg3a: 1, ftm: 3, fta: 5, reb: 11, ast: 1, tov: 2, stl: 0, pf: 4 },

                            { number: "5", name: "Bertoni Filippo", starter: true, min: 27, pts: 10, fg2m: 2, fg2a: 5, fg3m: 2, fg3a: 5, ftm: 0, fta: 0, reb: 4, ast: 2, tov: 2, stl: 1, pf: 3 },

                            { number: "13", name: "Calisi Alessandro", starter: true, min: 28, pts: 8, fg2m: 1, fg2a: 4, fg3m: 2, fg3a: 4, ftm: 0, fta: 0, reb: 2, ast: 5, tov: 2, stl: 2, pf: 3 },

                            { number: "18", name: "Natalini Riccardo", starter: true, min: 25, pts: 9, fg2m: 3, fg2a: 6, fg3m: 1, fg3a: 2, ftm: 0, fta: 2, reb: 6, ast: 1, tov: 1, stl: 0, pf: 3 },

                            { number: "25", name: "Guastamacchia Pietro", starter: false, min: 15, pts: 6, fg2m: 0, fg2a: 2, fg3m: 2, fg3a: 3, ftm: 0, fta: 0, reb: 1, ast: 1, tov: 1, stl: 1, pf: 1 }

                        ]

                    }

                },

                {

                    id: "m_102",

                    round: 1,

                    date: "2025-09-28",

                    time: "18:30",

                    homeTeamId: "bisceglie",

                    awayTeamId: "canosa",

                    homeScore: 84,

                    awayScore: 79,

                    quarters: { home: [22, 19, 24, 19], away: [20, 22, 17, 20] },

                    boxScore: {

                        home: [

                            { number: "2", name: "Rodriguez Juan", starter: true, min: 33, pts: 19, fg2m: 4, fg2a: 7, fg3m: 3, fg3a: 6, ftm: 2, fta: 2, reb: 3, ast: 8, tov: 2, stl: 3, pf: 2 },

                            { number: "6", name: "Dip Marcelo", starter: true, min: 30, pts: 18, fg2m: 7, fg2a: 10, fg3m: 0, fg3a: 0, ftm: 4, fta: 6, reb: 10, ast: 2, tov: 1, stl: 1, pf: 3 },

                            { number: "10", name: "El Agbani Yassine", starter: true, min: 29, pts: 17, fg2m: 5, fg2a: 9, fg3m: 2, fg3a: 5, ftm: 1, fta: 1, reb: 4, ast: 3, tov: 2, stl: 1, pf: 2 },

                            { number: "16", name: "Colombo Simone", starter: true, min: 26, pts: 12, fg2m: 3, fg2a: 5, fg3m: 2, fg3a: 4, ftm: 0, fta: 0, reb: 5, ast: 1, tov: 1, stl: 0, pf: 3 },

                            { number: "20", name: "Amo Francesco", starter: true, min: 24, pts: 10, fg2m: 4, fg2a: 7, fg3m: 0, fg3a: 1, ftm: 2, fta: 2, reb: 6, ast: 1, tov: 0, stl: 1, pf: 4 },

                            { number: "30", name: "Cavalieri Mattia", starter: false, min: 18, pts: 8, fg2m: 1, fg2a: 3, fg3m: 2, fg3a: 4, ftm: 0, fta: 0, reb: 2, ast: 2, tov: 1, stl: 0, pf: 1 }

                        ],

                        away: [

                            { number: "11", name: "Jelic Milos", starter: true, min: 32, pts: 22, fg2m: 8, fg2a: 13, fg3m: 0, fg3a: 0, ftm: 6, fta: 8, reb: 12, ast: 1, tov: 3, stl: 0, pf: 3 },

                            { number: "3", name: "Karavdic Amar", starter: true, min: 31, pts: 18, fg2m: 5, fg2a: 9, fg3m: 2, fg3a: 5, ftm: 2, fta: 2, reb: 6, ast: 3, tov: 2, stl: 1, pf: 2 },

                            { number: "8", name: "Monacelli Matteo", starter: true, min: 29, pts: 14, fg2m: 2, fg2a: 5, fg3m: 3, fg3a: 7, ftm: 1, fta: 2, reb: 2, ast: 6, tov: 2, stl: 2, pf: 4 },

                            { number: "14", name: "Cerruti Lorenzo", starter: true, min: 26, pts: 11, fg2m: 4, fg2a: 7, fg3m: 1, fg3a: 3, ftm: 0, fta: 0, reb: 3, ast: 2, tov: 1, stl: 1, pf: 2 },

                            { number: "22", name: "D'Amico Gabriele", starter: true, min: 22, pts: 8, fg2m: 3, fg2a: 5, fg3m: 0, fg3a: 2, ftm: 2, fta: 2, reb: 4, ast: 0, tov: 1, stl: 0, pf: 3 },

                            { number: "24", name: "Sipovac Nikola", starter: false, min: 20, pts: 6, fg2m: 0, fg2a: 2, fg3m: 2, fg3a: 5, ftm: 0, fta: 0, reb: 2, ast: 1, tov: 0, stl: 1, pf: 1 }

                        ]

                    }

                },

                {

                    id: "m_103",

                    round: 1,

                    date: "2025-09-28",

                    time: "18:00",

                    homeTeamId: "monopoli",

                    awayTeamId: "brindisi",

                    homeScore: 81,

                    awayScore: 74,

                    quarters: { home: [19, 23, 18, 21], away: [18, 17, 21, 18] },

                    boxScore: {

                        home: [

                            { number: "4", name: "Laquintana Tommaso", starter: true, min: 32, pts: 23, fg2m: 6, fg2a: 10, fg3m: 2, fg3a: 5, ftm: 5, fta: 6, reb: 4, ast: 7, tov: 2, stl: 2, pf: 2 },

                            { number: "12", name: "Pazin Djordje", starter: true, min: 30, pts: 19, fg2m: 3, fg2a: 6, fg3m: 4, fg3a: 8, ftm: 1, fta: 1, reb: 5, ast: 2, tov: 1, stl: 1, pf: 2 },

                            { number: "23", name: "Spatti Alessandro", starter: true, min: 28, pts: 15, fg2m: 5, fg2a: 9, fg3m: 1, fg3a: 3, ftm: 2, fta: 3, reb: 8, ast: 2, tov: 2, stl: 0, pf: 3 },

                            { number: "19", name: "Preira Abdou", starter: true, min: 26, pts: 12, fg2m: 5, fg2a: 8, fg3m: 0, fg3a: 0, ftm: 2, fta: 4, reb: 9, ast: 0, tov: 1, stl: 1, pf: 4 },

                            { number: "7", name: "Vitale Stefano", starter: true, min: 24, pts: 12, fg2m: 3, fg2a: 6, fg3m: 2, fg3a: 4, ftm: 0, fta: 0, reb: 3, ast: 3, tov: 1, stl: 1, pf: 2 }

                        ],

                        away: [

                            { number: "0", name: "Stankovic Lazar", starter: true, min: 33, pts: 20, fg2m: 6, fg2a: 11, fg3m: 2, fg3a: 4, ftm: 2, fta: 2, reb: 7, ast: 2, tov: 2, stl: 1, pf: 3 },

                            { number: "27", name: "Beltadze Nika", starter: true, min: 30, pts: 17, fg2m: 6, fg2a: 10, fg3m: 1, fg3a: 3, ftm: 2, fta: 4, reb: 8, ast: 1, tov: 3, stl: 0, pf: 3 },

                            { number: "00", name: "Pulli Dario", starter: true, min: 28, pts: 14, fg2m: 2, fg2a: 5, fg3m: 3, fg3a: 6, ftm: 1, fta: 2, reb: 2, ast: 5, tov: 2, stl: 2, pf: 2 },

                            { number: "11", name: "Di Ianni Marco", starter: true, min: 25, pts: 13, fg2m: 3, fg2a: 6, fg3m: 2, fg3a: 5, ftm: 1, fta: 1, reb: 3, ast: 2, tov: 1, stl: 1, pf: 3 },

                            { number: "15", name: "Calò Giovanni", starter: true, min: 24, pts: 10, fg2m: 4, fg2a: 7, fg3m: 0, fg3a: 0, ftm: 2, fta: 2, reb: 6, ast: 1, tov: 1, stl: 0, pf: 4 }

                        ]

                    }

                },

                {

                    id: "m_104",

                    round: 1,

                    date: "2025-09-28",

                    time: "18:00",

                    homeTeamId: "bari",

                    awayTeamId: "taranto",

                    homeScore: 68,

                    awayScore: 75,

                    quarters: { home: [15, 18, 17, 18], away: [19, 20, 16, 20] },

                    boxScore: { home: [], away: [] }

                },

                {

                    id: "m_105",

                    round: 1,

                    date: "2025-09-28",

                    time: "18:00",

                    homeTeamId: "avellino",

                    awayTeamId: "benevento",

                    homeScore: 86,

                    awayScore: 80,

                    quarters: { home: [24, 20, 21, 21], away: [18, 22, 19, 21] },

                    boxScore: { home: [], away: [] }

                },

                {

                    id: "m_106",

                    round: 1,

                    date: "2025-09-28",

                    time: "18:00",

                    homeTeamId: "angri",

                    awayTeamId: "marigliano",

                    homeScore: 77,

                    awayScore: 71,

                    quarters: { home: [21, 16, 20, 20], away: [17, 19, 18, 17] },

                    boxScore: { home: [], away: [] }

                },



                // GIORNATA 2

                {

                    id: "m_201",

                    round: 2,

                    date: "2025-10-05",

                    time: "18:00",

                    homeTeamId: "canosa",

                    awayTeamId: "corato",

                    homeScore: 82,

                    awayScore: 76,

                    quarters: { home: [21, 20, 22, 19], away: [18, 19, 18, 21] },

                    boxScore: {

                        home: [

                            { number: "11", name: "Jelic Milos", starter: true, min: 34, pts: 24, fg2m: 9, fg2a: 14, fg3m: 0, fg3a: 0, ftm: 6, fta: 7, reb: 13, ast: 2, tov: 2, stl: 1, pf: 2 },

                            { number: "3", name: "Karavdic Amar", starter: true, min: 30, pts: 19, fg2m: 4, fg2a: 8, fg3m: 3, fg3a: 6, ftm: 2, fta: 2, reb: 5, ast: 3, tov: 1, stl: 2, pf: 3 },

                            { number: "8", name: "Monacelli Matteo", starter: true, min: 31, pts: 15, fg2m: 3, fg2a: 6, fg3m: 2, fg3a: 5, ftm: 3, fta: 4, reb: 3, ast: 7, tov: 2, stl: 1, pf: 2 },

                            { number: "14", name: "Cerruti Lorenzo", starter: true, min: 25, pts: 10, fg2m: 2, fg2a: 5, fg3m: 2, fg3a: 4, ftm: 0, fta: 0, reb: 4, ast: 1, tov: 1, stl: 0, pf: 3 },

                            { number: "22", name: "D'Amico Gabriele", starter: true, min: 22, pts: 8, fg2m: 3, fg2a: 6, fg3m: 0, fg3a: 1, ftm: 2, fta: 2, reb: 5, ast: 1, tov: 1, stl: 1, pf: 4 },

                            { number: "24", name: "Sipovac Nikola", starter: false, min: 18, pts: 6, fg2m: 1, fg2a: 3, fg3m: 1, fg3a: 3, ftm: 1, fta: 2, reb: 2, ast: 2, tov: 0, stl: 0, pf: 1 }

                        ],

                        away: [

                            { number: "4", name: "Corral Diego", starter: true, min: 33, pts: 22, fg2m: 7, fg2a: 12, fg3m: 1, fg3a: 3, ftm: 5, fta: 6, reb: 10, ast: 2, tov: 3, stl: 1, pf: 3 },

                            { number: "7", name: "Cabodevilla Joaquin", starter: true, min: 32, pts: 18, fg2m: 4, fg2a: 9, fg3m: 3, fg3a: 7, ftm: 1, fta: 2, reb: 3, ast: 4, tov: 2, stl: 2, pf: 2 },

                            { number: "10", name: "Manisi Marco", starter: true, min: 29, pts: 13, fg2m: 2, fg2a: 4, fg3m: 3, fg3a: 6, ftm: 0, fta: 0, reb: 2, ast: 5, tov: 2, stl: 1, pf: 3 },

                            { number: "15", name: "Bavaro Andrea", starter: true, min: 27, pts: 11, fg2m: 4, fg2a: 7, fg3m: 0, fg3a: 0, ftm: 3, fta: 4, reb: 7, ast: 1, tov: 1, stl: 0, pf: 4 },

                            { number: "12", name: "Basile Francesco", starter: true, min: 24, pts: 7, fg2m: 2, fg2a: 5, fg3m: 1, fg3a: 3, ftm: 0, fta: 0, reb: 4, ast: 1, tov: 1, stl: 1, pf: 2 },

                            { number: "33", name: "Mulevicius Tadas", starter: false, min: 15, pts: 5, fg2m: 2, fg2a: 4, fg3m: 0, fg3a: 1, ftm: 1, fta: 2, reb: 3, ast: 0, tov: 0, stl: 0, pf: 2 }

                        ]

                    }

                },

                {

                    id: "m_202",

                    round: 2,

                    date: "2025-10-05",

                    time: "18:00",

                    homeTeamId: "molfetta",

                    awayTeamId: "bisceglie",

                    homeScore: 88,

                    awayScore: 85,

                    quarters: { home: [23, 21, 20, 24], away: [21, 24, 19, 21] },

                    boxScore: {

                        home: [

                            { number: "1", name: "Sirakov Georgi", starter: true, min: 35, pts: 27, fg2m: 4, fg2a: 8, fg3m: 5, fg3a: 9, ftm: 4, fta: 4, reb: 2, ast: 6, tov: 2, stl: 2, pf: 2 },

                            { number: "9", name: "Filtness Samuel", starter: true, min: 32, pts: 20, fg2m: 8, fg2a: 12, fg3m: 0, fg3a: 0, ftm: 4, fta: 6, reb: 12, ast: 2, tov: 2, stl: 1, pf: 3 },

                            { number: "5", name: "Bertoni Filippo", starter: true, min: 28, pts: 14, fg2m: 3, fg2a: 6, fg3m: 2, fg3a: 5, ftm: 2, fta: 2, reb: 5, ast: 3, tov: 1, stl: 1, pf: 3 },

                            { number: "13", name: "Calisi Alessandro", starter: true, min: 27, pts: 12, fg2m: 2, fg2a: 5, fg3m: 2, fg3a: 4, ftm: 2, fta: 2, reb: 3, ast: 7, tov: 2, stl: 1, pf: 2 },

                            { number: "18", name: "Natalini Riccardo", starter: true, min: 24, pts: 10, fg2m: 4, fg2a: 7, fg3m: 0, fg3a: 2, ftm: 2, fta: 3, reb: 6, ast: 1, tov: 1, stl: 0, pf: 4 },

                            { number: "25", name: "Guastamacchia Pietro", starter: false, min: 14, pts: 5, fg2m: 1, fg2a: 2, fg3m: 1, fg3a: 3, ftm: 0, fta: 0, reb: 1, ast: 1, tov: 0, stl: 0, pf: 1 }

                        ],

                        away: [

                            { number: "2", name: "Rodriguez Juan", starter: true, min: 34, pts: 24, fg2m: 5, fg2a: 9, fg3m: 4, fg3a: 8, ftm: 2, fta: 2, reb: 3, ast: 9, tov: 3, stl: 2, pf: 3 },

                            { number: "6", name: "Dip Marcelo", starter: true, min: 31, pts: 21, fg2m: 8, fg2a: 11, fg3m: 0, fg3a: 0, ftm: 5, fta: 7, reb: 11, ast: 1, tov: 2, stl: 0, pf: 3 },

                            { number: "10", name: "El Agbani Yassine", starter: true, min: 30, pts: 18, fg2m: 4, fg2a: 8, fg3m: 3, fg3a: 6, ftm: 1, fta: 2, reb: 4, ast: 2, tov: 1, stl: 1, pf: 2 },

                            { number: "16", name: "Colombo Simone", starter: true, min: 27, pts: 12, fg2m: 3, fg2a: 6, fg3m: 2, fg3a: 4, ftm: 0, fta: 0, reb: 5, ast: 2, tov: 1, stl: 1, pf: 4 },

                            { number: "20", name: "Amo Francesco", starter: true, min: 23, pts: 10, fg2m: 4, fg2a: 6, fg3m: 0, fg3a: 1, ftm: 2, fta: 2, reb: 5, ast: 1, tov: 1, stl: 0, pf: 3 }

                        ]

                    }

                },

                {

                    id: "m_203",

                    round: 2,

                    date: "2025-10-05",

                    time: "18:00",

                    homeTeamId: "taranto",

                    awayTeamId: "monopoli",

                    homeScore: 73,

                    awayScore: 79,

                    quarters: { home: [18, 17, 20, 18], away: [20, 21, 16, 22] },

                    boxScore: { home: [], away: [] }

                },

                {

                    id: "m_204",

                    round: 2,

                    date: "2025-10-05",

                    time: "18:00",

                    homeTeamId: "brindisi",

                    awayTeamId: "bari",

                    homeScore: 85,

                    awayScore: 70,

                    quarters: { home: [22, 21, 20, 22], away: [16, 18, 19, 17] },

                    boxScore: { home: [], away: [] }

                },

                {

                    id: "m_205",

                    round: 2,

                    date: "2025-10-05",

                    time: "18:00",

                    homeTeamId: "benevento",

                    awayTeamId: "angri",

                    homeScore: 74,

                    awayScore: 78,

                    quarters: { home: [19, 18, 18, 19], away: [20, 19, 17, 22] },

                    boxScore: { home: [], away: [] }

                },

                {

                    id: "m_206",

                    round: 2,

                    date: "2025-10-05",

                    time: "18:00",

                    homeTeamId: "marigliano",

                    awayTeamId: "avellino",

                    homeScore: 69,

                    awayScore: 81,

                    quarters: { home: [16, 18, 17, 18], away: [22, 19, 20, 20] },

                    boxScore: { home: [], away: [] }

                }

            ]

        };



        // ==========================================

        // 2. MOTORE APPLICATIVO & GESTIONE STATO

        // ==========================================

        const app = {

            data: null,

            currentView: 'dashboard',

            selectedTeamId: null,

            selectedMatchId: null,

            isEditMatchMode: false,

            scoutingTeamA: 'corato',

            scoutingTeamB: 'canosa',

            calendarFilterRound: 'all',

            calendarFilterTeam: 'all',



            // Helper per ordinamento numeri maglia (es. "0", "00", "1", "2"...)

            compareJerseyNumbers(aNum, bNum) {

                const sA = String(aNum ?? '').trim();

                const sB = String(bNum ?? '').trim();

                if (sA === sB) return 0;

                if (sA === '0') return -1;

                if (sB === '0') return 1;

                if (sA === '00') return -1;

                if (sB === '00') return 1;

                const nA = parseInt(sA, 10);

                const nB = parseInt(sB, 10);

                if (!isNaN(nA) && !isNaN(nB)) return nA - nB;

                return sA.localeCompare(sB);

            },



            // Helper normalizzazione chiave giocatore (0 vs 00 preservati come stringhe)

            normalizePlayerKey(number, name) {

                const numStr = String(number ?? '').trim();

                const nameStr = String(name ?? '').trim().toLowerCase();

                return `${numStr}_${nameStr}`;

            },



            init() {

                this.loadData();

                this.navigate('dashboard');

            },



            loadData() {

                const saved = localStorage.getItem('serieB_interregionale_sud_v2');

                if (saved) {

                    try {

                        this.data = JSON.parse(saved);

                        // Migrazione leggera per garantire che i numeri siano stringhe (preservando "0" e "00")

                        if (this.data.teams) {

                            this.data.teams.forEach(t => {

                                if (t.roster) {

                                    t.roster.forEach(p => { p.number = String(p.number ?? '').trim(); });

                                }

                            });

                        }

                        if (this.data.matches) {

                            this.data.matches.forEach(m => {

                                if (m.boxScore) {

                                    ['home', 'away'].forEach(side => {

                                        if (m.boxScore[side]) {

                                            m.boxScore[side].forEach(p => { p.number = String(p.number ?? '').trim(); });

                                        }

                                    });

                                }

                            });

                        }

                    } catch (e) {

                        console.error("Errore parsing dati salvati, uso default", e);

                        this.data = JSON.parse(JSON.stringify(INITIAL_DATA));

                    }

                } else {

                    this.data = JSON.parse(JSON.stringify(INITIAL_DATA));

                    this.saveData();

                }

            },



            saveData() {

                localStorage.setItem('serieB_interregionale_sud_v2', JSON.stringify(this.data));

            },



            resetData() {

                if (confirm("Sei sicuro di voler ripristinare i dati iniziali? Tutte le modifiche e i tabellini aggiunti manualmente andranno persi.")) {

                    this.data = JSON.parse(JSON.stringify(INITIAL_DATA));

                    this.saveData();

                    this.showToast("Dati iniziali ripristinati con successo!", "info");

                    this.navigate(this.currentView);

                }

            },



            showToast(message, type = "success") {

                const container = document.getElementById('toast-container');

                const toast = document.createElement('div');

                const bg = type === 'success' ? 'bg-emerald-600' : type === 'error' ? 'bg-red-600' : 'bg-slate-800';

                toast.className = `${bg} text-white px-4 py-3 rounded-lg shadow-xl text-sm font-medium flex items-center space-x-2 fade-in`;

                toast.innerHTML = `

                    <i data-lucide="${type === 'success' ? 'check-circle' : 'info'}" class="w-4 h-4 shrink-0"></i>

                    <span>${message}</span>

                `;

                container.appendChild(toast);

                lucide.createIcons();

                setTimeout(() => {

                    toast.style.opacity = '0';

                    toast.style.transition = 'opacity 0.3s';

                    setTimeout(() => toast.remove(), 300);

                }, 3000);

            },



            // ==========================================

            // 3. MOTORE DI CALCOLO STATISTICHE & CLASSIFICA

            // ==========================================

            getTeamById(id) {

                return this.data.teams.find(t => t.id === id) || { name: "Sconosciuta", shortName: "???", color: "#64748b", roster: [] };

            },



            computeStandings() {

                const table = {};

                this.data.teams.forEach(team => {

                    table[team.id] = {

                        teamId: team.id,

                        name: team.name,

                        shortName: team.shortName,

                        color: team.color,

                        pts: 0,

                        gp: 0,

                        w: 0,

                        l: 0,

                        pf: 0,

                        pa: 0,

                        diff: 0,

                        homeW: 0, homeL: 0,

                        awayW: 0, awayL: 0,

                        streak: []

                    };

                });



                const sortedMatches = [...this.data.matches].sort((a, b) => new Date(a.date) - new Date(b.date));



                sortedMatches.forEach(m => {

                    if (m.homeScore === null || m.awayScore === null || (m.homeScore === 0 && m.awayScore === 0)) return;

                    const home = table[m.homeTeamId];

                    const away = table[m.awayTeamId];

                    if (!home || !away) return;



                    home.gp++;

                    away.gp++;

                    home.pf += Number(m.homeScore);

                    home.pa += Number(m.awayScore);

                    away.pf += Number(m.awayScore);

                    away.pa += Number(m.homeScore);



                    if (Number(m.homeScore) > Number(m.awayScore)) {

                        home.w++;

                        home.pts += 2;

                        home.homeW++;

                        home.streak.push('W');

                        away.l++;

                        away.awayL++;

                        away.streak.push('L');

                    } else {

                        away.w++;

                        away.pts += 2;

                        away.awayW++;

                        away.streak.push('W');

                        home.l++;

                        home.homeL++;

                        home.streak.push('L');

                    }

                });



                Object.values(table).forEach(row => {

                    row.diff = row.pf - row.pa;

                    row.ppg = row.gp > 0 ? (row.pf / row.gp).toFixed(1) : "0.0";

                    row.papg = row.gp > 0 ? (row.pa / row.gp).toFixed(1) : "0.0";

                });



                return Object.values(table).sort((a, b) => {

                    if (b.pts !== a.pts) return b.pts - a.pts;

                    if (b.diff !== a.diff) return b.diff - a.diff;

                    return b.pf - a.pf;

                });

            },



            // Recupera tutti i giocatori disponibili per una squadra (Roster base + giocatori comparsi nei tabellini)

            getAvailablePlayersForTeam(teamId) {

                const team = this.getTeamById(teamId);

                const map = {};



                (team.roster || []).forEach(p => {

                    const num = String(p.number ?? '').trim();

                    const key = this.normalizePlayerKey(num, p.name);

                    map[key] = {

                        number: num,

                        name: p.name.trim(),

                        role: p.role || 'N/D'

                    };

                });



                this.data.matches.forEach(m => {

                    let rows = [];

                    if (m.homeTeamId === teamId && m.boxScore?.home) rows = m.boxScore.home;

                    if (m.awayTeamId === teamId && m.boxScore?.away) rows = m.boxScore.away;



                    rows.forEach(r => {

                        const num = String(r.number ?? '').trim();

                        const key = this.normalizePlayerKey(num, r.name);

                        if (!map[key]) {

                            map[key] = {

                                number: num,

                                name: r.name.trim(),

                                role: 'N/D'

                            };

                        }

                    });

                });



                return Object.values(map).sort((a, b) => this.compareJerseyNumbers(a.number, b.number));

            },



            // Calcola statistiche aggregate per squadra e singoli giocatori

            computeTeamStats(teamId) {

                const team = this.getTeamById(teamId);

                const teamMatches = this.data.matches.filter(m =>

                    (m.homeTeamId === teamId || m.awayTeamId === teamId) &&

                    (m.homeScore > 0 || m.awayScore > 0)

                );



                const stats = {

                    gp: teamMatches.length,

                    w: 0, l: 0,

                    pf: 0, pa: 0,

                    fg2m: 0, fg2a: 0,

                    fg3m: 0, fg3a: 0,

                    ftm: 0, fta: 0,

                    pfouls: 0,

                    starterPts: 0,

                    benchPts: 0,

                    boxScoreGames: 0,

                    players: {}

                };



                // Inizializza giocatori dal roster (preservando "0" e "00" come stringhe)

                (team.roster || []).forEach(p => {

                    const numStr = String(p.number ?? '').trim();

                    const key = this.normalizePlayerKey(numStr, p.name);

                    stats.players[key] = {

                        number: numStr,

                        name: p.name,

                        role: p.role || 'N/D',

                        gp: 0, gs: 0, min: 0, pts: 0,

                        fg2m: 0, fg2a: 0, fg3m: 0, fg3a: 0,

                        ftm: 0, fta: 0, pf: 0

                    };

                });



                teamMatches.forEach(m => {

                    const isHome = m.homeTeamId === teamId;

                    const myScore = isHome ? Number(m.homeScore) : Number(m.awayScore);

                    const oppScore = isHome ? Number(m.awayScore) : Number(m.homeScore);

                    const myBox = isHome ? (m.boxScore?.home || []) : (m.boxScore?.away || []);



                    stats.pf += myScore;

                    stats.pa += oppScore;

                    if (myScore > oppScore) stats.w++; else stats.l++;



                    if (myBox.length > 0) {

                        stats.boxScoreGames++;

                        myBox.forEach(p => {

                            const numStr = String(p.number ?? '').trim();

                            const key = this.normalizePlayerKey(numStr, p.name);

                            if (!stats.players[key]) {

                                stats.players[key] = {

                                    number: numStr,

                                    name: p.name,

                                    role: 'N/D',

                                    gp: 0, gs: 0, min: 0, pts: 0,

                                    fg2m: 0, fg2a: 0, fg3m: 0, fg3a: 0,

                                    ftm: 0, fta: 0, pf: 0

                                };

                            }

                            const pl = stats.players[key];

                            const pPts = Number(p.pts || 0);

                            pl.gp++;

                            if (p.starter) {

                                pl.gs++;

                                stats.starterPts += pPts;

                            } else {

                                stats.benchPts += pPts;

                            }

                            pl.min += Number(p.min || 0);

                            pl.pts += pPts;

                            pl.fg2m += Number(p.fg2m || 0);

                            pl.fg2a += Number(p.fg2a || 0);

                            pl.fg3m += Number(p.fg3m || 0);

                            pl.fg3a += Number(p.fg3a || 0);

                            pl.ftm += Number(p.ftm || 0);

                            pl.fta += Number(p.fta || 0);

                            pl.pf += Number(p.pf || 0);



                            stats.fg2m += Number(p.fg2m || 0);

                            stats.fg2a += Number(p.fg2a || 0);

                            stats.fg3m += Number(p.fg3m || 0);

                            stats.fg3a += Number(p.fg3a || 0);

                            stats.ftm += Number(p.ftm || 0);

                            stats.fta += Number(p.fta || 0);

                            stats.pfouls += Number(p.pf || 0);

                        });

                    }

                });



                // Calcola medie giocatore

                const playersList = Object.values(stats.players).map(pl => {

                    const gp = pl.gp || 1;

                    const hasStats = pl.gp > 0;

                    return {

                        ...pl,

                        mpg: hasStats ? (pl.min / gp).toFixed(1) : "0.0",

                        ppg: hasStats ? (pl.pts / gp).toFixed(1) : "0.0",

                        fg2pg: hasStats ? (pl.fg2m / gp).toFixed(1) : "0.0",

                        fg3pg: hasStats ? (pl.fg3m / gp).toFixed(1) : "0.0",

                        ftPct: pl.fta > 0 ? Math.round((pl.ftm / pl.fta) * 100) : 0,

                        pfpg: hasStats ? (pl.pf / gp).toFixed(1) : "0.0"

                    };

                }).sort((a, b) => parseFloat(b.ppg) - parseFloat(a.ppg) || this.compareJerseyNumbers(a.number, b.number));



                const activePlayers = playersList.filter(p => p.gp > 0);



                // Quintetto Base Tipo (i 5 giocatori con più partenze in quintetto)

                const typicalStarters = [...activePlayers]

                    .sort((a, b) => b.gs - a.gs || parseFloat(b.mpg) - parseFloat(a.mpg) || parseFloat(b.ppg) - parseFloat(a.ppg))

                    .slice(0, 5);



                // Quintetto Più Prolifico (Top 5 realizzatori per media punti)

                const prolificFive = [...activePlayers]

                    .sort((a, b) => parseFloat(b.ppg) - parseFloat(a.ppg) || b.pts - a.pts)

                    .slice(0, 5);



                const prolificFivePpgSum = prolificFive.reduce((acc, p) => acc + parseFloat(p.ppg), 0).toFixed(1);

                const typicalStartersPpgSum = typicalStarters.reduce((acc, p) => acc + parseFloat(p.ppg), 0).toFixed(1);



                const bGames = stats.boxScoreGames || 1;

                return {

                    ...stats,

                    ppg: stats.gp > 0 ? (stats.pf / stats.gp).toFixed(1) : "0.0",

                    papg: stats.gp > 0 ? (stats.pa / stats.gp).toFixed(1) : "0.0",

                    fg2pg: stats.boxScoreGames > 0 ? (stats.fg2m / bGames).toFixed(1) : "0.0",

                    fg3pg: stats.boxScoreGames > 0 ? (stats.fg3m / bGames).toFixed(1) : "0.0",

                    ftPct: stats.fta > 0 ? Math.round((stats.ftm / stats.fta) * 100) : 0,

                    pfpg: stats.boxScoreGames > 0 ? (stats.pfouls / bGames).toFixed(1) : "0.0",

                    starterPpg: stats.boxScoreGames > 0 ? (stats.starterPts / bGames).toFixed(1) : "0.0",

                    benchPpg: stats.boxScoreGames > 0 ? (stats.benchPts / bGames).toFixed(1) : "0.0",

                    playersList,

                    typicalStarters,

                    prolificFive,

                    prolificFivePpgSum,

                    typicalStartersPpgSum

                };

            },



            getAllLeagueLeaders() {

                const allPlayers = [];

                this.data.teams.forEach(team => {

                    const tStats = this.computeTeamStats(team.id);

                    tStats.playersList.forEach(p => {

                        if (p.gp > 0) {

                            allPlayers.push({

                                ...p,

                                teamId: team.id,

                                teamName: team.name,

                                teamShort: team.shortName,

                                teamColor: team.color

                            });

                        }

                    });

                });

                return allPlayers;

            },



            // ==========================================

            // 4. NAVIGAZIONE & RENDER VISTE

            // ==========================================

            navigate(view, param = null) {

                this.currentView = view;

                if (view === 'team-detail' && param) this.selectedTeamId = param;



                document.querySelectorAll('.nav-btn').forEach(btn => {

                    btn.classList.remove('bg-orange-600', 'text-white');

                    btn.classList.add('text-slate-300', 'hover:bg-slate-800', 'hover:text-white');

                });

                const activeNav = document.getElementById(`nav-${view === 'team-detail' ? 'teams' : view}`);

                if (activeNav) {

                    activeNav.classList.remove('text-slate-300', 'hover:bg-slate-800', 'hover:text-white');

                    activeNav.classList.add('bg-orange-600', 'text-white');

                }



                const container = document.getElementById('app-content');

                container.innerHTML = '';



                switch (view) {

                    case 'dashboard':

                        this.renderDashboard(container);

                        break;

                    case 'teams':

                        this.renderTeamsList(container);

                        break;

                    case 'team-detail':

                        this.renderTeamDetail(container, this.selectedTeamId);

                        break;

                    case 'calendar':

                        this.renderCalendar(container);

                        break;

                    case 'scouting':

                        this.renderScouting(container);

                        break;

                }

                lucide.createIcons();

                window.scrollTo({ top: 0, behavior: 'smooth' });

            },



            // ------------------------------------------

            // VISTA 1: DASHBOARD (CLASSIFICA + LEADERS + ULTIMI RISULTATI)

            // ------------------------------------------

            renderDashboard(container) {

                const standings = this.computeStandings();

                const leaders = this.getAllLeagueLeaders();

                const topScorers = [...leaders].sort((a, b) => parseFloat(b.ppg) - parseFloat(a.ppg)).slice(0, 5);

                const topThreePointers = [...leaders].sort((a, b) => parseFloat(b.fg3pg) - parseFloat(a.fg3pg)).slice(0, 5);

                const recentMatches = [...this.data.matches]

                    .filter(m => m.homeScore > 0 || m.awayScore > 0)

                    .sort((a, b) => new Date(b.date) - new Date(a.date))

                    .slice(0, 6);



                container.innerHTML = `

                    <div class="fade-in space-y-6">

                        <!-- Banner Intestazione -->

                        <div class="bg-gradient-to-r from-slate-900 via-slate-800 to-slate-900 rounded-2xl p-6 text-white shadow-md flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border border-slate-700">

                            <div>

                                <div class="flex items-center space-x-2 text-orange-400 text-xs font-bold uppercase tracking-wider mb-1">

                                    <i data-lucide="flame" class="w-4 h-4"></i>

                                    <span>Stagione ${this.data.season} • ${this.data.conference}</span>

                                </div>

                                <h2 class="text-2xl sm:text-3xl font-extrabold tracking-tight">Panoramica Campionato & Statistiche</h2>

                                <p class="text-slate-300 text-sm mt-1">Classifica aggiornata in tempo reale, leader statistici e analisi avanzata dei tabellini.</p>

                            </div>

                            <div class="flex flex-wrap gap-2">

                                <button onclick="app.openNewMatchModal()" class="bg-orange-600 hover:bg-orange-500 text-white px-4 py-2.5 rounded-xl text-sm font-semibold shadow-lg flex items-center space-x-2 transition">

                                    <i data-lucide="plus-circle" class="w-4 h-4"></i>

                                    <span>Inserisci Tabellino</span>

                                </button>

                                <button onclick="app.navigate('scouting')" class="bg-slate-700 hover:bg-slate-600 text-white px-4 py-2.5 rounded-xl text-sm font-semibold flex items-center space-x-2 transition">

                                    <i data-lucide="crosshair" class="w-4 h-4"></i>

                                    <span>Area Scouting</span>

                                </button>

                            </div>

                        </div>



                        <!-- Griglia Principale: Classifica (8 col) + Ultimi Risultati (4 col) -->

                        <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">

                            <!-- CLASSIFICA -->

                            <div class="lg:col-span-8 bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">

                                <div class="px-5 py-4 border-b border-slate-200 flex justify-between items-center bg-slate-50/70">

                                    <h3 class="font-bold text-slate-800 flex items-center gap-2">

                                        <i data-lucide="list-ordered" class="w-5 h-5 text-orange-600"></i>

                                        <span>Classifica Ufficiale</span>

                                    </h3>

                                    <span class="text-xs text-slate-500 font-medium">Clicca su una squadra per roster e stats</span>

                                </div>

                                <div class="overflow-x-auto">

                                    <table class="w-full text-sm text-left">

                                        <thead class="bg-slate-100 text-slate-600 text-xs uppercase font-semibold border-b border-slate-200">

                                            <tr>

                                                <th class="py-3 px-3 text-center w-10">#</th>

                                                <th class="py-3 px-3">Squadra</th>

                                                <th class="py-3 px-2 text-center font-bold text-slate-900">PT</th>

                                                <th class="py-3 px-2 text-center">G</th>

                                                <th class="py-3 px-2 text-center text-emerald-700">V</th>

                                                <th class="py-3 px-2 text-center text-red-600">P</th>

                                                <th class="py-3 px-2 text-center hidden sm:table-cell">PF</th>

                                                <th class="py-3 px-2 text-center hidden sm:table-cell">PS</th>

                                                <th class="py-3 px-2 text-center">Diff</th>

                                                <th class="py-3 px-3 text-center hidden md:table-cell">Forma</th>

                                            </tr>

                                        </thead>

                                        <tbody class="divide-y divide-slate-100">

                                            ${standings.map((row, idx) => {

                                                let rankBadge = `<span class="font-semibold text-slate-500">${idx + 1}</span>`;

                                                if (idx < 6) rankBadge = `<span class="inline-flex items-center justify-center w-6 h-6 rounded-full bg-emerald-100 text-emerald-800 font-bold text-xs">${idx + 1}</span>`;

                                                else if (idx >= standings.length - 2) rankBadge = `<span class="inline-flex items-center justify-center w-6 h-6 rounded-full bg-red-100 text-red-800 font-bold text-xs">${idx + 1}</span>`;



                                                const last5 = row.streak.slice(-5).map(res =>

                                                    res === 'W'

                                                        ? `<span class="w-2 h-2 rounded-full bg-emerald-500 inline-block" title="Vittoria"></span>`

                                                        : `<span class="w-2 h-2 rounded-full bg-red-500 inline-block" title="Sconfitta"></span>`

                                                ).join(' ');



                                                return `

                                                    <tr onclick="app.navigate('team-detail', '${row.teamId}')" class="hover:bg-orange-50/60 cursor-pointer transition">

                                                        <td class="py-3 px-3 text-center">${rankBadge}</td>

                                                        <td class="py-3 px-3 font-semibold text-slate-800 flex items-center space-x-2.5">

                                                            <span class="w-3 h-3 rounded-full shrink-0 shadow-sm" style="background-color: ${row.color}"></span>

                                                            <span class="truncate">${row.name}</span>

                                                        </td>

                                                        <td class="py-3 px-2 text-center font-extrabold text-slate-900 bg-slate-50/50">${row.pts}</td>

                                                        <td class="py-3 px-2 text-center text-slate-600">${row.gp}</td>

                                                        <td class="py-3 px-2 text-center font-semibold text-emerald-600">${row.w}</td>

                                                        <td class="py-3 px-2 text-center font-semibold text-red-500">${row.l}</td>

                                                        <td class="py-3 px-2 text-center text-slate-500 hidden sm:table-cell">${row.pf}</td>

                                                        <td class="py-3 px-2 text-center text-slate-500 hidden sm:table-cell">${row.pa}</td>

                                                        <td class="py-3 px-2 text-center font-medium ${row.diff >= 0 ? 'text-emerald-600' : 'text-red-500'}">${row.diff > 0 ? '+' + row.diff : row.diff}</td>

                                                        <td class="py-3 px-3 text-center hidden md:table-cell space-x-0.5">${last5 || '-'}</td>

                                                    </tr>

                                                `;

                                            }).join('')}

                                        </tbody>

                                    </table>

                                </div>

                                <div class="px-5 py-2.5 bg-slate-50 border-t border-slate-200 flex items-center gap-4 text-xs text-slate-500">

                                    <span class="flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full bg-emerald-500"></span> Playoff / Poule Promozione</span>

                                    <span class="flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full bg-red-500"></span> Playout / Retrocessione</span>

                                </div>

                            </div>



                            <!-- ULTIMI RISULTATI -->

                            <div class="lg:col-span-4 bg-white rounded-xl shadow-sm border border-slate-200 flex flex-col">

                                <div class="px-5 py-4 border-b border-slate-200 flex justify-between items-center bg-slate-50/70">

                                    <h3 class="font-bold text-slate-800 flex items-center gap-2">

                                        <i data-lucide="activity" class="w-5 h-5 text-orange-600"></i>

                                        <span>Ultimi Risultati</span>

                                    </h3>

                                    <button onclick="app.navigate('calendar')" class="text-xs font-semibold text-orange-600 hover:underline">Tutti →</button>

                                </div>

                                <div class="p-4 space-y-3 flex-grow">

                                    ${recentMatches.map(m => {

                                        const home = this.getTeamById(m.homeTeamId);

                                        const away = this.getTeamById(m.awayTeamId);

                                        const hasBox = (m.boxScore?.home?.length > 0 || m.boxScore?.away?.length > 0);

                                        return `

                                            <div onclick="app.openMatchModal('${m.id}')" class="p-3 rounded-lg border border-slate-200 hover:border-orange-400 hover:shadow-sm cursor-pointer transition bg-slate-50/40">

                                                <div class="flex justify-between items-center text-xs text-slate-400 mb-1.5">

                                                    <span>Giornata ${m.round} • ${m.date}</span>

                                                    ${hasBox ? '<span class="text-emerald-600 font-semibold flex items-center gap-1"><i data-lucide="file-text" class="w-3 h-3"></i> Tabellino</span>' : '<span class="text-slate-400">Solo finale</span>'}

                                                </div>

                                                <div class="flex justify-between items-center text-sm">

                                                    <div class="flex items-center space-x-2 font-semibold ${m.homeScore > m.awayScore ? 'text-slate-900' : 'text-slate-500'}">

                                                        <span class="w-2.5 h-2.5 rounded-full" style="background-color: ${home.color}"></span>

                                                        <span>${home.shortName}</span>

                                                    </div>

                                                    <span class="font-bold ${m.homeScore > m.awayScore ? 'text-slate-900' : 'text-slate-500'}">${m.homeScore}</span>

                                                </div>

                                                <div class="flex justify-between items-center text-sm mt-1">

                                                    <div class="flex items-center space-x-2 font-semibold ${m.awayScore > m.homeScore ? 'text-slate-900' : 'text-slate-500'}">

                                                        <span class="w-2.5 h-2.5 rounded-full" style="background-color: ${away.color}"></span>

                                                        <span>${away.shortName}</span>

                                                    </div>

                                                    <span class="font-bold ${m.awayScore > m.homeScore ? 'text-slate-900' : 'text-slate-500'}">${m.awayScore}</span>

                                                </div>

                                            </div>

                                        `;

                                    }).join('')}

                                </div>

                            </div>

                        </div>



                        <!-- LEADERS STATISTICI INDIVIDUALI -->

                        <div class="grid grid-cols-1 md:grid-cols-2 gap-6">

                            <!-- Top Marcatori -->

                            <div class="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">

                                <div class="px-5 py-3.5 border-b border-slate-200 bg-slate-50/70 flex items-center justify-between">

                                    <h4 class="font-bold text-slate-800 text-sm flex items-center gap-2">

                                        <i data-lucide="award" class="w-4 h-4 text-orange-600"></i>

                                        <span>Top Marcatori (PPG)</span>

                                    </h4>

                                    <span class="text-xs text-slate-400">Media Punti</span>

                                </div>

                                <div class="divide-y divide-slate-100">

                                    ${topScorers.length ? topScorers.map((p, i) => `

                                        <div onclick="app.navigate('team-detail', '${p.teamId}')" class="px-5 py-3 flex items-center justify-between hover:bg-slate-50 cursor-pointer">

                                            <div class="flex items-center space-x-3">

                                                <span class="font-bold text-xs w-5 text-slate-400">${i + 1}.</span>

                                                <div>

                                                    <div class="font-bold text-sm text-slate-800">${p.name} <span class="text-xs font-normal text-slate-400">#${p.number}</span></div>

                                                    <div class="text-xs text-slate-500 flex items-center gap-1.5">

                                                        <span class="w-2 h-2 rounded-full" style="background-color:${p.teamColor}"></span>

                                                        <span>${p.teamName} (${p.gp} PG)</span>

                                                    </div>

                                                </div>

                                            </div>

                                            <div class="text-right">

                                                <span class="text-base font-extrabold text-orange-600">${p.ppg}</span>

                                                <span class="block text-[10px] text-slate-400 uppercase">Punti/G</span>

                                            </div>

                                        </div>

                                    `).join('') : '<p class="p-4 text-xs text-slate-400">Nessun dato tabellino disponibile.</p>'}

                                </div>

                            </div>



                            <!-- Top Tiratori da 3 -->

                            <div class="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">

                                <div class="px-5 py-3.5 border-b border-slate-200 bg-slate-50/70 flex items-center justify-between">

                                    <h4 class="font-bold text-slate-800 text-sm flex items-center gap-2">

                                        <i data-lucide="target" class="w-4 h-4 text-emerald-600"></i>

                                        <span>Top Bombardieri da 3 Punti (3PM/G)</span>

                                    </h4>

                                    <span class="text-xs text-slate-400">Triple Realizzate/G</span>

                                </div>

                                <div class="divide-y divide-slate-100">

                                    ${topThreePointers.length ? topThreePointers.map((p, i) => `

                                        <div onclick="app.navigate('team-detail', '${p.teamId}')" class="px-5 py-3 flex items-center justify-between hover:bg-slate-50 cursor-pointer">

                                            <div class="flex items-center space-x-3">

                                                <span class="font-bold text-xs w-5 text-slate-400">${i + 1}.</span>

                                                <div>

                                                    <div class="font-bold text-sm text-slate-800">${p.name} <span class="text-xs font-normal text-slate-400">#${p.number}</span></div>

                                                    <div class="text-xs text-slate-500 flex items-center gap-1.5">

                                                        <span class="w-2 h-2 rounded-full" style="background-color:${p.teamColor}"></span>

                                                        <span>${p.teamName} (${p.fg3m} tot)</span>

                                                    </div>

                                                </div>

                                            </div>

                                            <div class="text-right">

                                                <span class="text-base font-extrabold text-emerald-600">${p.fg3pg}</span>

                                                <span class="block text-[10px] text-slate-400 uppercase">3P/G</span>

                                            </div>

                                        </div>

                                    `).join('') : '<p class="p-4 text-xs text-slate-400">Nessun dato tabellino disponibile.</p>'}

                                </div>

                            </div>

                        </div>

                    </div>

                `;

            },



            // ------------------------------------------

            // VISTA 2: ELENCO SQUADRE

            // ------------------------------------------

            renderTeamsList(container) {

                const standings = this.computeStandings();

                container.innerHTML = `

                    <div class="fade-in space-y-6">

                        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">

                            <div>

                                <h2 class="text-2xl font-extrabold text-slate-900">Squadre Partecipanti</h2>

                                <p class="text-sm text-slate-500">Seleziona una società per visualizzare il roster completo, i risultati e le statistiche individuali.</p>

                            </div>

                        </div>



                        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">

                            ${this.data.teams.map(team => {

                                const st = standings.find(s => s.teamId === team.id) || { w: 0, l: 0, pts: 0, ppg: "0.0", papg: "0.0" };

                                const rank = standings.findIndex(s => s.teamId === team.id) + 1;

                                return `

                                    <div onclick="app.navigate('team-detail', '${team.id}')" class="bg-white rounded-xl shadow-sm border border-slate-200 hover:border-orange-500 hover:shadow-md transition cursor-pointer overflow-hidden flex flex-col">

                                        <div class="h-2.5 w-full" style="background-color: ${team.color}"></div>

                                        <div class="p-5 flex-grow flex flex-col justify-between">

                                            <div>

                                                <div class="flex justify-between items-start gap-2">

                                                    <span class="text-xs font-bold uppercase tracking-wider px-2.5 py-0.5 rounded bg-slate-100 text-slate-600">${team.shortName}</span>

                                                    <span class="text-xs font-bold text-orange-600 bg-orange-50 px-2.5 py-0.5 rounded-full">#${rank} in Classifica</span>

                                                </div>

                                                <h3 class="text-lg font-extrabold text-slate-900 mt-3">${team.name}</h3>

                                                <p class="text-xs text-slate-500 flex items-center gap-1 mt-1">

                                                    <i data-lucide="map-pin" class="w-3.5 h-3.5 text-slate-400"></i>

                                                    <span>${team.city} • ${team.arena}</span>

                                                </p>

                                                <p class="text-xs text-slate-500 flex items-center gap-1 mt-1">

                                                    <i data-lucide="user-check" class="w-3.5 h-3.5 text-slate-400"></i>

                                                    <span>Coach: <strong class="text-slate-700">${team.coach}</strong></span>

                                                </p>

                                            </div>



                                            <div class="mt-5 pt-4 border-t border-slate-100 grid grid-cols-3 gap-2 text-center">

                                                <div class="bg-slate-50 rounded-lg p-2">

                                                    <span class="block text-xs text-slate-400">Record</span>

                                                    <span class="font-bold text-sm text-slate-800">${st.w}V - ${st.l}P</span>

                                                </div>

                                                <div class="bg-slate-50 rounded-lg p-2">

                                                    <span class="block text-xs text-slate-400">Punti Fatti</span>

                                                    <span class="font-bold text-sm text-emerald-600">${st.ppg}</span>

                                                </div>

                                                <div class="bg-slate-50 rounded-lg p-2">

                                                    <span class="block text-xs text-slate-400">Punti Subiti</span>

                                                    <span class="font-bold text-sm text-red-500">${st.papg}</span>

                                                </div>

                                            </div>

                                        </div>

                                    </div>

                                `;

                            }).join('')}

                        </div>

                    </div>

                `;

            },



            // ------------------------------------------

            // VISTA 3: DETTAGLIO SQUADRA (ROSTER + STATS + PARTITE)

            // ------------------------------------------

            renderTeamDetail(container, teamId) {

                const team = this.getTeamById(teamId);

                const stats = this.computeTeamStats(teamId);

                const teamMatches = this.data.matches

                    .filter(m => m.homeTeamId === teamId || m.awayTeamId === teamId)

                    .sort((a, b) => a.round - b.round);



                container.innerHTML = `

                    <div class="fade-in space-y-6">

                        <!-- Breadcrumb -->

                        <button onclick="app.navigate('teams')" class="text-xs font-semibold text-slate-500 hover:text-orange-600 flex items-center gap-1">

                            <i data-lucide="arrow-left" class="w-3.5 h-3.5"></i>

                            <span>Torna a tutte le squadre</span>

                        </button>



                        <!-- Header Squadra -->

                        <div class="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden">

                            <div class="h-3 w-full" style="background-color: ${team.color}"></div>

                            <div class="p-6 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">

                                <div>

                                    <div class="flex items-center gap-2.5">

                                        <span class="px-2.5 py-1 rounded text-xs font-bold text-white" style="background-color: ${team.color}">${team.shortName}</span>

                                        <span class="text-xs text-slate-500 font-medium">${team.city} • ${team.arena}</span>

                                    </div>

                                    <h2 class="text-2xl sm:text-3xl font-extrabold text-slate-900 mt-2">${team.name}</h2>

                                    <p class="text-sm text-slate-600 mt-1">Head Coach: <strong>${team.coach}</strong></p>

                                </div>

                                <div class="flex flex-wrap gap-2">

                                    <button onclick="app.openAddPlayerModal('${team.id}')" class="bg-slate-900 hover:bg-slate-800 text-white px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition">

                                        <i data-lucide="user-plus" class="w-4 h-4 text-orange-400"></i>

                                        <span>Aggiungi Giocatore</span>

                                    </button>

                                    <button onclick="app.scoutingTeamA='${team.id}'; app.navigate('scouting')" class="bg-orange-600 hover:bg-orange-700 text-white px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition">

                                        <i data-lucide="crosshair" class="w-4 h-4"></i>

                                        <span>Analizza in Scouting</span>

                                    </button>

                                </div>

                            </div>



                            <!-- KPI Medie di Squadra -->

                            <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 border-t border-slate-200 bg-slate-50/70 divide-y sm:divide-y-0 sm:divide-x divide-slate-200">

                                <div class="p-4 text-center">

                                    <span class="block text-xs text-slate-400 uppercase font-semibold">Record</span>

                                    <span class="text-xl font-extrabold text-slate-800 mt-0.5 block">${stats.w}V - ${stats.l}P</span>

                                </div>

                                <div class="p-4 text-center">

                                    <span class="block text-xs text-slate-400 uppercase font-semibold">Punti Fatti</span>

                                    <span class="text-xl font-extrabold text-emerald-600 mt-0.5 block">${stats.ppg}</span>

                                </div>

                                <div class="p-4 text-center">

                                    <span class="block text-xs text-slate-400 uppercase font-semibold">Punti Subiti</span>

                                    <span class="text-xl font-extrabold text-red-500 mt-0.5 block">${stats.papg}</span>

                                </div>

                                <div class="p-4 text-center">

                                    <span class="block text-xs text-slate-400 uppercase font-semibold">2P Real./G</span>

                                    <span class="text-xl font-extrabold text-slate-800 mt-0.5 block">${stats.fg2pg}</span>

                                </div>

                                <div class="p-4 text-center">

                                    <span class="block text-xs text-slate-400 uppercase font-semibold">3P Real./G</span>

                                    <span class="text-xl font-extrabold text-slate-800 mt-0.5 block">${stats.fg3pg}</span>

                                </div>

                                <div class="p-4 text-center">

                                    <span class="block text-xs text-slate-400 uppercase font-semibold">% Tiri Liberi</span>

                                    <span class="text-xl font-extrabold text-orange-600 mt-0.5 block">${stats.ftPct}%</span>

                                </div>

                            </div>

                        </div>



                        <!-- Tabella Statistiche Giocatori (SOLO DATI DISPONIBILI) -->

                        <div class="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">

                            <div class="px-5 py-4 border-b border-slate-200 flex justify-between items-center bg-slate-50/70">

                                <h3 class="font-bold text-slate-800 flex items-center gap-2">

                                    <i data-lucide="bar-chart-2" class="w-5 h-5 text-orange-600"></i>

                                    <span>Statistiche Giocatori (Medie & Totali Stagionali)</span>

                                </h3>

                                <span class="text-xs text-slate-400">Calcolate dai tabellini inseriti</span>

                            </div>

                            <div class="overflow-x-auto">

                                <table class="w-full text-xs text-left">

                                    <thead class="bg-slate-100 text-slate-600 uppercase font-semibold border-b border-slate-200">

                                        <tr>

                                            <th class="py-3 px-3 text-center">#</th>

                                            <th class="py-3 px-3">Giocatore</th>

                                            <th class="py-3 px-2 text-center" title="Partite Giocate">PG</th>

                                            <th class="py-3 px-2 text-center" title="Quintetto Base">5+</th>

                                            <th class="py-3 px-2 text-center" title="Minuti a Partita (Totale)">MIN</th>

                                            <th class="py-3 px-2 text-center font-bold text-slate-900 bg-orange-50/70" title="Punti a Partita (Totale)">PTS</th>

                                            <th class="py-3 px-2 text-center" title="Tiri da 2 Realizzati (Media/G)">2P</th>

                                            <th class="py-3 px-2 text-center" title="Tiri da 3 Realizzati (Media/G)">3P</th>

                                            <th class="py-3 px-2 text-center" title="Tiri Liberi Realizzati/Tentati (%)">TL</th>

                                            <th class="py-3 px-2 text-center" title="Falli Fatti (Media/G)">FF</th>

                                        </tr>

                                    </thead>

                                    <tbody class="divide-y divide-slate-100">

                                        ${stats.playersList.map(p => `

                                            <tr class="hover:bg-slate-50 transition">

                                                <td class="py-2.5 px-3 text-center font-bold text-slate-500">${p.number}</td>

                                                <td class="py-2.5 px-3 font-semibold text-slate-800">

                                                    ${p.name}

                                                    <span class="block text-[10px] font-normal text-slate-400">${p.role}</span>

                                                </td>

                                                <td class="py-2.5 px-2 text-center">${p.gp}</td>

                                                <td class="py-2.5 px-2 text-center text-slate-500">${p.gs}</td>

                                                <td class="py-2.5 px-2 text-center">${p.mpg} <span class="text-[10px] text-slate-400">(${p.min})</span></td>

                                                <td class="py-2.5 px-2 text-center font-extrabold text-orange-600 bg-orange-50/40">${p.ppg} <span class="text-[10px] font-normal text-slate-500">(${p.pts})</span></td>

                                                <td class="py-2.5 px-2 text-center">${p.fg2m} <span class="text-[10px] text-slate-400">(${p.fg2pg}/g)</span></td>

                                                <td class="py-2.5 px-2 text-center">${p.fg3m} <span class="text-[10px] text-slate-400">(${p.fg3pg}/g)</span></td>

                                                <td class="py-2.5 px-2 text-center">${p.ftm}/${p.fta} <span class="text-[10px] text-slate-400">(${p.ftPct}%)</span></td>

                                                <td class="py-2.5 px-2 text-center">${p.pf} <span class="text-[10px] text-slate-400">(${p.pfpg}/g)</span></td>

                                            </tr>

                                        `).join('')}

                                    </tbody>

                                </table>

                            </div>

                        </div>



                        <!-- Calendario Partite Squadra -->

                        <div class="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">

                            <div class="px-5 py-4 border-b border-slate-200 bg-slate-50/70">

                                <h3 class="font-bold text-slate-800 flex items-center gap-2">

                                    <i data-lucide="calendar" class="w-5 h-5 text-orange-600"></i>

                                    <span>Partite Disputate & Tabellini</span>

                                </h3>

                            </div>

                            <div class="divide-y divide-slate-100">

                                ${teamMatches.map(m => {

                                    const home = this.getTeamById(m.homeTeamId);

                                    const away = this.getTeamById(m.awayTeamId);

                                    const isHome = m.homeTeamId === teamId;

                                    const won = isHome ? m.homeScore > m.awayScore : m.awayScore > m.homeScore;

                                    return `

                                        <div onclick="app.openMatchModal('${m.id}')" class="px-5 py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 hover:bg-orange-50/40 cursor-pointer transition">

                                            <div class="flex items-center space-x-3">

                                                <span class="text-xs font-bold px-2 py-0.5 rounded bg-slate-100 text-slate-600">G${m.round}</span>

                                                <span class="text-xs text-slate-400">${m.date}</span>

                                                <span class="text-sm font-bold text-slate-800">${home.name} vs ${away.name}</span>

                                            </div>

                                            <div class="flex items-center space-x-3">

                                                <span class="px-2 py-0.5 rounded text-xs font-bold ${won ? 'bg-emerald-100 text-emerald-700' : 'bg-red-100 text-red-700'}">${won ? 'V' : 'P'}</span>

                                                <span class="font-extrabold text-sm text-slate-900">${m.homeScore} - ${m.awayScore}</span>

                                                <span class="text-xs text-orange-600 font-semibold">Tabellino →</span>

                                            </div>

                                        </div>

                                    `;

                                }).join('')}

                            </div>

                        </div>

                    </div>

                `;

            },



            // ------------------------------------------

            // VISTA 4: CALENDARIO & GESTIONE TABELLINI

            // ------------------------------------------

            renderCalendar(container) {

                const rounds = [...new Set(this.data.matches.map(m => m.round))].sort((a, b) => a - b);



                let filtered = [...this.data.matches];

                if (this.calendarFilterRound !== 'all') {

                    filtered = filtered.filter(m => m.round == this.calendarFilterRound);

                }

                if (this.calendarFilterTeam !== 'all') {

                    filtered = filtered.filter(m => m.homeTeamId === this.calendarFilterTeam || m.awayTeamId === this.calendarFilterTeam);

                }

                filtered.sort((a, b) => a.round - b.round || new Date(a.date) - new Date(b.date));



                container.innerHTML = `

                    <div class="fade-in space-y-6">

                        <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">

                            <div>

                                <h2 class="text-2xl font-extrabold text-slate-900">Calendario & Tabellini Partite</h2>

                                <p class="text-sm text-slate-500">Consulta i boxscore ufficiali o inserisci nuovi risultati e statistiche giocatore per giocatore.</p>

                            </div>

                            <button onclick="app.openNewMatchModal()" class="bg-orange-600 hover:bg-orange-700 text-white px-4 py-2.5 rounded-xl text-sm font-semibold shadow flex items-center space-x-2 transition self-start">

                                <i data-lucide="plus-circle" class="w-4 h-4"></i>

                                <span>Nuova Partita / Tabellino</span>

                            </button>

                        </div>



                        <!-- Barra Filtri -->

                        <div class="bg-white p-4 rounded-xl shadow-sm border border-slate-200 flex flex-wrap items-center gap-4">

                            <div class="flex items-center space-x-2">

                                <label class="text-xs font-bold text-slate-500 uppercase">Giornata:</label>

                                <select onchange="app.calendarFilterRound = this.value; app.navigate('calendar')" class="border border-slate-300 rounded-lg px-3 py-1.5 text-sm outline-none focus:ring-2 focus:ring-orange-500">

                                    <option value="all" ${this.calendarFilterRound === 'all' ? 'selected' : ''}>Tutte le giornate</option>

                                    ${rounds.map(r => `<option value="${r}" ${this.calendarFilterRound == r ? 'selected' : ''}>Giornata ${r}</option>`).join('')}

                                </select>

                            </div>

                            <div class="flex items-center space-x-2">

                                <label class="text-xs font-bold text-slate-500 uppercase">Squadra:</label>

                                <select onchange="app.calendarFilterTeam = this.value; app.navigate('calendar')" class="border border-slate-300 rounded-lg px-3 py-1.5 text-sm outline-none focus:ring-2 focus:ring-orange-500">

                                    <option value="all" ${this.calendarFilterTeam === 'all' ? 'selected' : ''}>Tutte le squadre</option>

                                    ${this.data.teams.map(t => `<option value="${t.id}" ${this.calendarFilterTeam === t.id ? 'selected' : ''}>${t.name}</option>`).join('')}

                                </select>

                            </div>

                        </div>



                        <!-- Lista Partite -->

                        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">

                            ${filtered.map(m => {

                                const home = this.getTeamById(m.homeTeamId);

                                const away = this.getTeamById(m.awayTeamId);

                                const hasBox = (m.boxScore?.home?.length > 0 || m.boxScore?.away?.length > 0);

                                return `

                                    <div onclick="app.openMatchModal('${m.id}')" class="bg-white rounded-xl shadow-sm border border-slate-200 hover:border-orange-500 hover:shadow-md transition cursor-pointer p-5 flex flex-col justify-between">

                                        <div>

                                            <div class="flex justify-between items-center text-xs text-slate-500 mb-3 pb-2 border-b border-slate-100">

                                                <span class="font-bold text-orange-600 uppercase">Giornata ${m.round}</span>

                                                <span>${m.date} • Ore ${m.time || '18:00'}</span>

                                            </div>

                                            <div class="space-y-2.5">

                                                <div class="flex justify-between items-center">

                                                    <div class="flex items-center space-x-2.5">

                                                        <span class="w-3.5 h-3.5 rounded-full shadow-sm" style="background-color: ${home.color}"></span>

                                                        <span class="font-bold text-base ${m.homeScore > m.awayScore ? 'text-slate-900' : 'text-slate-600'}">${home.name}</span>

                                                    </div>

                                                    <span class="text-xl font-extrabold ${m.homeScore > m.awayScore ? 'text-slate-900' : 'text-slate-400'}">${m.homeScore}</span>

                                                </div>

                                                <div class="flex justify-between items-center">

                                                    <div class="flex items-center space-x-2.5">

                                                        <span class="w-3.5 h-3.5 rounded-full shadow-sm" style="background-color: ${away.color}"></span>

                                                        <span class="font-bold text-base ${m.awayScore > m.homeScore ? 'text-slate-900' : 'text-slate-600'}">${away.name}</span>

                                                    </div>

                                                    <span class="text-xl font-extrabold ${m.awayScore > m.homeScore ? 'text-slate-900' : 'text-slate-400'}">${m.awayScore}</span>

                                                </div>

                                            </div>

                                        </div>



                                        <div class="mt-4 pt-3 border-t border-slate-100 flex justify-between items-center text-xs">

                                            ${hasBox

                                                ? `<span class="inline-flex items-center gap-1 text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-md font-semibold"><i data-lucide="check-square" class="w-3.5 h-3.5"></i> Tabellino Completo</span>`

                                                : `<span class="inline-flex items-center gap-1 text-amber-700 bg-amber-50 px-2.5 py-1 rounded-md font-semibold"><i data-lucide="alert-circle" class="w-3.5 h-3.5"></i> Tabellino da inserire</span>`

                                            }

                                            <span class="font-bold text-slate-700 hover:text-orange-600 flex items-center gap-1">

                                                <span>Apri / Modifica</span>

                                                <i data-lucide="chevron-right" class="w-4 h-4"></i>

                                            </span>

                                        </div>

                                    </div>

                                `;

                            }).join('')}

                        </div>

                    </div>

                `;

            },



            // ------------------------------------------

            // VISTA 5: SCOUTING & CONFRONTO PRE-GARA POTENZIATO

            // ------------------------------------------

            renderScouting(container) {

                const teamA = this.getTeamById(this.scoutingTeamA);

                const teamB = this.getTeamById(this.scoutingTeamB);

                const statsA = this.computeTeamStats(this.scoutingTeamA);

                const statsB = this.computeTeamStats(this.scoutingTeamB);



                const topA = statsA.playersList.filter(p => p.gp > 0).slice(0, 3);

                const topB = statsB.playersList.filter(p => p.gp > 0).slice(0, 3);



                const h2h = this.data.matches.filter(m =>

                    (m.homeTeamId === this.scoutingTeamA && m.awayTeamId === this.scoutingTeamB) ||

                    (m.homeTeamId === this.scoutingTeamB && m.awayTeamId === this.scoutingTeamA)

                );



                // Calcolo percentuali distribuzione punti per squadra

                const getScoringMix = (st) => {

                    const totPtsFromShots = (st.fg2m * 2) + (st.fg3m * 3) + st.ftm;

                    if (totPtsFromShots === 0) return { p2: 0, p3: 0, ft: 0 };

                    return {

                        p2: Math.round(((st.fg2m * 2) / totPtsFromShots) * 100),

                        p3: Math.round(((st.fg3m * 3) / totPtsFromShots) * 100),

                        ft: Math.round((st.ftm / totPtsFromShots) * 100)

                    };

                };

                const mixA = getScoringMix(statsA);

                const mixB = getScoringMix(statsB);



                const renderComparisonBar = (label, valA, valB, higherIsBetter = true, suffix = '') => {

                    const numA = parseFloat(valA) || 0;

                    const numB = parseFloat(valB) || 0;

                    const total = numA + numB || 1;

                    const pctA = Math.round((numA / total) * 100);

                    const pctB = 100 - pctA;



                    const winA = higherIsBetter ? numA > numB : numA < numB;

                    const winB = higherIsBetter ? numB > numA : numB < numA;



                    return `

                        <div class="py-3">

                            <div class="flex justify-between items-center text-sm font-bold mb-1.5">

                                <span class="${winA ? 'text-emerald-600 text-base' : 'text-slate-700'}">${valA}${suffix}</span>

                                <span class="text-xs uppercase tracking-wider text-slate-500 font-semibold">${label}</span>

                                <span class="${winB ? 'text-emerald-600 text-base' : 'text-slate-700'}">${valB}${suffix}</span>

                            </div>

                            <div class="w-full h-2.5 bg-slate-200 rounded-full overflow-hidden flex">

                                <div style="width: ${pctA}%; background-color: ${teamA.color}" class="h-full transition-all duration-500"></div>

                                <div style="width: ${pctB}%; background-color: ${teamB.color}" class="h-full transition-all duration-500"></div>

                            </div>

                        </div>

                    `;

                };



                const renderLineupCard = (team, stats) => {

                    const totalBoxPts = stats.starterPts + stats.benchPts;

                    const starterPct = totalBoxPts > 0 ? Math.round((stats.starterPts / totalBoxPts) * 100) : 0;

                    const benchPct = totalBoxPts > 0 ? 100 - starterPct : 0;



                    return `

                        <div class="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden flex flex-col">

                            <div class="px-5 py-3.5 text-white font-bold text-sm flex justify-between items-center" style="background-color: ${team.color}">

                                <span>Analisi Quintetti & Rotazioni • ${team.name}</span>

                                <span class="text-xs bg-black/25 px-2 py-0.5 rounded">${stats.boxScoreGames} gare analizzate</span>

                            </div>

                            <div class="p-5 space-y-5 flex-grow">

                                <!-- Quintetto Base Tipo -->

                                <div>

                                    <div class="flex justify-between items-center mb-2">

                                        <h4 class="text-xs font-extrabold uppercase tracking-wider text-slate-700 flex items-center gap-1.5">

                                            <i data-lucide="users" class="w-3.5 h-3.5 text-orange-600"></i>

                                            <span>Quintetto Base Tipo (Più Partenze in 5)</span>

                                        </h4>

                                        <span class="text-xs font-bold text-slate-500">Media comb.: ${stats.typicalStartersPpgSum} PPG</span>

                                    </div>

                                    ${stats.typicalStarters.length > 0 ? `

                                        <div class="space-y-1.5">

                                            ${stats.typicalStarters.map(p => `

                                                <div class="flex justify-between items-center bg-slate-50 px-3 py-2 rounded-lg border border-slate-100 text-xs">

                                                    <div class="flex items-center gap-2">

                                                        <span class="font-bold text-slate-400 w-6">#${p.number}</span>

                                                        <span class="font-bold text-slate-800">${p.name}</span>

                                                        <span class="text-[10px] text-slate-400 hidden sm:inline">(${p.role})</span>

                                                    </div>

                                                    <div class="flex items-center gap-3">

                                                        <span class="bg-orange-100 text-orange-800 font-bold px-2 py-0.5 rounded">${p.gs}/${p.gp} in 5</span>

                                                        <span class="font-extrabold text-slate-700 w-14 text-right">${p.ppg} PPG</span>

                                                    </div>

                                                </div>

                                            `).join('')}

                                        </div>

                                    ` : '<p class="text-xs text-slate-400 italic">Nessun tabellino disponibile.</p>'}

                                </div>



                                <!-- Quintetto Più Prolifico -->

                                <div class="pt-4 border-t border-slate-100">

                                    <div class="flex justify-between items-center mb-2">

                                        <h4 class="text-xs font-extrabold uppercase tracking-wider text-slate-700 flex items-center gap-1.5">

                                            <i data-lucide="flame" class="w-3.5 h-3.5 text-emerald-600"></i>

                                            <span>Quintetto Più Prolifico (Top 5 Realizzatori)</span>

                                        </h4>

                                        <span class="text-xs font-bold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded">Potenziale: ${stats.prolificFivePpgSum} PPG</span>

                                    </div>

                                    ${stats.prolificFive.length > 0 ? `

                                        <div class="space-y-1.5">

                                            ${stats.prolificFive.map((p, idx) => `

                                                <div class="flex justify-between items-center bg-emerald-50/40 px-3 py-2 rounded-lg border border-emerald-100/70 text-xs">

                                                    <div class="flex items-center gap-2">

                                                        <span class="font-bold text-emerald-700 w-4">${idx + 1}.</span>

                                                        <span class="font-bold text-slate-400 w-6">#${p.number}</span>

                                                        <span class="font-bold text-slate-800">${p.name}</span>

                                                    </div>

                                                    <div class="flex items-center gap-3">

                                                        <span class="text-slate-500">${p.mpg} min</span>

                                                        <span class="font-extrabold text-emerald-700 w-14 text-right">${p.ppg} PPG</span>

                                                    </div>

                                                </div>

                                            `).join('')}

                                        </div>

                                    ` : '<p class="text-xs text-slate-400 italic">Nessun tabellino disponibile.</p>'}

                                </div>



                                <!-- Punti Titolari vs Panchina -->

                                <div class="pt-4 border-t border-slate-100">

                                    <div class="flex justify-between items-center text-xs font-bold mb-1.5">

                                        <span class="text-slate-700">Titolari: ${stats.starterPpg} PPG (${starterPct}%)</span>

                                        <span class="text-slate-500">Panchina: ${stats.benchPpg} PPG (${benchPct}%)</span>

                                    </div>

                                    <div class="w-full h-2.5 bg-slate-200 rounded-full overflow-hidden flex">

                                        <div style="width: ${starterPct}%; background-color: ${team.color}" class="h-full"></div>

                                        <div style="width: ${benchPct}%" class="h-full bg-slate-400"></div>

                                    </div>

                                </div>

                            </div>

                        </div>

                    `;

                };



                container.innerHTML = `

                    <div class="fade-in space-y-6">

                        <div class="bg-slate-900 text-white p-6 rounded-2xl shadow-md flex flex-col md:flex-row justify-between items-start md:items-center gap-4">

                            <div>

                                <span class="text-orange-400 text-xs font-bold uppercase tracking-wider">Matchup Analyzer • Serie B Interregionale</span>

                                <h2 class="text-2xl font-extrabold mt-1">Scouting Report & Confronto Squadre</h2>

                                <p class="text-slate-300 text-sm mt-1">Confronta statistiche di squadra, quintetti tipo, quintetti più prolifici e tabellini completi.</p>

                            </div>

                        </div>



                        <!-- Selettori Squadre -->

                        <div class="bg-white p-5 rounded-xl shadow-sm border border-slate-200 grid grid-cols-1 md:grid-cols-11 gap-4 items-center">

                            <div class="md:col-span-5">

                                <label class="block text-xs font-bold text-slate-500 uppercase mb-1">Squadra A (Casa / Tua Squadra)</label>

                                <select onchange="app.scoutingTeamA = this.value; app.navigate('scouting')" class="w-full border-2 border-slate-300 rounded-xl px-3.5 py-2.5 font-bold text-slate-800 outline-none focus:border-orange-500">

                                    ${this.data.teams.map(t => `<option value="${t.id}" ${this.scoutingTeamA === t.id ? 'selected' : ''}>${t.name}</option>`).join('')}

                                </select>

                            </div>

                            <div class="md:col-span-1 text-center font-black text-slate-400 text-lg">VS</div>

                            <div class="md:col-span-5">

                                <label class="block text-xs font-bold text-slate-500 uppercase mb-1">Squadra B (Avversaria)</label>

                                <select onchange="app.scoutingTeamB = this.value; app.navigate('scouting')" class="w-full border-2 border-slate-300 rounded-xl px-3.5 py-2.5 font-bold text-slate-800 outline-none focus:border-orange-500">

                                    ${this.data.teams.map(t => `<option value="${t.id}" ${this.scoutingTeamB === t.id ? 'selected' : ''}>${t.name}</option>`).join('')}

                                </select>

                            </div>

                        </div>



                        <!-- Confronto Statistiche Squadra + Origine Punti -->

                        <div class="bg-white rounded-xl shadow-sm border border-slate-200 p-6">

                            <div class="flex justify-between items-center pb-4 border-b border-slate-200">

                                <div class="flex items-center space-x-2.5">

                                    <span class="w-4 h-4 rounded-full" style="background-color: ${teamA.color}"></span>

                                    <span class="font-extrabold text-base sm:text-lg text-slate-900">${teamA.shortName}</span>

                                </div>

                                <span class="text-xs font-bold uppercase tracking-widest text-slate-400">Confronto Statistiche Medie</span>

                                <div class="flex items-center space-x-2.5">

                                    <span class="font-extrabold text-base sm:text-lg text-slate-900">${teamB.shortName}</span>

                                    <span class="w-4 h-4 rounded-full" style="background-color: ${teamB.color}"></span>

                                </div>

                            </div>



                            <div class="divide-y divide-slate-100 mt-2">

                                ${renderComparisonBar("Punti Segnati / Partita", statsA.ppg, statsB.ppg, true)}

                                ${renderComparisonBar("Punti Subiti / Partita", statsA.papg, statsB.papg, false)}

                                ${renderComparisonBar("Tiri da 2 Realizzati / Partita", statsA.fg2pg, statsB.fg2pg, true)}

                                ${renderComparisonBar("Tiri da 3 Realizzati / Partita", statsA.fg3pg, statsB.fg3pg, true)}

                                ${renderComparisonBar("Percentuale Tiri Liberi", statsA.ftPct, statsB.ftPct, true, '%')}

                                ${renderComparisonBar("Falli Commessi / Partita", statsA.pfpg, statsB.pfpg, false)}

                            </div>



                            <!-- Distribuzione Punti (2P vs 3P vs TL) -->

                            <div class="mt-5 pt-4 border-t border-slate-200 grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">

                                <div class="bg-slate-50 p-3 rounded-lg border border-slate-200">

                                    <span class="font-bold text-slate-700 block mb-1.5">Distribuzione Punti ${teamA.shortName}:</span>

                                    <div class="flex justify-between text-slate-600 font-semibold">

                                        <span>Da 2 Punti: <strong>${mixA.p2}%</strong></span>

                                        <span>Da 3 Punti: <strong>${mixA.p3}%</strong></span>

                                        <span>Tiri Liberi: <strong>${mixA.ft}%</strong></span>

                                    </div>

                                </div>

                                <div class="bg-slate-50 p-3 rounded-lg border border-slate-200">

                                    <span class="font-bold text-slate-700 block mb-1.5">Distribuzione Punti ${teamB.shortName}:</span>

                                    <div class="flex justify-between text-slate-600 font-semibold">

                                        <span>Da 2 Punti: <strong>${mixB.p2}%</strong></span>

                                        <span>Da 3 Punti: <strong>${mixB.p3}%</strong></span>

                                        <span>Tiri Liberi: <strong>${mixB.ft}%</strong></span>

                                    </div>

                                </div>

                            </div>

                        </div>



                        <!-- NUOVA SEZIONE: QUINTETTO BASE TIPO & QUINTETTO PIÙ PROLIFICO -->

                        <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">

                            ${renderLineupCard(teamA, statsA)}

                            ${renderLineupCard(teamB, statsB)}

                        </div>



                        <!-- Giocatori Chiave (Osservati Speciali) -->

                        <div class="grid grid-cols-1 md:grid-cols-2 gap-6">

                            <!-- Top 3 Squadra A -->

                            <div class="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">

                                <div class="px-5 py-3.5 text-white font-bold text-sm flex justify-between items-center" style="background-color: ${teamA.color}">

                                    <span>Osservati Speciali • ${teamA.name}</span>

                                    <span class="text-xs opacity-90">Top 3 Realizzatori</span>

                                </div>

                                <div class="divide-y divide-slate-100">

                                    ${topA.length ? topA.map(p => `

                                        <div class="p-4 flex justify-between items-center">

                                            <div>

                                                <div class="font-bold text-slate-900">#${p.number} ${p.name}</div>

                                                <div class="text-xs text-slate-500 mt-0.5">2P: ${p.fg2pg}/g • 3P: ${p.fg3pg}/g • TL: ${p.ftPct}%</div>

                                            </div>

                                            <div class="text-right">

                                                <span class="text-lg font-extrabold text-slate-900">${p.ppg}</span>

                                                <span class="block text-[10px] text-slate-400 uppercase">PPG (${p.mpg} min)</span>

                                            </div>

                                        </div>

                                    `).join('') : '<p class="p-4 text-xs text-slate-400">Nessun tabellino registrato per questa squadra.</p>'}

                                </div>

                            </div>



                            <!-- Top 3 Squadra B -->

                            <div class="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">

                                <div class="px-5 py-3.5 text-white font-bold text-sm flex justify-between items-center" style="background-color: ${teamB.color}">

                                    <span>Osservati Speciali • ${teamB.name}</span>

                                    <span class="text-xs opacity-90">Top 3 Realizzatori</span>

                                </div>

                                <div class="divide-y divide-slate-100">

                                    ${topB.length ? topB.map(p => `

                                        <div class="p-4 flex justify-between items-center">

                                            <div>

                                                <div class="font-bold text-slate-900">#${p.number} ${p.name}</div>

                                                <div class="text-xs text-slate-500 mt-0.5">2P: ${p.fg2pg}/g • 3P: ${p.fg3pg}/g • TL: ${p.ftPct}%</div>

                                            </div>

                                            <div class="text-right">

                                                <span class="text-lg font-extrabold text-slate-900">${p.ppg}</span>

                                                <span class="block text-[10px] text-slate-400 uppercase">PPG (${p.mpg} min)</span>

                                            </div>

                                        </div>

                                    `).join('') : '<p class="p-4 text-xs text-slate-400">Nessun tabellino registrato per questa squadra.</p>'}

                                </div>

                            </div>

                        </div>



                        <!-- Tabellini Completi Giocatori (SOLO COLONNE CON DATI DISPONIBILI) -->

                        <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">

                            ${[ { team: teamA, stats: statsA }, { team: teamB, stats: statsB } ].map(item => `

                                <div class="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">

                                    <div class="px-4 py-3 bg-slate-100 border-b border-slate-200 font-bold text-xs uppercase text-slate-700 flex justify-between">

                                        <span>Tabellino Completo Giocatori • ${item.team.shortName}</span>

                                        <span>Medie Stagionali</span>

                                    </div>

                                    <div class="overflow-x-auto">

                                        <table class="w-full text-xs text-left">

                                            <thead class="bg-slate-50 text-slate-500 border-b border-slate-200">

                                                <tr>

                                                    <th class="py-2 px-2">#</th>

                                                    <th class="py-2 px-2">Nome</th>

                                                    <th class="py-2 px-1.5 text-center" title="Partite Giocate">PG</th>

                                                    <th class="py-2 px-1.5 text-center" title="Quintetto Base">5+</th>

                                                    <th class="py-2 px-1.5 text-center" title="Minuti">MIN</th>

                                                    <th class="py-2 px-1.5 text-center font-bold text-slate-800" title="Punti">PTS</th>

                                                    <th class="py-2 px-1.5 text-center" title="Tiri da 2 Realizzati">2P</th>

                                                    <th class="py-2 px-1.5 text-center" title="Tiri da 3 Realizzati">3P</th>

                                                    <th class="py-2 px-1.5 text-center" title="Tiri Liberi Realizzati/Tentati">TL</th>

                                                    <th class="py-2 px-1.5 text-center" title="Falli Fatti">FF</th>

                                                </tr>

                                            </thead>

                                            <tbody class="divide-y divide-slate-100">

                                                ${item.stats.playersList.map(p => `

                                                    <tr>

                                                        <td class="py-2 px-2 font-bold text-slate-400">${p.number}</td>

                                                        <td class="py-2 px-2 font-semibold text-slate-800 whitespace-nowrap">${p.name}</td>

                                                        <td class="py-2 px-1.5 text-center">${p.gp}</td>

                                                        <td class="py-2 px-1.5 text-center text-slate-500">${p.gs}</td>

                                                        <td class="py-2 px-1.5 text-center">${p.mpg}</td>

                                                        <td class="py-2 px-1.5 text-center font-bold text-orange-600">${p.ppg}</td>

                                                        <td class="py-2 px-1.5 text-center">${p.fg2m} <span class="text-[10px] text-slate-400">(${p.fg2pg})</span></td>

                                                        <td class="py-2 px-1.5 text-center">${p.fg3m} <span class="text-[10px] text-slate-400">(${p.fg3pg})</span></td>

                                                        <td class="py-2 px-1.5 text-center">${p.ftm}/${p.fta} <span class="text-[10px] text-slate-400">(${p.ftPct}%)</span></td>

                                                        <td class="py-2 px-1.5 text-center">${p.pfpg}</td>

                                                    </tr>

                                                `).join('')}

                                            </tbody>

                                        </table>

                                    </div>

                                </div>

                            `).join('')}

                        </div>



                        <!-- Precedenti Diretti -->

                        <div class="bg-white rounded-xl shadow-sm border border-slate-200 p-5">

                            <h4 class="font-bold text-sm text-slate-800 mb-3 flex items-center gap-2">

                                <i data-lucide="history" class="w-4 h-4 text-orange-600"></i>

                                <span>Precedenti Stagionali Diretti</span>

                            </h4>

                            ${h2h.length ? `

                                <div class="space-y-2">

                                    ${h2h.map(m => {

                                        const h = this.getTeamById(m.homeTeamId);

                                        const a = this.getTeamById(m.awayTeamId);

                                        return `

                                            <div onclick="app.openMatchModal('${m.id}')" class="p-3 bg-slate-50 hover:bg-orange-50 rounded-lg border border-slate-200 flex justify-between items-center cursor-pointer text-sm">

                                                <span>Giornata ${m.round} (${m.date}) • <strong>${h.name}</strong> vs <strong>${a.name}</strong></span>

                                                <span class="font-extrabold text-slate-900">${m.homeScore} - ${m.awayScore}</span>

                                            </div>

                                        `;

                                    }).join('')}

                                </div>

                            ` : '<p class="text-xs text-slate-500">Nessun precedente diretto disputato finora in questa stagione.</p>'}

                        </div>

                    </div>

                `;

            },



            // ==========================================

            // 5. MODALI: VISUALIZZAZIONE & MODIFICA TABELLINO

            // ==========================================

            openMatchModal(matchId) {

                this.selectedMatchId = matchId;

                this.isEditMatchMode = false;

                this.renderMatchModalContent();

                document.getElementById('modal-match').classList.remove('hidden');

                lucide.createIcons();

            },



            toggleEditMatchMode() {

                this.isEditMatchMode = !this.isEditMatchMode;

                this.renderMatchModalContent();

                lucide.createIcons();

            },



            renderMatchModalContent() {

                const match = this.data.matches.find(m => m.id === this.selectedMatchId);

                if (!match) return;



                const home = this.getTeamById(match.homeTeamId);

                const away = this.getTeamById(match.awayTeamId);



                document.getElementById('modal-match-badge').textContent = `Giornata ${match.round}`;

                document.getElementById('modal-match-date').textContent = `${match.date} • Ore ${match.time || '18:00'}`;



                const editBtn = document.getElementById('btn-edit-match-mode');

                editBtn.innerHTML = this.isEditMatchMode

                    ? `<i data-lucide="eye" class="w-3.5 h-3.5"></i><span>Torna a Visualizzazione</span>`

                    : `<i data-lucide="edit-3" class="w-3.5 h-3.5"></i><span>Modifica Tabellino</span>`;



                const body = document.getElementById('modal-match-body');



                if (this.isEditMatchMode) {

                    this.renderMatchEditor(body, match, home, away);

                    return;

                }



                // MODALITÀ VISUALIZZAZIONE TABELLINO

                const renderBoxTable = (team, rows) => {

                    if (!rows || rows.length === 0) {

                        return `

                            <div class="bg-slate-50 border border-dashed border-slate-300 rounded-xl p-6 text-center">

                                <p class="text-sm text-slate-500">Nessun tabellino individuale inserito per <strong>${team.name}</strong>.</p>

                                <button onclick="app.toggleEditMatchMode()" class="mt-3 px-4 py-2 bg-orange-600 text-white text-xs font-semibold rounded-lg hover:bg-orange-700">

                                    + Inserisci Tabellino Ora

                                </button>

                            </div>

                        `;

                    }



                    const tot = rows.reduce((acc, r) => ({

                        min: acc.min + Number(r.min || 0),

                        pts: acc.pts + Number(r.pts || 0),

                        fg2m: acc.fg2m + Number(r.fg2m || 0),

                        fg3m: acc.fg3m + Number(r.fg3m || 0),

                        ftm: acc.ftm + Number(r.ftm || 0),

                        fta: acc.fta + Number(r.fta || 0),

                        pf: acc.pf + Number(r.pf || 0)

                    }), { min:0, pts:0, fg2m:0, fg3m:0, ftm:0, fta:0, pf:0 });



                    return `

                        <div class="border border-slate-200 rounded-xl overflow-hidden">

                            <div class="px-4 py-2.5 text-white font-bold text-sm flex justify-between items-center" style="background-color: ${team.color}">

                                <span>${team.name}</span>

                                <span>Totale Punti: ${tot.pts}</span>

                            </div>

                            <div class="overflow-x-auto">

                                <table class="w-full text-xs text-left">

                                    <thead class="bg-slate-100 text-slate-600 uppercase font-semibold border-b border-slate-200">

                                        <tr>

                                            <th class="py-2.5 px-2.5 text-center">#</th>

                                            <th class="py-2.5 px-2.5">Giocatore</th>

                                            <th class="py-2.5 px-2 text-center">MIN</th>

                                            <th class="py-2.5 px-2 text-center font-bold text-slate-900 bg-orange-50">PTS</th>

                                            <th class="py-2.5 px-2 text-center">2P</th>

                                            <th class="py-2.5 px-2 text-center">3P</th>

                                            <th class="py-2.5 px-2 text-center">TL</th>

                                            <th class="py-2.5 px-2 text-center">FF</th>

                                        </tr>

                                    </thead>

                                    <tbody class="divide-y divide-slate-100">

                                        ${rows.map(r => `

                                            <tr class="hover:bg-slate-50 ${r.starter ? 'font-medium' : ''}">

                                                <td class="py-2 px-2.5 text-center text-slate-500 font-bold">${r.number}</td>

                                                <td class="py-2 px-2.5 text-slate-900">

                                                    ${r.name}

                                                    ${r.starter ? '<span class="ml-1 text-[10px] bg-slate-200 text-slate-700 px-1.5 py-0.2 rounded font-bold" title="Quintetto Base">5</span>' : ''}

                                                </td>

                                                <td class="py-2 px-2 text-center text-slate-600">${r.min}'</td>

                                                <td class="py-2 px-2 text-center font-extrabold text-orange-600 bg-orange-50/50">${r.pts}</td>

                                                <td class="py-2 px-2 text-center">${r.fg2m || 0}</td>

                                                <td class="py-2 px-2 text-center">${r.fg3m || 0}</td>

                                                <td class="py-2 px-2 text-center">${r.ftm || 0}/${r.fta || 0}</td>

                                                <td class="py-2 px-2 text-center">${r.pf || 0}</td>

                                            </tr>

                                        `).join('')}

                                    </tbody>

                                    <tfoot class="bg-slate-100 font-bold text-slate-800 border-t-2 border-slate-300">

                                        <tr>

                                            <td colspan="2" class="py-2.5 px-3 text-right uppercase text-[11px]">Totali Squadra</td>

                                            <td class="py-2.5 px-2 text-center">${tot.min}</td>

                                            <td class="py-2.5 px-2 text-center text-orange-600">${tot.pts}</td>

                                            <td class="py-2.5 px-2 text-center">${tot.fg2m}</td>

                                            <td class="py-2.5 px-2 text-center">${tot.fg3m}</td>

                                            <td class="py-2.5 px-2 text-center">${tot.ftm}/${tot.fta}</td>

                                            <td class="py-2.5 px-2 text-center">${tot.pf}</td>

                                        </tr>

                                    </tfoot>

                                </table>

                            </div>

                        </div>

                    `;

                };



                body.innerHTML = `

                    <div class="space-y-6">

                        <!-- Tabellone Risultato -->

                        <div class="bg-slate-900 text-white rounded-xl p-5 flex flex-col sm:flex-row items-center justify-around gap-4 text-center">

                            <div class="flex-1">

                                <span class="inline-block w-3 h-3 rounded-full mb-1" style="background-color:${home.color}"></span>

                                <h4 class="font-extrabold text-lg sm:text-xl">${home.name}</h4>

                                <span class="text-xs text-slate-400">Casa</span>

                            </div>

                            <div class="px-6 py-2 bg-slate-800 rounded-xl border border-slate-700">

                                <div class="text-3xl sm:text-4xl font-black tracking-tight text-orange-500">

                                    ${match.homeScore} <span class="text-slate-500 text-2xl">-</span> ${match.awayScore}

                                </div>

                                ${match.quarters ? `

                                    <div class="text-[11px] text-slate-400 mt-1 font-mono">

                                        Parziali: (${match.quarters.home.join('-')}) / (${match.quarters.away.join('-')})

                                    </div>

                                ` : ''}

                            </div>

                            <div class="flex-1">

                                <span class="inline-block w-3 h-3 rounded-full mb-1" style="background-color:${away.color}"></span>

                                <h4 class="font-extrabold text-lg sm:text-xl">${away.name}</h4>

                                <span class="text-xs text-slate-400">Ospiti</span>

                            </div>

                        </div>



                        <!-- Tabellini -->

                        <div class="space-y-6">

                            ${renderBoxTable(home, match.boxScore?.home || [])}

                            ${renderBoxTable(away, match.boxScore?.away || [])}

                        </div>

                    </div>

                `;

            },



            // ==========================================

            // 6. EDITOR TABELLINI & INSERIMENTO DA ROSTER

            // ==========================================

            renderMatchEditor(container, match, home, away) {

                const homeRows = (match.boxScore?.home && match.boxScore.home.length > 0)

                    ? match.boxScore.home

                    : [];



                const awayRows = (match.boxScore?.away && match.boxScore.away.length > 0)

                    ? match.boxScore.away

                    : [];



                const renderEditorTable = (side, team, rows) => {

                    const availablePlayers = this.getAvailablePlayersForTeam(team.id);

                    const existingKeys = new Set(rows.map(r => this.normalizePlayerKey(r.number, r.name)));

                    const remainingRoster = availablePlayers.filter(p => !existingKeys.has(this.normalizePlayerKey(p.number, p.name)));



                    return `

                        <div class="border border-slate-300 rounded-xl overflow-hidden bg-white">

                            <div class="px-4 py-3 text-white font-bold text-xs flex flex-col sm:flex-row sm:justify-between sm:items-center gap-2" style="background-color: ${team.color}">

                                <span class="text-sm">${team.name}</span>

                                <div class="flex flex-wrap items-center gap-2">

                                    <!-- Selettore Rapido Giocatori Roster -->

                                    <select id="roster-select-${side}" onchange="app.addRosterPlayerToEditor('${side}', this.value); this.value='';" class="bg-white text-slate-800 px-2.5 py-1.5 rounded text-xs font-semibold outline-none shadow-sm cursor-pointer max-w-[230px]">

                                        <option value="">+ Seleziona da Roster (${remainingRoster.length})...</option>

                                        ${remainingRoster.map(p => `

                                            <option value="${encodeURIComponent(JSON.stringify({ number: p.number, name: p.name }))}">#${p.number} - ${p.name}</option>

                                        `).join('')}

                                    </select>

                                    <!-- Pulsante Giocatore Nuovo Manuale -->

                                    <button type="button" onclick="app.addEditorRow('${side}')" class="bg-black/30 hover:bg-black/50 text-white px-2.5 py-1.5 rounded text-xs font-semibold flex items-center gap-1 transition">

                                        <i data-lucide="user-plus" class="w-3.5 h-3.5"></i>

                                        <span>+ Nuovo</span>

                                    </button>

                                </div>

                            </div>

                            <div class="overflow-x-auto">

                                <table class="w-full text-xs">

                                    <thead class="bg-slate-100 text-slate-600 uppercase font-semibold border-b border-slate-200">

                                        <tr>

                                            <th class="p-1.5 w-14 text-center" title="Numero Maglia (es. 0, 00, 12)">#</th>

                                            <th class="p-1.5 min-w-[140px]">Giocatore</th>

                                            <th class="p-1.5 w-10 text-center" title="Quintetto Base">5+</th>

                                            <th class="p-1.5 w-12 text-center">MIN</th>

                                            <th class="p-1.5 w-14 text-center bg-orange-50 text-orange-800">PTS</th>

                                            <th class="p-1.5 w-12 text-center" title="Tiri da 2 Realizzati">2P</th>

                                            <th class="p-1.5 w-12 text-center" title="Tiri da 3 Realizzati">3P</th>

                                            <th class="p-1.5 w-12 text-center" title="Tiri Liberi Realizzati">TL R</th>

                                            <th class="p-1.5 w-12 text-center" title="Tiri Liberi Tentati">TL T</th>

                                            <th class="p-1.5 w-12 text-center" title="Falli Fatti">FF</th>

                                            <th class="p-1.5 w-8"></th>

                                        </tr>

                                    </thead>

                                    <tbody id="editor-tbody-${side}" class="divide-y divide-slate-100">

                                        ${rows.length > 0 ? rows.map(r => this.getEditorRowHTML(r)).join('') : `

                                            <tr class="empty-placeholder">

                                                <td colspan="11" class="p-4 text-center text-xs text-slate-400">

                                                    Nessun giocatore inserito. Usa <strong>"+ Seleziona da Roster"</strong> per aggiungere rapidamente i giocatori o <strong>"+ Nuovo"</strong> per inserirne uno manualmente.

                                                </td>

                                            </tr>

                                        `}

                                    </tbody>

                                </table>

                            </div>

                        </div>

                    `;

                };



                container.innerHTML = `

                    <form id="form-edit-boxscore" onsubmit="app.saveBoxScoreEdit(event)" class="space-y-6">

                        <div class="bg-slate-100 p-4 rounded-xl border border-slate-200 grid grid-cols-2 sm:grid-cols-4 gap-4 items-center">

                            <div>

                                <label class="block text-xs font-bold text-slate-500 uppercase">Punti ${home.shortName}</label>

                                <input type="number" id="edit-home-score" value="${match.homeScore}" required class="w-full mt-1 border border-slate-300 rounded-lg px-3 py-2 font-extrabold text-lg text-slate-900">

                            </div>

                            <div>

                                <label class="block text-xs font-bold text-slate-500 uppercase">Punti ${away.shortName}</label>

                                <input type="number" id="edit-away-score" value="${match.awayScore}" required class="w-full mt-1 border border-slate-300 rounded-lg px-3 py-2 font-extrabold text-lg text-slate-900">

                            </div>

                            <div>

                                <label class="block text-xs font-bold text-slate-500 uppercase">Data Partita</label>

                                <input type="date" id="edit-match-date" value="${match.date}" required class="w-full mt-1 border border-slate-300 rounded-lg px-3 py-2 text-sm">

                            </div>

                            <div class="flex items-end h-full">

                                <button type="button" onclick="app.autoSumScores()" class="w-full bg-slate-700 hover:bg-slate-800 text-white py-2.5 px-3 rounded-lg text-xs font-semibold transition">

                                    Calcola Punti da Giocatori

                                </button>

                            </div>

                        </div>



                        <div class="space-y-6">

                            ${renderEditorTable('home', home, homeRows)}

                            ${renderEditorTable('away', away, awayRows)}

                        </div>



                        <div class="flex justify-end space-x-3 pt-4 border-t border-slate-200">

                            <button type="button" onclick="app.toggleEditMatchMode()" class="px-4 py-2 text-sm text-slate-600 hover:bg-slate-100 rounded-lg">Annulla</button>

                            <button type="submit" class="px-6 py-2.5 text-sm bg-emerald-600 hover:bg-emerald-700 text-white font-bold rounded-lg shadow-lg flex items-center gap-2">

                                <i data-lucide="save" class="w-4 h-4"></i>

                                <span>Salva Tabellino Ufficiale</span>

                            </button>

                        </div>

                    </form>

                `;

            },



            getEditorRowHTML(r = {}) {

                const numStr = String(r.number ?? '').trim();

                return `

                    <tr class="editor-player-row">

                        <td class="p-1"><input type="text" maxlength="3" placeholder="00" class="inp-num w-full border border-slate-300 rounded px-1 py-1 text-center font-bold" value="${numStr}"></td>

                        <td class="p-1"><input type="text" class="inp-name w-full border border-slate-300 rounded px-1.5 py-1 font-medium" value="${r.name || ''}" placeholder="Cognome Nome"></td>

                        <td class="p-1 text-center"><input type="checkbox" class="inp-starter" ${r.starter ? 'checked' : ''}></td>

                        <td class="p-1"><input type="number" class="inp-min w-full border border-slate-300 rounded px-1 py-1 text-center" value="${r.min ?? 0}"></td>

                        <td class="p-1"><input type="number" class="inp-pts w-full border border-orange-300 bg-orange-50/50 rounded px-1 py-1 text-center font-bold text-orange-700" value="${r.pts ?? 0}"></td>

                        <td class="p-1"><input type="number" class="inp-fg2m w-full border border-slate-300 rounded px-1 py-1 text-center" value="${r.fg2m ?? 0}"></td>

                        <td class="p-1"><input type="number" class="inp-fg3m w-full border border-slate-300 rounded px-1 py-1 text-center" value="${r.fg3m ?? 0}"></td>

                        <td class="p-1"><input type="number" class="inp-ftm w-full border border-slate-300 rounded px-1 py-1 text-center" value="${r.ftm ?? 0}"></td>

                        <td class="p-1"><input type="number" class="inp-fta w-full border border-slate-300 rounded px-1 py-1 text-center" value="${r.fta ?? 0}"></td>

                        <td class="p-1"><input type="number" class="inp-pf w-full border border-slate-300 rounded px-1 py-1 text-center" value="${r.pf ?? 0}"></td>

                        <td class="p-1 text-center"><button type="button" onclick="this.closest('tr').remove()" class="text-red-400 hover:text-red-600 font-bold">×</button></td>

                    </tr>

                `;

            },



            addEditorRow(side, prefillData = null) {

                const tbody = document.getElementById(`editor-tbody-${side}`);

                if (!tbody) return;

                const placeholder = tbody.querySelector('.empty-placeholder');

                if (placeholder) placeholder.remove();

                tbody.insertAdjacentHTML('beforeend', this.getEditorRowHTML(prefillData || { number: "", name: "", starter: false, min: 0, pts: 0, fg2m: 0, fg3m: 0, ftm: 0, fta: 0, pf: 0 }));

            },



            addRosterPlayerToEditor(side, encodedValue) {

                if (!encodedValue) return;

                try {

                    const playerObj = JSON.parse(decodeURIComponent(encodedValue));

                    this.addEditorRow(side, {

                        number: String(playerObj.number ?? '').trim(),

                        name: playerObj.name,

                        starter: false,

                        min: 0, pts: 0, fg2m: 0, fg3m: 0, ftm: 0, fta: 0, pf: 0

                    });

                    // Rimuove l'opzione appena selezionata dalla tendina per evitare doppioni

                    const selectEl = document.getElementById(`roster-select-${side}`);

                    if (selectEl) {

                        const opt = Array.from(selectEl.options).find(o => o.value === encodedValue);

                        if (opt) opt.remove();

                    }

                } catch (e) {

                    console.error("Errore aggiunta giocatore da roster", e);

                }

            },



            autoSumScores() {

                const sumSide = (side) => {

                    let tot = 0;

                    document.querySelectorAll(`#editor-tbody-${side} .inp-pts`).forEach(inp => {

                        tot += Number(inp.value || 0);

                    });

                    return tot;

                };

                document.getElementById('edit-home-score').value = sumSide('home');

                document.getElementById('edit-away-score').value = sumSide('away');

                this.showToast("Punteggi totali ricalcolati dai giocatori!", "info");

            },



            saveBoxScoreEdit(e) {

                e.preventDefault();

                const match = this.data.matches.find(m => m.id === this.selectedMatchId);

                if (!match) return;



                const parseSide = (side) => {

                    const rows = [];

                    document.querySelectorAll(`#editor-tbody-${side} .editor-player-row`).forEach(tr => {

                        const name = tr.querySelector('.inp-name').value.trim();

                        if (!name) return;

                        const numStr = String(tr.querySelector('.inp-num').value ?? '').trim();

                        rows.push({

                            number: numStr,

                            name: name,

                            starter: tr.querySelector('.inp-starter').checked,

                            min: Number(tr.querySelector('.inp-min').value || 0),

                            pts: Number(tr.querySelector('.inp-pts').value || 0),

                            fg2m: Number(tr.querySelector('.inp-fg2m').value || 0),

                            fg2a: Number(tr.querySelector('.inp-fg2m').value || 0),

                            fg3m: Number(tr.querySelector('.inp-fg3m').value || 0),

                            fg3a: Number(tr.querySelector('.inp-fg3m').value || 0),

                            ftm: Number(tr.querySelector('.inp-ftm').value || 0),

                            fta: Number(tr.querySelector('.inp-fta').value || 0),

                            pf: Number(tr.querySelector('.inp-pf').value || 0)

                        });

                    });

                    return rows;

                };



                match.homeScore = Number(document.getElementById('edit-home-score').value || 0);

                match.awayScore = Number(document.getElementById('edit-away-score').value || 0);

                match.date = document.getElementById('edit-match-date').value;

                match.boxScore = {

                    home: parseSide('home'),

                    away: parseSide('away')

                };



                // Aggiorna automaticamente il roster delle squadre se sono stati aggiunti giocatori nuovi nel tabellino

                const syncNewPlayersToRoster = (teamId, boxRows) => {

                    const team = this.getTeamById(teamId);

                    if (!team || !team.roster) return;

                    boxRows.forEach(r => {

                        const exists = team.roster.some(p => this.normalizePlayerKey(p.number, p.name) === this.normalizePlayerKey(r.number, r.name));

                        if (!exists) {

                            team.roster.push({

                                id: `${teamId}_${Date.now()}_${Math.random().toString(36).substr(2, 4)}`,

                                number: String(r.number ?? '').trim(),

                                name: r.name,

                                role: "N/D",

                                birth: 2000,

                                height: 195

                            });

                        }

                    });

                };

                syncNewPlayersToRoster(match.homeTeamId, match.boxScore.home);

                syncNewPlayersToRoster(match.awayTeamId, match.boxScore.away);



                this.saveData();

                this.isEditMatchMode = false;

                this.renderMatchModalContent();

                lucide.createIcons();

                this.showToast("Tabellino e classifica aggiornati con successo!");

                this.navigate(this.currentView);

            },



            // ==========================================

            // 7. NUOVA PARTITA & NUOVO GIOCATORE

            // ==========================================

            openNewMatchModal() {

                const body = document.getElementById('modal-match-form-body');

                const nextRound = Math.max(...this.data.matches.map(m => m.round), 0) + 1;

                body.innerHTML = `

                    <form onsubmit="app.createNewMatch(event)" class="space-y-4">

                        <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">

                            <div>

                                <label class="block text-xs font-bold text-slate-600 uppercase mb-1">Giornata *</label>

                                <input type="number" id="new-match-round" value="${nextRound}" min="1" required class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">

                            </div>

                            <div>

                                <label class="block text-xs font-bold text-slate-600 uppercase mb-1">Data *</label>

                                <input type="date" id="new-match-date" value="${new Date().toISOString().split('T')[0]}" required class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">

                            </div>

                            <div>

                                <label class="block text-xs font-bold text-slate-600 uppercase mb-1">Ora</label>

                                <input type="time" id="new-match-time" value="18:00" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm">

                            </div>

                        </div>

                        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4 bg-slate-50 p-4 rounded-xl border border-slate-200">

                            <div>

                                <label class="block text-xs font-bold text-slate-600 uppercase mb-1">Squadra Casa *</label>

                                <select id="new-match-home" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm font-semibold">

                                    ${this.data.teams.map((t, i) => `<option value="${t.id}" ${i===0?'selected':''}>${t.name}</option>`).join('')}

                                </select>

                                <label class="block text-xs font-bold text-slate-600 uppercase mt-3 mb-1">Punti Casa *</label>

                                <input type="number" id="new-match-home-score" value="0" min="0" required class="w-full border border-slate-300 rounded-lg px-3 py-2 text-base font-bold">

                            </div>

                            <div>

                                <label class="block text-xs font-bold text-slate-600 uppercase mb-1">Squadra Ospite *</label>

                                <select id="new-match-away" class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm font-semibold">

                                    ${this.data.teams.map((t, i) => `<option value="${t.id}" ${i===1?'selected':''}>${t.name}</option>`).join('')}

                                </select>

                                <label class="block text-xs font-bold text-slate-600 uppercase mt-3 mb-1">Punti Ospite *</label>

                                <input type="number" id="new-match-away-score" value="0" min="0" required class="w-full border border-slate-300 rounded-lg px-3 py-2 text-base font-bold">

                            </div>

                        </div>

                        <p class="text-xs text-slate-500">Dopo aver salvato il risultato base, si aprirà automaticamente l'editor per inserire i tabellini individuali dei giocatori (selezionabili rapidamente dal roster).</p>

                        <div class="flex justify-end space-x-2 pt-2">

                            <button type="button" onclick="app.closeModal('modal-match-form')" class="px-4 py-2 text-sm text-slate-600 hover:bg-slate-100 rounded-lg">Annulla</button>

                            <button type="submit" class="px-5 py-2 text-sm bg-orange-600 hover:bg-orange-700 text-white font-bold rounded-lg shadow">Crea e Compila Tabellino →</button>

                        </div>

                    </form>

                `;

                document.getElementById('modal-match-form').classList.remove('hidden');

                lucide.createIcons();

            },



            createNewMatch(e) {

                e.preventDefault();

                const homeId = document.getElementById('new-match-home').value;

                const awayId = document.getElementById('new-match-away').value;

                if (homeId === awayId) {

                    alert("La squadra di casa e la squadra ospite devono essere diverse!");

                    return;

                }



                const newId = "m_" + Date.now();

                const newMatch = {

                    id: newId,

                    round: Number(document.getElementById('new-match-round').value),

                    date: document.getElementById('new-match-date').value,

                    time: document.getElementById('new-match-time').value,

                    homeTeamId: homeId,

                    awayTeamId: awayId,

                    homeScore: Number(document.getElementById('new-match-home-score').value),

                    awayScore: Number(document.getElementById('new-match-away-score').value),

                    boxScore: { home: [], away: [] }

                };



                this.data.matches.push(newMatch);

                this.saveData();

                this.closeModal('modal-match-form');

                this.navigate(this.currentView);



                // Apre subito in modalità modifica tabellino

                this.selectedMatchId = newId;

                this.isEditMatchMode = true;

                this.renderMatchModalContent();

                document.getElementById('modal-match').classList.remove('hidden');

                lucide.createIcons();

            },



            openAddPlayerModal(teamId) {

                document.getElementById('player-team-id').value = teamId;

                document.getElementById('form-add-player').reset();

                document.getElementById('modal-player-form').classList.remove('hidden');

            },



            saveNewPlayer(e) {

                e.preventDefault();

                const teamId = document.getElementById('player-team-id').value;

                const team = this.getTeamById(teamId);

                if (!team) return;



                const numStr = String(document.getElementById('player-number').value ?? '').trim();



                team.roster.push({

                    id: `${teamId}_${Date.now()}`,

                    number: numStr,

                    name: document.getElementById('player-name').value.trim(),

                    role: document.getElementById('player-role').value,

                    birth: Number(document.getElementById('player-birth').value),

                    height: Number(document.getElementById('player-height').value)

                });



                this.saveData();

                this.closeModal('modal-player-form');

                this.showToast("Giocatore aggiunto al roster!");

                this.navigate('team-detail', teamId);

            },



            closeModal(modalId) {

                document.getElementById(modalId).classList.add('hidden');

            },



            // ==========================================

            // 8. ESPORTAZIONE & IMPORTAZIONE BACKUP JSON

            // ==========================================

            exportData() {

                const dataStr = JSON.stringify(this.data, null, 2);

                const blob = new Blob([dataStr], { type: "application/json" });

                const url = URL.createObjectURL(blob);

                const a = document.createElement('a');

                a.href = url;

                a.download = `serieB_interregionale_sud_backup_${new Date().toISOString().slice(0,10)}.json`;

                a.click();

                URL.revokeObjectURL(url);

                this.showToast("Backup JSON esportato!");

            },



            openImportModal() {

                document.getElementById('import-json-text').value = '';

                document.getElementById('modal-import').classList.remove('hidden');

            },



            handleFileUpload(event) {

                const file = event.target.files[0];

                if (!file) return;

                const reader = new FileReader();

                reader.onload = (e) => {

                    document.getElementById('import-json-text').value = e.target.result;

                };

                reader.readAsText(file);

            },



            processImport() {

                const raw = document.getElementById('import-json-text').value.trim();

                if (!raw) return;

                try {

                    const parsed = JSON.parse(raw);

                    if (!parsed.teams || !parsed.matches) throw new Error("Formato non valido");

                    this.data = parsed;

                    this.saveData();

                    this.closeModal('modal-import');

                    this.showToast("Dati importati con successo!");

                    this.navigate('dashboard');

                } catch (err) {

                    alert("Errore nel file JSON: assicurati che sia un backup valido.");

                }

            }

        };



        // Avvio applicazione al caricamento DOM

        document.addEventListener('DOMContentLoaded', () => {

            app.init();

        });

    </script>

</body>

</html>

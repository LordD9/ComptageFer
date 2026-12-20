import json

from comptagefer.affichage import NAV_STYLE, navigation_html
from comptagefer.materiel import FORMATIONS, VOITURES_MAX, libelles


PAGE = """<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ComptagesFer</title>
<style>
  :root { color-scheme: light; }
  body { margin: 0; font: 18px/1.35 system-ui, sans-serif; background: #f4f1ea; color: #1c1915; }
  main { max-width: 32rem; margin: 0 auto; padding: 1rem 1rem 3rem; }
  h1 { font-size: 1.6rem; margin: 0 0 0.25rem; }
  p.hint { color: #5c564c; margin: 0 0 1rem; }
  label { display: block; font-weight: 650; margin: 1rem 0 0.4rem; }
  input, button, select { font: inherit; }
  input[type="search"], input[type="number"], input[type="text"], input[type="date"], select {
    width: 100%; box-sizing: border-box; min-height: 3.2rem; padding: 0.6rem 0.8rem;
    border: 1px solid #c9c1b4; border-radius: 0.8rem; background: #fff;
  }
  button { min-height: 3.2rem; border: 0; border-radius: 0.8rem; padding: 0.7rem 1rem; background: #1c1915; color: #fff; }
  button.ghost { background: #fff; color: #1c1915; border: 1px solid #c9c1b4; }
  .choices { display: flex; flex-direction: column; gap: 0.5rem; margin-top: 0.6rem; }
  .choices button, .train { text-align: left; background: #fff; color: #1c1915; border: 1px solid #c9c1b4; }
  #rames-schema { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.5rem; }
  #rames-schema .rame-box { min-width: 0; padding: 0.5rem 0.25rem; text-align: center; }
  #rames-schema .rame-box[aria-pressed="true"] { outline: 3px solid #205c42; outline-offset: 1px; }
  #rames-schema svg { display: block; width: 100%; height: auto; }
  #rames-schema .rame-position { display: block; font-size: 0.78rem; line-height: 1.2; }
  @media (max-width: 360px) { #rames-schema { grid-template-columns: 1fr; } }
  .train strong { display: block; font-size: 1.5rem; }
  .autre-jour { background: #fff; border: 1px solid #c9c1b4; border-radius: 0.8rem; padding: 0.7rem 0.8rem; margin-top: 0.6rem; }
  .autre-jour label { font-weight: 600; }
  .jour-row { display: flex; gap: 0.5rem; margin-top: 0.4rem; }
  .jour-row input { flex: 1; min-width: 0; }
  .chip { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; background: #fff; border-radius: 0.8rem; padding: 0.7rem 0.8rem; margin-top: 0.6rem; }
  .hidden { display: none; }
  .status { font-size: 0.95rem; color: #5c564c; }
  .bad { color: #8a2b1b; }
  .counter { position: relative; display: block; margin-top: 0.6rem; }
  .counter.hidden { display: none; }
  .counter-row { display: flex; align-items: center; gap: 0.6rem; margin-top: 0.6rem; }
  .counter-row button { flex: 1; min-height: 3.6rem; font-size: 1.1rem; }
  .counter-entry label { flex: 1; }
  .counter-entry input { flex: 1; min-width: 3rem; width: 3rem; }
  .counter-entry #count-display { flex: 0 0 3rem; font: 1.8rem/1 system-ui, sans-serif; text-align: center; }
  #count-display.saut { animation: saut 240ms ease-out; }
  .bulle {
    position: absolute; z-index: 2; pointer-events: none; white-space: nowrap;
    font: 700 1.3rem/1 system-ui, sans-serif; color: #1c1915; background: #fff;
    border: 1px solid #c9c1b4; border-radius: 2rem; padding: 0.4rem 0.8rem;
    transform: translateX(-50%); animation: bulle 900ms ease-out forwards;
  }
  .bulle.retour { background: #8a2b1b; border-color: #8a2b1b; color: #fff; }
  @keyframes bulle {
    0% { opacity: 0; transform: translateX(-50%) translateY(0) scale(0.7); }
    25% { opacity: 1; transform: translateX(-50%) translateY(-0.7rem) scale(1.12); }
    100% { opacity: 0; transform: translateX(-50%) translateY(-3.4rem) scale(0.9); }
  }
  #count-display.saut { animation: saut 240ms ease-out; }
  @keyframes saut { 45% { transform: scale(1.3); } }
  @media (prefers-reduced-motion: reduce) {
    /* Le retour visuel reste, il ne bouge plus. On ne supprime pas le retour
       visuel parce qu'on a coupé l'animation : c'est lui qui dit à l'usager que
       l'appui est passé. */
    .bulle { animation: none; opacity: 1; }
    #count-display.saut { animation: none; }
  }
</style>
</head>
<body>
<main>
  <h1>ComptagesFer</h1>
  <p class="hint">Choisissez un train courant ou passé, puis comptez. Le temps réel n'est consulté que pour les trains courants.</p>
  <section id="origin-step">
    <p class="hint">Indiquer les gares <strong>du trajet compté</strong>, et non pas celles de la ligne.</p>
    <label for="origin-q">Origine</label>
    <input id="origin-q" type="search" enterkeyhint="search" autocomplete="off" placeholder="Gare de départ du comptage">
    <div id="origin-list" class="choices"></div>
    <button class="ghost" id="near" type="button">Gare la plus proche</button>
  </section>
  <section id="destination-step" class="hidden">
    <div class="chip"><span id="origin-chip"></span><button class="ghost" id="change-origin" type="button">Changer</button></div>
    <label for="destination-q">Destination</label>
    <input id="destination-q" type="search" enterkeyhint="search" autocomplete="off" placeholder="Gare d'arrivée du comptage">
    <div id="destination-list" class="choices"></div>
  </section>
  <section id="train-step" class="hidden">
    <div class="chip"><span id="od-chip"></span><button class="ghost" id="change-od" type="button">Changer</button></div>
    <div id="historical-picker" class="autre-jour">
      <label for="historical-day">Un train d'un autre jour&nbsp;?</label>
      <div class="jour-row">
        <input id="historical-day" type="date" required>
        <button id="historical-search" type="button">Voir les trains du jour</button>
      </div>
      <p class="hint">Toute la journée choisie, dans les 15 derniers jours. Horaires théoriques&nbsp;: le temps réel passé est inconnu.</p>
      <p id="historical-error" class="bad" role="status"></p>
      <button class="ghost hidden" id="historical-back" type="button">Revenir aux trains de maintenant</button>
      <div id="historical-trains" class="choices"></div>
    </div>
    <div id="now-trains">
      <p class="hint" id="window-hint"><strong>Trains de maintenant</strong>&nbsp;: départs de <span id="window-start">2 h avant</span> à <span id="window-end">2 h après</span>, soit une fenêtre de 4&nbsp;heures autour de l'heure actuelle. TER, car, Intercités, TGV, RER et Transilien. Le retard et la suppression viennent du flux, quand le réseau les publie, trains franciliens compris&nbsp;; sinon le train reste « programmé ».</p>
      <div id="trains" class="choices"></div>
    </div>
    <button class="ghost" id="missing" type="button">Mon train n'est pas dans la liste</button>
    <p id="missing-error" class="bad" role="status"></p>
  </section>
  <section id="materiel-step" class="hidden">
    <div class="chip"><span id="mode-chip"></span><button class="ghost" id="change-mode" type="button">Changer</button></div>
    <div id="composition-choices" class="choices">
      <p>Composition du train</p>
      <button id="compo-US" type="button">Un seul train (US)</button>
      <button id="compo-UM2" type="button">Deux trains (UM2)</button>
      <button id="compo-UM3" type="button">Trois trains (UM3)</button>
      <button class="ghost" id="compo-none" type="button">Je ne sais pas</button>
    </div>
    <div id="compte-zone" class="hidden">
      <p>Rames à compter</p>
      <div id="rames-schema" class="choices hidden"></div>
      <button class="ghost" id="rames-tout" type="button">Tout le train</button>
      <button class="ghost" id="rames-aucune" type="button">Aucune rame</button>
    </div>
    <div id="echelle-zone" class="hidden">
      <label for="nb-voitures">Voitures par rame (facultatif)</label>
      <input id="nb-voitures" type="number" inputmode="numeric" min="1" max="{VOITURES_MAX}" step="1" placeholder="ex. 5">
      <p class="hint">Avec ce nombre, le comptage se fait voiture par voiture, et vous pouvez passer les voitures que vous ne comptez pas.</p>
    </div>
    <p id="rames-error" class="bad" role="status" hidden></p>
    <p><button id="materiel-next" type="button">Passer au comptage</button></p>
    <p><button class="ghost" id="materiel-ouvrir" type="button" aria-expanded="false" aria-controls="materiel-bloc">Préciser le matériel roulant</button></p>
    <div id="materiel-bloc" class="hidden">
      <label for="materiel-q">Matériel roulant (facultatif)</label>
      <input id="materiel-q" type="text" list="materiels" autocomplete="off" placeholder="Rechercher une formation">
      <datalist id="materiels">{MATERIEL_OPTIONS}</datalist>
      <div id="materiel-list" class="choices"></div>
      <p id="formation-resume" class="status"></p>
      <button class="ghost" id="materiel-clear" type="button">Aucun matériel / je ne sais pas</button>
      <p><button id="materiel-compter" type="button">Passer au comptage</button></p>
    </div>
    <p><button class="ghost" id="materiel-back" type="button">Retour</button></p>
  </section>
  <section id="comptage-step" class="hidden">
    <div class="chip"><button class="ghost" id="change-train-count" type="button">Changer de train</button></div>
    <div id="count-modes" class="choices">
      <button id="mode-unique" type="button">Comptage unique</button>
      <button id="mode-rame" type="button" class="hidden">Comptage par rame</button>
      <button id="mode-snake" type="button">Serpent de charge</button>
    </div>
    <p id="pad-label" class="hint">Voyageurs dans le train</p>
    <div id="voitures-schema" class="choices hidden"></div>
    <p><button class="ghost hidden" id="voiture-prev" type="button">Précédent</button>
       <button class="hidden" id="voiture-next" type="button">Suivant</button></p>
    <p><button class="ghost hidden" id="voiture-skip" type="button">Je ne compte pas cette voiture</button></p>
    <div class="counter" id="counter">
      <p class="hint" id="counter-aide">Les boutons s'additionnent au total affiché. Comptez en marchant dans le train&nbsp;: +1 pour une personne, +5, +10 ou +20 pour un groupe que vous voyez d'un coup d'œil. −1 et −10 corrigent une erreur. Vous pouvez aussi taper le nombre directement.</p>
      <div class="counter-row"><button type="button" id="plus1">+1</button><button type="button" id="plus5">+5</button>
      <button type="button" id="plus10">+10</button><button type="button" id="plus20">+20</button></div>
      <div class="counter-row counter-entry"><label for="passengers">Nombre de voyageurs</label>
      <input id="passengers" type="number" inputmode="numeric" min="0" step="1" placeholder="0" aria-label="Nombre de voyageurs">
      <span id="count-display" aria-live="polite">0</span></div>
      <div class="counter-row"><button type="button" id="minus">−1</button><button type="button" id="minus10">−10</button></div>
    </div>
    <p id="plausibilite" class="status" role="status" hidden></p>
    <p><button id="count-next" type="button">Suivant</button></p>
    <p class="hint">Le serpent : un compte portes fermées, puis montées et descentes à chaque arrêt, jusqu'à votre descente.</p>
    <p class="hint">Rappel&nbsp;: les gares choisies plus haut sont celles du <strong>comptage</strong>.</p>
  </section>
  <section id="snake-step" class="hidden">
    <div class="chip"><span id="snake-chip"></span><button class="ghost" id="snake-back" type="button">Retour</button></div>
    <p id="snake-title"></p>
    <p id="snake-resume" class="status"></p>
    <p id="snake-drop-wrap" class="hidden"><button class="ghost" id="snake-drop" type="button">Abandonner la reprise</button></p>
    <div id="snake-fields"></div>
    <p id="snake-load" class="status"></p>
    <p><button id="snake-next" type="button">Suivant</button></p>
    <p id="snake-error" class="bad"></p>
  </section>
  <section id="form-step" class="hidden">
    <div class="chip"><span id="train-chip"></span><button class="ghost" id="change-train" type="button">Changer</button></div>
    <p class="hint">Ce compte vaut pour l'interstation entre <span id="od-rappel"></span>. En gare, sans monter dans le train&nbsp;: comptez à partir de la dernière gare desservie avant le terminus ou de la première gare desservie après l'origine du trajet compté, et non pas celles de la ligne.</p>
    <fieldset id="representativite-zone" class="hidden">
      <legend>Des voitures n'ont pas été comptées. Les voitures comptées, par rapport aux autres&nbsp;:</legend>
      <label><input type="radio" name="representativite" value="representative"> Représentatives</label>
      <label><input type="radio" name="representativite" value="moins"> Moins fréquentées</label>
      <label><input type="radio" name="representativite" value="plus"> Plus fréquentées</label>
    </fieldset>
    <label for="reliability">Fiabilité du compte, de 0 à 100</label>
    <input id="reliability" type="number" inputmode="numeric" min="0" max="100" step="1" value="80">
    <details>
      <summary>Indicateurs, pseudo, commentaire</summary>
      <label for="standing">Estimation de la part de gens debout</label>
      <input id="standing" type="number" inputmode="numeric" min="0" max="100" placeholder="0 à 100">
      <label for="seats">Part de places assises restantes</label>
      <input id="seats" type="number" inputmode="numeric" min="0" max="100" placeholder="0 à 100">
      <label for="imbalance">Écart de charge entre les voitures</label>
      <input id="imbalance" type="number" inputmode="numeric" min="0" max="100" placeholder="0 à 100">
      <label for="pseudo">Pseudo (facultatif)</label>
      <input id="pseudo" type="text" maxlength="40" autocomplete="nickname">
      <label for="comment">Commentaire, publié dans le CSV</label>
      <input id="comment" type="text" maxlength="280">
    </details>
    <p><button id="send" type="button">Enregistrer le comptage</button></p>
    <p id="error" class="bad"></p>
  </section>
  <section id="done-step" class="hidden">
    <h2>C'est noté.</h2>
    <p class="hint">Le comptage est gardé. Merci.</p>
    <button id="again" type="button">Un autre comptage</button>
  </section>
</main>
<script src="/offline.js"></script>
<script>
const state = { origin: null, destination: null, trip: null, trains: [], passengers: 0, material: null, composition: "", selectedRames: [], voitures: [], rames: [], passees: new Set(), isHistorical: false, observedAt: null, pad: { kind: "unique", rame: null, position: null } };
const $ = (id) => document.getElementById(id);
// Les étapes se listent ici à la main depuis l'ajout du serpent : mode-step
// et snake-step manquaient, donc choisir un train masquait toutes les
// sections et l'utilisateur restait sur un écran vide. On prend le DOM comme
// source de vérité, plus besoin d'entretenir la liste.
function show(id) {
  for (const step of document.querySelectorAll("main > section")) {
    step.classList.toggle("hidden", step.id !== id);
  }
}
function clientId() {
  let value = localStorage.getItem("comptagefer-client");
  if (!value) {
    value = newId();
    localStorage.setItem("comptagefer-client", value);
  }
  return value;
}
async function search(query, target) {
  target.replaceChildren();
  if (query.trim().length < 2) return;
  const response = await fetch("/api/stops?q=" + encodeURIComponent(query));
  const stops = await response.json();
  for (const stop of stops) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = stop.name;
    button.onclick = () => chooseStop(target.id, stop);
    target.appendChild(button);
  }
}
function chooseStop(listId, stop) {
  if (listId === "origin-list") {
    state.origin = stop;
    $("origin-chip").textContent = stop.name;
    show("destination-step");
    $("destination-q").focus();
  } else {
    state.destination = stop;
    $("od-chip").textContent = state.origin.name + " → " + stop.name;
    loadTrains();
  }
}
function formatTrain(train, historical = false) {
  const time = new Date(train.departure_time).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  const kind = train.kind ? " · " + train.kind : "";
  if (historical) return time + kind + " · horaire théorique · temps réel inconnu";
  if (train.etat === "supprimé" || train.status === "CANCELED") return time + kind + " · supprimé";
  if (train.delay_seconds) {
    const minutes = Math.round(train.delay_seconds / 60);
    return time + kind + " · " + (minutes > 0 ? "+" : "") + minutes + " min";
  }
  return time + kind + " · " + (train.etat || "à l'heure");
}
function chooseTrain(train, historical) {
  state.trip = train;
  state.isHistorical = historical;
  state.observedAt = historical ? train.departure_time : null;
  state.photo = snapshot(train);
  const label = formatTrain(train, historical);
  $("mode-chip").textContent = label;
  $("train-chip").textContent = label;
  show("materiel-step");
}
let historicalRequest = 0;
async function loadTrains() {
  historicalRequest += 1;
  $("historical-trains").replaceChildren();
  $("historical-error").textContent = "";
  state.isHistorical = false;
  state.observedAt = null;
  $("historical-back").classList.add("hidden");
  $("now-trains").classList.remove("hidden");
  setHistoricalBounds();
  show("train-step");
  $("trains").textContent = "Recherche…";
  const now = new Date();
  const heure = (date) => date.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  $("window-start").textContent = heure(new Date(now.getTime() - 2 * 3600000));
  $("window-end").textContent = heure(new Date(now.getTime() + 2 * 3600000));
  const at = now.toISOString();
  const url = "/api/trips?from=" + encodeURIComponent(state.origin.stop_id)
    + "&to=" + encodeURIComponent(state.destination.stop_id)
    + "&at=" + encodeURIComponent(at);
  let response;
  try {
    response = await fetch(url);
  } catch (error) {
    $("trains").textContent = "Le choix du train demande le réseau.";
    return;
  }
  if (!response.ok) {
    $("trains").textContent = "Le choix du train demande le réseau.";
    return;
  }
  state.trains = await response.json();
  $("trains").replaceChildren();
  if (!state.trains.length) {
    $("trains").textContent = "Aucun train sur cette origine-destination entre " + $("window-start").textContent + " et " + $("window-end").textContent + " (fenêtre de 4 heures). Choisissez un autre jour ci-dessus, ou signalez le train manquant.";
    return;
  }
  for (const train of state.trains) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "train";
    const strong = document.createElement("strong");
    strong.textContent = formatTrain(train);
    button.appendChild(strong);
    button.onclick = () => chooseTrain(train, false);
    $("trains").appendChild(button);
  }
}
function localDateValue(date) {
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}
function setHistoricalBounds() {
  const now = new Date();
  const input = $("historical-day");
  input.min = localDateValue(new Date(now.getTime() - 15 * 24 * 60 * 60 * 1000));
  input.max = localDateValue(now);
  if (!input.value) input.value = localDateValue(new Date(now.getTime() - 24 * 60 * 60 * 1000));
}
function showNowTrains() {
  historicalRequest += 1;
  $("historical-trains").replaceChildren();
  $("historical-error").textContent = "";
  $("historical-back").classList.add("hidden");
  $("now-trains").classList.remove("hidden");
}
async function loadHistoricalTrains() {
  const request = ++historicalRequest;
  state.isHistorical = false;
  state.observedAt = null;
  const value = $("historical-day").value;
  if (!/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(value)) {
    $("historical-error").textContent = "Indiquez un jour.";
    return;
  }
  $("historical-error").textContent = "";
  $("now-trains").classList.add("hidden");
  $("historical-back").classList.remove("hidden");
  const list = $("historical-trains");
  const jour = new Date(value + "T12:00:00").toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" });
  list.textContent = "Recherche des trains du " + jour + "…";
  const url = "/api/trips/historical?from=" + encodeURIComponent(state.origin.stop_id)
    + "&to=" + encodeURIComponent(state.destination.stop_id)
    + "&jour=" + encodeURIComponent(value);
  let response;
  try {
    response = await fetch(url);
  } catch (error) {
    if (request !== historicalRequest) return;
    list.textContent = "La recherche d'un autre jour demande le réseau.";
    return;
  }
  if (!response.ok) {
    if (request !== historicalRequest) return;
    list.textContent = response.status === 422
      ? "Le jour doit se situer dans les 15 derniers jours."
      : "Les horaires théoriques sont indisponibles.";
    return;
  }
  const trains = await response.json();
  if (request !== historicalRequest) return;
  list.replaceChildren();
  const titre = document.createElement("p");
  titre.className = "hint";
  titre.textContent = trains.length
    ? trains.length + " train" + (trains.length > 1 ? "s" : "") + " le " + jour + ", toute la journée."
    : "Aucun train théorique sur cette origine-destination le " + jour + ".";
  list.appendChild(titre);
  for (const train of trains) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "train";
    const strong = document.createElement("strong");
    strong.textContent = formatTrain(train, true);
    button.appendChild(strong);
    button.onclick = () => chooseTrain(train, true);
    list.appendChild(button);
  }
}
setHistoricalBounds();
$("historical-search").onclick = loadHistoricalTrains;
$("historical-back").onclick = showNowTrains;
$("origin-q").addEventListener("input", () => search($("origin-q").value, $("origin-list")));
$("destination-q").addEventListener("input", () => search($("destination-q").value, $("destination-list")));
$("change-origin").onclick = () => show("origin-step");
$("change-od").onclick = () => show("destination-step");
$("change-train").onclick = () => show("train-step");
$("change-mode").onclick = () => show("train-step");
const FORMATIONS = {FORMATIONS_JSON};
function filteredMateriels(query) {
  const q = query.trim().toLocaleLowerCase("fr");
  const groups = new Map();
  for (const item of FORMATIONS) {
    if (q && !item.label.toLocaleLowerCase("fr").includes(q) && !item.famille.toLocaleLowerCase("fr").includes(q)) continue;
    if (!groups.has(item.famille)) groups.set(item.famille, []);
    groups.get(item.famille).push(item);
  }
  const list = $("materiel-list");
  list.replaceChildren();
  for (const [family, entries] of groups) {
    const title = document.createElement("strong");
    title.textContent = family;
    list.appendChild(title);
    for (const item of entries) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = item.label;
      button.onclick = () => chooseMaterial(item);
      list.appendChild(button);
    }
  }
}
function chooseMaterial(item) {
  state.material = item;
  if (!state.composition) { state.composition = "US"; state.selectedRames = [1]; }
  $("materiel-q").value = item.label;
  $("formation-resume").textContent = item.voitures + " " + (item.voitures === 1 ? item.mot : item.pluriel);
  $("composition-choices").classList.remove("hidden");
  renderRames();
}
// Sans matériel reconnu, l'usager peut dire combien de voitures a sa rame :
// c'est le schéma du comptage voiture par voiture, comme le donnerait une
// formation. Avec un matériel, la formation donne déjà le nombre : le bloc se tait.
function renderEchelle() {
  $("echelle-zone").classList.toggle("hidden", !state.composition || !!state.material);
}
function nbVoitures() {
  if (state.material || !state.composition) return null;
  const v = $("nb-voitures").value.trim();
  return v === "" ? null : Number(v);
}
// Le nombre de voitures du schéma, ou null s'il n'y a pas de schéma.
function taille() {
  if (state.material) return state.material.voitures;
  const nb = nbVoitures();
  return Number.isInteger(nb) && nb >= 1 && nb <= {VOITURES_MAX} ? nb : null;
}
// Un comptage partiel : une rame comptée dont au moins une voiture a été
// passée. Une rame dont aucune voiture n'est comptée n'est pas comptée du tout.
function partiel() {
  if (state.pad.kind !== "car") return false;
  const n = taille();
  return state.selectedRames.some(rame => {
    const vues = state.voitures.filter(v => v.rame === rame).length;
    return vues > 0 && vues < n;
  });
}
function representativite() {
  if (!partiel()) return null;
  const choix = document.querySelector('input[name="representativite"]:checked');
  return choix ? choix.value : null;
}
function renderRames() {
  renderEchelle();
  const size = { US: 1, UM2: 2, UM3: 3 }[state.composition] || 0;
  const schema = $("rames-schema");
  schema.replaceChildren();
  $("compte-zone").classList.toggle("hidden", !size);
  if (!size) { schema.classList.add("hidden"); return; }
  schema.classList.remove("hidden");
  // Les indices restent ceux des comptages (1 = tête, size = queue) ; seul
  // l'ordre de rendu suit le sens de marche, de la queue vers la tête.
  for (let n = size; n >= 1; n--) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "rame-box";
    button.dataset.rame = n;
    const selected = state.selectedRames.includes(n);
    const position = size === 1 ? "rame seule" : n === 1 ? "train de tête"
      : n === size ? "train de queue" : "rame intermédiaire";
    button.setAttribute("aria-pressed", String(selected));
    button.setAttribute("aria-label", "Rame " + n + ", " + position + (selected ? ", sélectionnée" : ", non sélectionnée"));
    button.innerHTML = '<svg viewBox="0 0 120 42" role="img" aria-hidden="true" focusable="false">' +
      '<path d="M16 8h88l12 9v13H4V17z" fill="currentColor"/>' +
      '<path class="cabine" d="M12 12h14v10H7v-4z" fill="#fff"/>' +
      '<path class="cabine" d="M94 12h14l5 6v4H94z" fill="#fff"/>' +
      '<path d="M33 12h10v10H33z M48 12h10v10H48z M62 12h10v10H62z M77 12h10v10H77z" fill="#fff"/>' +
      '<path class="sens-marche" d="M52 5H68m-5-4 5 4-5 4" fill="none" stroke="#1c1915" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<circle cx="25" cy="33" r="4" fill="#1c1915"/><circle cx="95" cy="33" r="4" fill="#1c1915"/></svg>';
    const label = document.createElement("span");
    label.textContent = "Rame " + n + (selected ? " ✓" : "");
    button.appendChild(label);
    const positionLabel = document.createElement("span");
    positionLabel.className = "rame-position";
    positionLabel.textContent = position;
    button.appendChild(positionLabel);
    button.onclick = () => {
      state.selectedRames = state.selectedRames.includes(n) ? state.selectedRames.filter(x => x !== n) : [...state.selectedRames, n].sort();
      renderRames();
      schema.querySelector('[data-rame="' + n + '"]').focus();
    };
    schema.appendChild(button);
  }
}
$("materiel-q").addEventListener("input", (event) => filteredMateriels(event.target.value));
filteredMateriels("");
$("materiel-ouvrir").onclick = () => {
  const bloc = $("materiel-bloc");
  bloc.classList.toggle("hidden");
  $("materiel-ouvrir").setAttribute("aria-expanded", String(!bloc.classList.contains("hidden")));
};
// La composition se choisit avant le matériel : l'effacer avec lui ferait
// perdre un choix obligatoire. On n'efface donc que le matériel.
$("materiel-clear").onclick = () => {
  state.material = null;
  $("materiel-q").value = ""; $("formation-resume").textContent = "";
  renderRames();
};
for (const composition of ["US", "UM2", "UM3"]) $("compo-" + composition).onclick = () => {
  state.composition = composition;
  state.selectedRames = composition === "US" ? [1] : [];
  renderRames();
};
$("compo-none").onclick = () => { state.composition = ""; state.selectedRames = []; renderRames(); };
$("rames-tout").onclick = () => {
  const size = { US: 1, UM2: 2, UM3: 3 }[state.composition] || 0;
  state.selectedRames = Array.from({ length: size }, (_, i) => i + 1); renderRames();
};
$("rames-aucune").onclick = () => { state.selectedRames = []; renderRames(); };
$("materiel-back").onclick = () => show("train-step");
$("change-mode").onclick = () => show("train-step");
$("change-train-count").onclick = () => show("train-step");
function startUnique() {
  state.pad = { kind: "unique", rame: null, position: null };
  state.passengers = 0; state.voitures = []; state.rames = [];
  $("count-display").textContent = "0"; $("passengers").value = "0";
  $("pad-label").textContent = "Voyageurs dans le train";
  $("count-modes").classList.remove("hidden"); $("voitures-schema").classList.add("hidden");
  $("voiture-prev").classList.add("hidden"); $("voiture-next").classList.add("hidden");
  $("count-next").classList.remove("hidden");
  $("od-rappel").textContent = state.origin.name + " et " + state.destination.name;
  signalerPlausibilite(0); show("comptage-step"); $("passengers").focus();
}
$("mode-unique").onclick = startUnique;
// Entrée commune au comptage : le bouton principal et celui du bloc matériel.
function goCounting(directCars = false) {
  $("rames-error").hidden = true;
  if (state.composition && !state.selectedRames.length) {
    $("rames-error").textContent = "Choisissez au moins une rame à compter.";
    $("rames-error").hidden = false;
    return;
  }
  if (state.material && !state.composition) {
    $("rames-error").textContent = "Choisissez une composition et au moins une rame à compter.";
    $("rames-error").hidden = false;
    return;
  }
  const nb = nbVoitures();
  if (nb !== null && !(Number.isInteger(nb) && nb >= 1 && nb <= {VOITURES_MAX})) {
    $("rames-error").textContent = "Le nombre de voitures va de 1 à {VOITURES_MAX}.";
    $("rames-error").hidden = false;
    return;
  }
  $("od-rappel").textContent = state.origin.name + " et " + state.destination.name;
  $("count-modes").classList.remove("hidden");
  $("mode-rame").classList.add("hidden");
  $("counter").classList.remove("hidden");
  if (taille()) {
    if (directCars) startCars(false);
    else {
      state.snakeFromCars = false;
      $("count-modes").classList.remove("hidden");
      $("mode-rame").classList.add("hidden");
      $("count-next").classList.add("hidden");
      $("voitures-schema").classList.add("hidden");
      $("counter").classList.add("hidden");
      $("voiture-prev").classList.add("hidden");
      $("voiture-next").classList.add("hidden");
      $("pad-label").textContent = "Choisissez le mode de comptage";
      show("comptage-step");
    }
  }
  else {
    state.pad = { kind: "unique", rame: null, position: null };
    state.passengers = 0; state.voitures = []; state.rames = [];
    $("count-display").textContent = "0"; $("passengers").value = "0";
    $("pad-label").textContent = "Voyageurs dans le train";
    const multi = state.composition.startsWith("UM") && state.selectedRames.length > 1;
    $("mode-rame").classList.toggle("hidden", !multi);
    $("count-modes").classList.remove("hidden"); $("count-next").classList.remove("hidden");
    $("voitures-schema").classList.add("hidden");
    show("comptage-step"); $("passengers").focus();
  }
}
$("materiel-next").onclick = () => goCounting();
$("materiel-compter").onclick = () => goCounting(true);
function startCars(forSnake = false) {
  state.snakeFromCars = forSnake;
  $("counter").classList.remove("hidden");
  state.voitures = []; state.rames = []; state.passees = new Set(); state.rameIndex = 0; state.position = 1;
  $("count-modes").classList.add("hidden"); $("count-next").classList.add("hidden");
  $("voitures-schema").classList.remove("hidden"); $("voiture-prev").classList.remove("hidden");
  $("voiture-next").classList.remove("hidden");
  // Le serpent part d'un effectif à bord complet : pas de voiture passée.
  $("voiture-skip").classList.toggle("hidden", forSnake);
  renderCar(); show("comptage-step");
}
function renderCar() {
  const rame = state.selectedRames[state.rameIndex];
  if (!rame) { finishCounting(); return; }
  const schema = $("voitures-schema"); schema.replaceChildren();
  for (let p = 1; p <= taille(); p++) {
    const button = document.createElement("button"); button.type = "button"; button.className = "voiture-box";
    button.dataset.rame = rame; button.dataset.position = p;
    const row = state.voitures.find(v => v.rame === rame && v.position === p);
    const passee = state.passees.has(rame + "-" + p);
    button.dataset.passee = String(passee);
    button.textContent = (p === state.position ? "▶ " : "") + "Voiture " + p
      + (row ? " : " + row.passengers : passee ? " : non comptée" : "");
    button.onclick = () => { state.position = p; loadCarPad(); renderCar(); };
    schema.appendChild(button);
  }
  $("pad-label").textContent = "Voiture " + state.position + ", rame " + rame;
  loadCarPad(); $("voiture-next").textContent = state.position < taille() ? "Voiture suivante" : state.rameIndex < state.selectedRames.length - 1 ? "Rame suivante" : "Terminer";
}
function loadCarPad() {
  const row = state.voitures.find(v => v.rame === state.selectedRames[state.rameIndex] && v.position === state.position);
  state.pad = { kind: "car", rame: state.selectedRames[state.rameIndex], position: state.position };
  state.passengers = row ? row.passengers : 0;
  $("count-display").textContent = state.passengers; $("passengers").value = state.passengers;
}
function startRame() {
  state.rames = []; state.rameIndex = 0; loadRamePad();
  $("count-modes").classList.add("hidden"); $("count-next").classList.remove("hidden");
}
function loadRamePad() {
  const rame = state.selectedRames[state.rameIndex];
  state.pad = { kind: "rame", rame, position: null };
  const row = state.rames.find(r => r.rame === rame); state.passengers = row ? row.passengers : 0;
  $("pad-label").textContent = "Rame " + rame;
  $("count-display").textContent = state.passengers; $("passengers").value = state.passengers;
}
$("mode-rame").onclick = startRame;
$("voiture-prev").onclick = () => {
  if (state.position > 1) state.position--;
  else if (state.rameIndex > 0) { state.rameIndex--; state.position = taille(); }
  renderCar();
};
function avancerVoiture() {
  if (state.position < taille()) state.position++;
  else if (state.rameIndex < state.selectedRames.length - 1) { state.rameIndex++; state.position = 1; }
  else { finishCounting(); return; }
  renderCar();
}
$("voiture-next").onclick = () => { savePad(); avancerVoiture(); };
// Passer une voiture la retire du comptage : une voiture non comptée n'est pas
// une voiture vide, et elle ne doit pas partir avec un zéro.
$("voiture-skip").onclick = () => {
  const rame = state.selectedRames[state.rameIndex];
  state.voitures = state.voitures.filter(v => !(v.rame === rame && v.position === state.position));
  state.passees.add(rame + "-" + state.position);
  state.pad = { kind: "car", rame, position: null };
  avancerVoiture();
};
function savePad() {
  if (state.pad.kind === "car") {
    if (state.pad.position === null) return;
    state.passees.delete(state.pad.rame + "-" + state.pad.position);
    const item = { rame: state.pad.rame, position: state.pad.position, passengers: state.passengers };
    const index = state.voitures.findIndex(v => v.rame === item.rame && v.position === item.position);
    if (index < 0) state.voitures.push(item); else state.voitures[index] = item;
  } else if (state.pad.kind === "rame") {
    const item = { rame: state.pad.rame, passengers: state.passengers };
    const index = state.rames.findIndex(r => r.rame === item.rame);
    if (index < 0) state.rames.push(item); else state.rames[index] = item;
  }
}
$("count-next").onclick = () => {
  if (state.pad.kind === "rame") {
    savePad(); state.rameIndex++;
    if (state.rameIndex >= state.selectedRames.length) finishCounting(); else loadRamePad();
  } else { show("form-step"); }
};
function finishCounting() {
  if (state.pad.kind === "car" && state.snakeFromCars) {
    const onboard = state.voitures.reduce((sum, row) => sum + row.passengers, 0);
    state.snakeFromCars = false;
    startSnake(onboard);
    return;
  }
  if (state.pad.kind === "car" && !state.voitures.length) {
    state.rameIndex = 0; state.position = 1; renderCar();
    $("pad-label").textContent = "Comptez au moins une voiture.";
    return;
  }
  $("count-modes").classList.add("hidden"); $("voitures-schema").classList.add("hidden");
  $("count-next").classList.add("hidden"); $("voiture-skip").classList.add("hidden");
  $("representativite-zone").classList.toggle("hidden", !partiel());
  $("form-step").classList.remove("hidden"); show("form-step");
}

// Un seuil de plausibilité, pas une capacité. Le GTFS national n'a aucun
// fichier de matériel et le flux temps réel ne donne pas de capacité : on
// ne peut donc pas dire « ce train a 240 places, c'est trop ». Ce seuil sert
// seulement à attraper une erreur de frappe ou un double envoi. Il est
// volontairement au-dessus de tout matériel français réel, et il ne bloque
// jamais : le plan dit « signalé, pas bloqué ».
const SEUIL_PLAUSIBILITE = 1200;

function signalerPlausibilite(valeur) {
  const message = $("plausibilite");
  if (valeur > SEUIL_PLAUSIBILITE) {
    message.textContent =
      valeur + " personnes, c'est peut-être une erreur de frappe. " +
      "Vérifiez, mais vous pouvez envoyer quand même.";
    message.hidden = false;
  } else {
    message.hidden = true;
    message.textContent = "";
  }
}

// Un appui doit se voir, sans regarder le total. Compter dans un train, c'est
// regarder les voyageurs, pas l'écran : les yeux sont levés. Le total change,
// mais entre deux appuis rapprochés rien ne dit que le second est passé, et un
// doigt qui glisse sur un bouton ne change rien du tout. Une bulle qui monte du
// bouton, comme le retour d'un message, ferme le délai entre le geste et sa
// preuve.
const DUREE_BULLE = 900;
// Un comptage à la main, c'est des centaines d'appuis. Sans plafond, le DOM
// accumule des marqueurs pendant tout le trajet — et le navigateur paie pour
// des nœuds que personne ne verra. On garde les derniers : ce sont les seuls
// que l'usager peut encore regarder.
const BULLES_MAXI = 8;

function bulle(delta, bouton) {
  const zone = $("counter");
  const boite = bouton.getBoundingClientRect();
  const zone_boite = zone.getBoundingClientRect();
  const marqueur = document.createElement("span");
  marqueur.className = delta < 0 ? "bulle retour" : "bulle";
  marqueur.textContent = (delta > 0 ? "+" : "−") + Math.abs(delta);
  marqueur.style.left = (boite.left + boite.width / 2 - zone_boite.left) + "px";
  marqueur.style.top = (boite.top - zone_boite.top) + "px";
  // La bulle est décorative : le compteur porte déjà aria-live et annonce le
  // total. Un lecteur d'écran qui lirait « +5 » puis « 15 » à chaque appui
  // ferait doublon sur le geste.
  marqueur.setAttribute("aria-hidden", "true");
  zone.appendChild(marqueur);
  marqueur.addEventListener("animationend", () => marqueur.remove(), { once: true });
  // Le filet : une animation jamais démarrée (onglet en arrière-plan, motion
  // réduit) ne renvoie pas animationend, et la bulle resterait à l'écran.
  setTimeout(() => marqueur.remove(), DUREE_BULLE + 400);
  for (const trop of zone.querySelectorAll(".bulle")) {
    if (zone.querySelectorAll(".bulle").length > BULLES_MAXI) trop.remove();
    else break;
  }
  const affiche = $("count-display");
  affiche.classList.remove("saut");
  // Reflow forcé : sans lecture intermédiaire, le navigateur voit la même
  // classe re-posée et ne rejoue pas l'animation du tout.
  void affiche.offsetWidth;
  affiche.classList.add("saut");
}

function updateCount(delta, bouton) {
  const avant = state.passengers || 0;
  state.passengers = Math.max(0, avant + delta);
  $("count-display").textContent = state.passengers;
  $("passengers").value = state.passengers;
  signalerPlausibilite(state.passengers);
  savePad();
  if (state.passengers !== avant && bouton) bulle(state.passengers - avant, bouton);
}

$("plus1").onclick = (e) => updateCount(1, e.currentTarget);
$("plus5").onclick = (e) => updateCount(5, e.currentTarget);
$("plus10").onclick = (e) => updateCount(10, e.currentTarget);
$("plus20").onclick = (e) => updateCount(20, e.currentTarget);
$("minus").onclick = (e) => updateCount(-1, e.currentTarget);
$("minus10").onclick = (e) => updateCount(-10, e.currentTarget);

$("passengers").addEventListener("input", (e) => {
  const v = parseInt(e.target.value, 10);
  state.passengers = isNaN(v) || v < 0 ? 0 : v;
  $("count-display").textContent = state.passengers;
  signalerPlausibilite(state.passengers);
  savePad();
});

$("mode-snake").onclick = () => taille() ? startCars(true) : startSnake();
$("mode-unique").onclick = () => taille() ? startCars(false) : startUnique();
$("snake-back").onclick = () => show("materiel-step");
$("snake-drop").onclick = () => {
  clearSnake();
  $("snake-resume").textContent = "";
  $("snake-drop-wrap").classList.add("hidden");
  show("materiel-step");
};
function field(id, label, placeholder) {
  const wrap = document.createElement("label");
  wrap.htmlFor = id;
  wrap.textContent = label;
  const input = document.createElement("input");
  input.id = id;
  input.type = "number";
  input.inputMode = "numeric";
  input.min = "0";
  input.step = "1";
  input.placeholder = placeholder || "0";
  return [wrap, input];
}
// Reprise après fermeture d'onglet. La file hors ligne ne suffisait pas : elle
// ne transporte que ce qui doit partir vers le serveur, pas un serpent à
// moitié saisi qu'on était en train de remplir.
const CLE_SERPENT = "comptagefer-serpent";

function writeSnake() {
  // Rien à reprendre tant qu'aucun arrêt n'est filled : un serpent vide
  // proposerait « reprendre » pour rien.
  if (!state.snakeIndex && !state.legs.length) {
    localStorage.removeItem(CLE_SERPENT);
    return;
  }
  try {
    localStorage.setItem(CLE_SERPENT, JSON.stringify({
      origin: state.origin,
      destination: state.destination,
      trip: state.trip,
      is_historical: state.isHistorical,
      observed_at: state.isHistorical ? state.observedAt : null,
      snapshot: state.isHistorical ? state.photo : null,
      stops: state.stops,
      snakeIndex: state.snakeIndex,
      legs: state.legs,
    }));
  } catch (error) {
    // Un navigateur en quota plein, ou en navigation privée : la saisie
    // continue, elle ne sera simplement pas reprenable.
  }
}

function clearSnake() {
  localStorage.removeItem(CLE_SERPENT);
}

function offerSnake() {
  let saved = null;
  try {
    saved = JSON.parse(localStorage.getItem(CLE_SERPENT) || "null");
  } catch (error) {
    return false;
  }
  if (!saved || !saved.stops || saved.stops.length < 2) {
    clearSnake();
    return false;
  }
  state.origin = saved.origin;
  state.destination = saved.destination;
  state.trip = saved.trip;
  state.isHistorical = saved.is_historical === true;
  state.observedAt = state.isHistorical && typeof saved.observed_at === "string"
    ? saved.observed_at : null;
  state.photo = state.isHistorical ? saved.snapshot : null;
  state.stops = saved.stops;
  state.snakeIndex = saved.snakeIndex || 0;
  state.legs = Array.isArray(saved.legs) ? saved.legs : [];
  show("snake-step");
  renderSnake();
  $("snake-resume").textContent = "Reprise sur ce téléphone : arrêt " + (state.snakeIndex + 1)
    + " sur " + state.stops.length + ".";
  $("snake-drop-wrap").classList.remove("hidden");
  return true;
}

async function startSnake(initialOnboard = null) {
  $("snake-error").textContent = "";
  show("snake-step");
  $("snake-title").textContent = "Chargement des arrêts…";
  $("snake-fields").replaceChildren();
  const url = "/api/trip-stops?trip=" + encodeURIComponent(state.trip.trip_id)
    + "&from=" + encodeURIComponent(state.origin.stop_id)
    + "&to=" + encodeURIComponent(state.destination.stop_id);
  try {
    const response = await fetch(url);
    state.stops = await response.json();
  } catch (error) {
    state.stops = [];
  }
  if (!state.stops || state.stops.length < 2) {
    $("snake-title").textContent = "Les arrêts de ce train ne sont pas chargés.";
    $("snake-next").textContent = "Faire un seul compte";
    $("snake-next").onclick = () => $("mode-unique").click();
    return;
  }
  state.snakeIndex = 0;
  state.legs = [];
  clearSnake();
  renderSnake(initialOnboard);
}
function renderSnake(initialOnboard = null) {
  const stop = state.stops[state.snakeIndex];
  const last = state.snakeIndex === state.stops.length - 1;
  $("snake-chip").textContent = (state.snakeIndex + 1) + " / " + state.stops.length;
  $("snake-title").textContent = state.snakeIndex === 0
    ? "Portes fermées à " + stop.name
    : "À " + stop.name;
  $("snake-fields").replaceChildren();
  if (state.snakeIndex === 0) {
    $("snake-fields").append(...field("snake-onboard", "Voyageurs à bord", "0"));
    if (initialOnboard !== null) $("snake-onboard").value = String(initialOnboard);
  } else {
    $("snake-fields").append(...field("snake-boarded", "Montées", "0"));
    $("snake-fields").append(...field("snake-alighted", "Descentes", last ? "si vous les comptez" : "0"));
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = "Indicateurs de cette interstation";
    details.append(summary, ...field("snake-standing", "Estimation de la part de gens debout", ""), ...field("snake-seats", "Part de places assises restantes", ""), ...field("snake-imbalance", "Écart de charge en % entre les voitures", ""));
    $("snake-fields").append(details);
  }
  if (last) {
    $("snake-fields").append(...field("snake-reliability", "Fiabilité, de 0 à 100", "80"));
    $("snake-reliability").value = "80";
    // Un commentaire vaut aussi pour un serpent : train supprimé, car de
    // substitution, retard du précédent. Sans ce repli, le texte de /methode
    // prometrait un commentaire que l'écran ne permet pas de saisir.
    const extra = document.createElement("details");
    const resume = document.createElement("summary");
    resume.textContent = "Pseudo, commentaire";
    const pseudo = document.createElement("label");
    pseudo.htmlFor = "snake-pseudo";
    pseudo.textContent = "Pseudo (facultatif)";
    const pseudoInput = document.createElement("input");
    pseudoInput.id = "snake-pseudo";
    pseudoInput.type = "text";
    pseudoInput.maxLength = 40;
    pseudoInput.autocomplete = "nickname";
    // Le pseudo du compte est pré-rempli dans le champ du comptage unique,
    // par le serveur. Le serpent le recopie : sans cette ligne, le pseudo
    // serait rempli pour un comptage unique et absent pour un serpent, donc
    // présent une fois sur deux — et le champ du serpent est vide au
    // moment où la personne ne s'y attend pas le moins, à la fin d'un
    // relevé de dix arrêts.
    if ($("pseudo").value) pseudoInput.value = $("pseudo").value;
    const comment = document.createElement("label");
    comment.htmlFor = "snake-comment";
    comment.textContent = "Commentaire, publié dans le CSV";
    const commentInput = document.createElement("input");
    commentInput.id = "snake-comment";
    commentInput.type = "text";
    commentInput.maxLength = 280;
    extra.append(resume, pseudo, pseudoInput, comment, commentInput);
    $("snake-fields").append(extra);
  }
  $("snake-load").textContent = aboardText();
  $("snake-next").textContent = last ? "Enregistrer le serpent" : "Suivant";
  $("snake-next").onclick = last ? saveSnake : nextSnake;
  $("snake-error").textContent = "";
}
function readInt(id, required) {
  const value = $(id).value;
  if (value === "") return required ? NaN : null;
  return Number(value);
}
function nextSnake() {
  const leg = currentLeg();
  if (!leg) {
    $("snake-error").textContent = "Il manque un nombre.";
    return;
  }
  state.legs.push(leg);
  state.snakeIndex += 1;
  writeSnake();
  renderSnake();
}
function currentLeg() {
  const stop = state.stops[state.snakeIndex];
  if (state.snakeIndex === 0) {
    const onboard = readInt("snake-onboard", true);
    if (!Number.isInteger(onboard) || onboard < 0) return null;
    return { stop_id: stop.stop_id, stop_name: stop.name, onboard };
  }
  const boarded = readInt("snake-boarded", true);
  const alighted = readInt("snake-alighted", state.snakeIndex !== state.stops.length - 1);
  if (!Number.isInteger(boarded) || boarded < 0) return null;
  if (alighted !== null && (!Number.isInteger(alighted) || alighted < 0)) return null;
  const leg = { stop_id: stop.stop_id, stop_name: stop.name, boarded, alighted };
  for (const [id, key] of [["snake-standing", "standing"], ["snake-seats", "seats_free"], ["snake-imbalance", "imbalance"]]) {
    const value = readInt(id, false);
    if (value !== null) leg[key] = value;
  }
  return leg;
}
function aboardText() {
  if (!state.legs.length) return "";
  let total = state.legs[0].onboard;
  for (const leg of state.legs.slice(1)) {
    if (leg.alighted === null) return "À bord : compte incomplet";
    total += leg.boarded - leg.alighted;
  }
  return "À bord avant cet arrêt : " + total;
}
async function saveSnake() {
  const leg = currentLeg();
  if (!leg) {
    $("snake-error").textContent = "Il manque un nombre.";
    return;
  }
  const reliability = readInt("snake-reliability", true);
  if (!Number.isInteger(reliability) || reliability < 0 || reliability > 100) {
    $("snake-error").textContent = "La fiabilité va de 0 à 100.";
    return;
  }
  const body = {
    client_id: clientId(),
    kind: "serpent",
    origin_stop_id: state.origin.stop_id,
    destination_stop_id: state.destination.stop_id,
    origin_name: state.origin.name,
    destination_name: state.destination.name,
    is_historical: state.isHistorical,
    observed_at: state.isHistorical ? state.observedAt : undefined,
    trip_id: state.trip.trip_id,
    passengers: state.legs[0].onboard,
    reliability,
    pseudo: $("snake-pseudo").value,
    comment: $("snake-comment").value,
    snapshot: state.photo,
    legs: state.legs.concat([leg])
  };
  try {
    const response = await fetch("/api/sessions", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(body)
    });
    if (response.ok) {
      localStorage.removeItem("comptagefer-client");
      // Le serpent est parti : le proposer à la reprise serait proposer de
      // compter deux fois le même trajet.
      clearSnake();
      show("done-step");
      return;
    }
    if (response.status < 500) {
      $("snake-error").textContent = "Le serpent n'a pas été gardé.";
      return;
    }
  } catch (error) {
    writeQueue(remember(readQueue(), body));
    // Le payload est dans la file, il partira au retour du réseau. Le serpent
    // n'est donc plus une saisie en cours : le garder en reprise proposerait de
    // compter deux fois le même trajet.
    clearSnake();
    $("snake-error").textContent = "Pas de réseau. Le serpent est gardé sur ce téléphone.";
    return;
  }
  writeQueue(remember(readQueue(), body));
  clearSnake();
  $("snake-error").textContent = "Pas de réseau. Le serpent est gardé sur ce téléphone.";
}
$("near").onclick = () => {
  navigator.geolocation.getCurrentPosition(async (position) => {
    const url = "/api/stops/nearest?lat=" + position.coords.latitude + "&lon=" + position.coords.longitude;
    const response = await fetch(url);
    const stops = await response.json();
    $("origin-list").replaceChildren();
    for (const stop of stops) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = stop.name;
      button.onclick = () => chooseStop("origin-list", stop);
      $("origin-list").appendChild(button);
    }
  });
};
$("missing").onclick = async () => {
  $("missing-error").textContent = "";
  let response;
  try {
    response = await fetch("/api/missing", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        client_id: clientId(),
        origin_stop_id: state.origin.stop_id,
        destination_stop_id: state.destination.stop_id,
        origin_name: state.origin.name,
        destination_name: state.destination.name,
        is_historical: state.isHistorical,
        observed_at: state.isHistorical ? state.observedAt : undefined
      })
    });
  } catch (error) {
    $("missing-error").textContent = "Le signalement demande le réseau.";
    return;
  }
  if (!response.ok) {
    $("missing-error").textContent = response.status === 422
      ? "La date historique doit être dans les 15 derniers jours."
      : "Le signalement n'a pas été gardé.";
    return;
  }
  show("done-step");
};
function optionalNumber(id) {
  return $(id).value === "" ? null : Number($(id).value);
}

function countPayload() {
  savePad();
  const cars = state.pad.kind === "car" ? state.voitures : [];
  const rameRows = state.pad.kind === "rame" ? state.rames : [];
  const total = cars.length ? cars.reduce((sum, row) => sum + row.passengers, 0)
    : rameRows.length ? rameRows.reduce((sum, row) => sum + row.passengers, 0) : state.passengers;
  return {
    client_id: clientId(), kind: "count",
    origin_stop_id: state.origin.stop_id, destination_stop_id: state.destination.stop_id,
    origin_name: state.origin.name, destination_name: state.destination.name,
    is_historical: state.isHistorical,
    observed_at: state.isHistorical ? state.observedAt : undefined,
    trip_id: state.trip.trip_id, passengers: total,
    reliability: Number($("reliability").value), pseudo: $("pseudo").value,
    comment: $("comment").value, standing: optionalNumber("standing"),
    seats_free: optionalNumber("seats"), imbalance: optionalNumber("imbalance"),
    materiel: state.material ? state.material.label : "",
    composition: state.composition || "",
    // Par défaut on compte une rame entière : une composition suffit à dire
    // « um ». Le détail voiture par voiture garde « voiture » parce qu'il
    // porte la répartition, partielle ou non.
    perimetre: state.pad.kind === "car" ? "voiture" : state.composition ? "um" : "",
    nb_voitures: nbVoitures(),
    representativite: representativite(),
    rames: rameRows.length ? rameRows : null,
    voitures: cars.length ? cars : null,
    snapshot: state.photo
  };
}

function readQueue() {
  return JSON.parse(localStorage.getItem("comptagefer-queue") || "[]");
}
function writeQueue(queue) {
  localStorage.setItem("comptagefer-queue", JSON.stringify(queue));
}
async function postCount(body) {
  const response = await fetch("/api/sessions", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body)
  });
  if (response.status >= 500) return false;
  return response.ok || response.status < 500;
}
// Un seul vidage à la fois : l'événement `online` peut tomber pendant le
// vidage du chargement, et deux vidages envoyaient deux fois la même file.
// Le second, fini après le premier, réécrivait aussi la file avec des
// éléments que le premier venait d'envoyer.
let flushing = null;
function flushQueue() {
  if (!flushing) flushing = flushOnce().finally(() => { flushing = null; });
  return flushing;
}
async function flushOnce() {
  const queue = readQueue();
  if (!queue.length) return;
  const kept = await drain(queue, postCount);
  const sent = new Set(queue.map((item) => item.client_id));
  for (const item of kept) sent.delete(item.client_id);
  if (sent.has(localStorage.getItem("comptagefer-client"))) {
    localStorage.removeItem("comptagefer-client");
  }
  // Un comptage mis en file pendant le vidage n'est pas dans `queue` : le
  // garder plutôt que l'écraser avec `kept`.
  const keptIds = new Set(kept.map((item) => item.client_id));
  const added = readQueue().filter((item) => !sent.has(item.client_id) && !keptIds.has(item.client_id)
    && !queue.some((old) => old.client_id === item.client_id));
  writeQueue(kept.concat(added));
}
window.addEventListener("online", flushQueue);
flushQueue();
// Un serpent à moitié saisi survit à la fermeture de l'onglet : on le propose
// au chargement, plutôt que de laisser repartir de zéro au premier arrêt.
offerSnake();
$("send").onclick = async () => {
  $("error").textContent = "";
  if (partiel() && !representativite()) {
    $("error").textContent = "Dites si les voitures comptées sont représentatives des autres.";
    return;
  }
  let body;
  try {
    body = countPayload();
  } catch (error) {
    $("error").textContent = "Le compte n'a pas pu partir. Réessayez.";
    return;
  }
  try {
    const response = await fetch("/api/sessions", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(body)
    });
    if (response.ok) {
      localStorage.removeItem("comptagefer-client");
      writeQueue(readQueue().filter((item) => item.client_id !== body.client_id));
      show("done-step");
      return;
    }
    if (response.status < 500) {
      $("error").textContent = "Le compte n'a pas été gardé. Vérifiez l'effectif et la fiabilité.";
      return;
    }
  } catch (error) {
    writeQueue(remember(readQueue(), body));
    $("error").textContent = "Pas de réseau. Le comptage est gardé sur ce téléphone, photo comprise.";
    return;
  }
  writeQueue(remember(readQueue(), body));
  $("error").textContent = "Pas de réseau. Le comptage est gardé sur ce téléphone, photo comprise.";
};
$("again").onclick = () => location.reload();
</script>
</body>
</html>
"""

# Le champ pseudo du comptage unique, tel qu'il est écrit dans `PAGE`. La
# substitution se fait sur cette chaîne exacte : un `id` qui change ne peut
# pas produire une page silencieusement sans pseudo, parce que le remplacement
# ne trouve plus rien et que `page_avec_pseudo` le voit.
_CHAMP_PSEUDO = '<input id="pseudo" type="text" maxlength="40" autocomplete="nickname">'


def page_avec_pseudo(pseudo: str) -> str:
    """`PAGE` avec le pseudo de la session déjà rempli.

    Le comptage unique a un champ pseudo dans le HTML ; le serpent le crée
    en JavaScript, au moment où l'on arrive au dernier arrêt. Les deux
    reçoivent la même valeur par défaut, sinon le pseudo serait rempli pour
    un comptage unique et absent pour un serpent — donc présent une fois
    sur deux, ce qui est la pire des deux réponses. Le serpent lit le champ
    du comptage unique, qui porte donc la valeur.

    La valeur est **échappée** : elle vient de la base, donc d'une donnée,
    et toute donnée client est échappée, sans exception. Un pseudo
    contenant une double quote fermerait l'attribut et injecterait du HTML
    sur la page de comptage, qui est la page la plus visitée du site.

    Le remplacement est compté : un `PAGE` modifié sans que le champ soit
    trouvé doit lever, pas rendre une page qui a l'air pré-remplie et qui
    ne l'est pas — le défaut que ce correctif corrige, ailleurs.
    """
    from html import escape

    page = PAGE.replace(
        "{MATERIEL_OPTIONS}", "".join(f'<option value="{label}"></option>' for label in libelles())
    )
    formations = [
        {"label": f.label, "famille": f.famille, "voitures": f.voitures, "mot": f.mot, "pluriel": f.pluriel}
        for f in FORMATIONS
    ]
    page = page.replace("{VOITURES_MAX}", str(VOITURES_MAX))
    page = page.replace("{FORMATIONS_JSON}", json.dumps(formations, ensure_ascii=False))
    if not pseudo:
        return page
    remplacement = (
        '<input id="pseudo" type="text" maxlength="40" autocomplete="nickname"'
        f' value="{escape(pseudo[:40], quote=True)}">'
    )
    if _CHAMP_PSEUDO not in PAGE:
        raise ValueError("le champ pseudo a changé de forme : page_avec_pseudo ne sait plus le remplir")
    return page.replace(_CHAMP_PSEUDO, remplacement)


def page_comptage(pseudo: str = "") -> str:
    page = page_avec_pseudo(pseudo)
    page = page.replace("</style>", f"{NAV_STYLE}</style>", 1)
    return page.replace("<body>", f"<body>{navigation_html('/')}", 1)

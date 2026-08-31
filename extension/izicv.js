// izicv.js — Modo IZICV: destila keywords del lote de ofertas, propone el CV
// optimizado y permite guardarlo como perfil + descargarlo. El modo normal de
// Izipega queda intacto: este flujo solo corre desde la pantalla IZICV.

const SERVER_URL = "http://localhost:8765";
const $ = (s) => document.querySelector(s);

const statusPill = $("#status-pill");
const batchCounter = $("#batch-counter");
const modoPill = $("#modo-pill");
const btnProponer = $("#btn-proponer");
const btnAceptar = $("#btn-aceptar");
const btnRechazar = $("#btn-rechazar");
const btnDesactivar = $("#btn-desactivar");
const noLote = $("#no-lote");
const keywordsPanel = $("#keywords-panel");
const keywordsLista = $("#keywords-lista");
const cvSeccion = $("#cv-seccion");
const brechasEl = $("#brechas");
const cvEl = $("#cv");

let cvActual = null;

// Modo IZICV: 'alinear' (rubro actual) o 'creativo' (pivotar de rubro).
// Viene por query string desde el popup: izicv.html?modo=creativo
const _params = new URLSearchParams(window.location.search);
const modoActivo = _params.get("modo") === "creativo" ? "creativo" : "alinear";
if (modoPill) {
  modoPill.textContent = modoActivo === "creativo" ? "Modo: Creativo" : "Modo: Alinear";
  modoPill.classList.add(modoActivo === "creativo" ? "pill-creativo" : "pill-alinear");
}

function setStatus(texto, tipo = "info") {
  statusPill.textContent = texto;
  statusPill.className = `pill pill-${tipo}`;
}

function esc(s) {
  return String(s ?? "").replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
}

function renderKeywords(keywords) {
  if (!keywords || !keywords.length) {
    keywordsPanel.classList.add("hidden");
    return;
  }
  keywordsPanel.classList.remove("hidden");
  keywordsLista.innerHTML = keywords
    .map((k) => `<span class="chip">${esc(k.keyword)} <small>x${k.veces}</small></span>`)
    .join("");
}

function renderBrechas(clasif) {
  clasif = clasif || {};
  const tiene = clasif.tiene || [];
  const transf = clasif.transferible || [];
  const aprender = clasif.no_tiene || [];
  if (!tiene.length && !transf.length && !aprender.length) {
    brechasEl.innerHTML = "";
    return;
  }
  const grupo = (titulo, items) =>
    items.length ? `<div class="brecha-grupo"><strong>${titulo}:</strong> ${items.map(esc).join(", ")}</div>` : "";
  brechasEl.innerHTML = `
    <h3>Cómo se usaron las keywords (no sale en el PDF)</h3>
    ${grupo("Reflejadas (tienes)", tiene)}
    ${grupo("Transferibles", transf)}
    ${grupo("Por aprender (no van al CV)", aprender)}`;
}

function aVinetas(e) {
  if (Array.isArray(e.vinetas) && e.vinetas.length) {
    return e.vinetas.map((v) => String(v).trim()).filter(Boolean);
  }
  const desc = String(e.descripcion || "").trim();
  if (!desc) return [];
  return desc
    .split(/(?<=[.;])\s+/)
    .map((s) => s.trim())
    .filter((s) => s.length > 1);
}

function renderCV(cv) {
  const secciones = [];
  if (cv.perfil_profesional) {
    secciones.push(`<section><h2>Perfil profesional</h2><p>${esc(cv.perfil_profesional)}</p></section>`);
  }
  if (cv.experiencia && cv.experiencia.length) {
    const exps = cv.experiencia.map((e) =>
      `<div><b>${esc(e.cargo)}</b> — ${esc(e.empresa || "")} <span class="muted">${esc(e.periodo || "")}</span>` +
      `<ul>${aVinetas(e).map((v) => `<li>${esc(v)}</li>`).join("")}</ul>` +
      `</div>`).join("");
    secciones.push(`<section><h2>Experiencia</h2>${exps}</section>`);
  }
  const skills = [...(cv.habilidades || []), ...(cv.herramientas || [])].filter(Boolean);
  if (skills.length) {
    secciones.push(`<section><h2>Habilidades</h2><p>${esc([...new Set(skills)].join(", "))}</p></section>`);
  }
  if (cv.idiomas && cv.idiomas.length) {
    secciones.push(`<section><h2>Idiomas</h2><p>${esc(cv.idiomas.map((i) => `${i.idioma} (${i.nivel})`).join(", "))}</p></section>`);
  }
  cvEl.innerHTML = `<h1>${esc(cv.nombre || "")}</h1>${secciones.join("")}`;
  cvSeccion.classList.remove("hidden");
}

async function cargarEstado() {
  const r = await fetch(`${SERVER_URL}/izicv/estado`);
  const data = await r.json();
  batchCounter.textContent = `${data.ofertas_capturadas} ofertas capturadas`;
  noLote.classList.toggle("hidden", data.ofertas_capturadas > 0);
  if (!data.activo) setStatus("Modo IZICV desactivado", "warn");
  return data;
}

async function proponer() {
  setStatus("Destilando keywords y proponiendo CV…", "info");
  btnProponer.disabled = true;
  try {
    const r = await fetch(`${SERVER_URL}/izicv/proponer_cv`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ modo: modoActivo }),
    });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const data = await r.json();
    cvActual = data.cv;
    renderKeywords(data.keywords);
    renderBrechas(data.clasificacion);
    renderCV(data.cv);
    const estado = await cargarEstado();
    btnAceptar.disabled = !estado.activo || !data.keywords_usadas.length;
    setStatus(data.optimizado ? "CV propuesto ✓" : "CV base (sin optimizar por lote)", data.optimizado ? "ok" : "warn");
  } catch (e) {
    setStatus("Error: ¿servidor encendido?", "error");
  } finally {
    btnProponer.disabled = false;
  }
}

async function aceptar() {
  if (!cvActual) return;
  const ok = window.confirm(
    "Esto reemplazará tu perfil guardado con el CV propuesto (con respaldo automático) " +
    "y descargará el PDF.\n\n¿Continuar?"
  );
  if (!ok) return;
  setStatus("Guardando en tu perfil…", "info");
  btnAceptar.disabled = true;
  try {
    const r = await fetch(`${SERVER_URL}/aplicar_perfil`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ perfil: cvActual }),
    });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const data = await r.json();
    await descargarPdf();
    const dr = await fetch(`${SERVER_URL}/izicv/desactivar`, { method: "POST" });
    await cargarEstado();
    setStatus(dr.ok ? `Perfil guardado ✓ (respaldo: ${data.backup})` : "Perfil guardado, pero no pude desactivar IZICV", dr.ok ? "ok" : "warn");
  } catch (e) {
    setStatus("No pude guardar el perfil", "error");
    btnAceptar.disabled = false;
  }
}

async function descargarPdf() {
  if (!cvActual) return;
  const r = await fetch(`${SERVER_URL}/generar_cv_pdf`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ perfil: cvActual }),
  });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  const blob = await r.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `CV_${(cvActual.nombre || "CV").trim().replace(/\s+/g, "_")}.pdf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

btnProponer.addEventListener("click", proponer);
btnAceptar.addEventListener("click", aceptar);
btnRechazar.addEventListener("click", async () => {
  window.close();
});
btnDesactivar.addEventListener("click", async () => {
  await fetch(`${SERVER_URL}/izicv/desactivar`, { method: "POST" });
  setStatus("Modo IZICV desactivado", "warn");
  await cargarEstado();
  window.close();
});

cargarEstado();

"use strict";
// Painel do Food Rescue: fala com servidor.py (só leitura dos resultados; quem
// simula são os agentes SPADE, lançados pelo servidor como no terminal).

const $ = (s) => document.querySelector(s);
const el = (tag, attrs = {}, html = "") => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (html) e.innerHTML = html;
  return e;
};
const api = async (url, corpo) => {
  const r = await fetch(url, corpo ? { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(corpo) } : {});
  const d = await r.json();
  if (!r.ok) throw new Error(d.erro || r.statusText);
  return d;
};
const nome = (jid) => String(jid || "").split("@")[0];
const pct = (x) => (x == null ? "–" : Math.round(x * 100) + "%");
const kg = (x) => (x == null ? "–" : Math.round(x) + " kg");
const hora = (min) => {
  const m = Math.floor(18 * 60 + min);
  return String(Math.floor(m / 60) % 24).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0");
};
const esc = (s) => String(s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));

const ESTADO = { versao: "v2", info: null, resultado: null, ficheiro: null, linhasVistas: 0, aCorrer: false };

// ============================================================================
// Navegação
// ============================================================================
document.querySelectorAll("nav a[data-pag]").forEach((a) =>   // "v1 contra v2" é uma página à parte
  a.addEventListener("click", () => mostrarPagina(a.dataset.pag)));
function mostrarPagina(p) {
  document.querySelectorAll("nav a").forEach((a) => a.classList.toggle("ativo", a.dataset.pag === p));
  document.querySelectorAll(".pagina").forEach((s) => s.classList.toggle("ativa", s.id === "pag-" + p));
  if (p === "comparar") carregarComparacao();
  if (p === "mapa") desenharMapa();
  if (p === "siglas") carregarSiglas();
}

// Siglas e medidas: conteúdo em siglas.html (o mesmo que a página "v1 contra v2" mostra).
let siglasCarregadas = false;
async function carregarSiglas() {
  if (siglasCarregadas) return;
  try {
    const r = await fetch("siglas.html");
    if (r.ok) { $("#siglas-conteudo").innerHTML = await r.text(); siglasCarregadas = true; }
  } catch (e) {}
}
document.addEventListener("click", (e) => {   // índice do glossário: ir para a ficha
  const b = e.target.closest("[data-ir]");
  const alvo = b && document.getElementById(b.dataset.ir);
  if (!alvo) return;
  alvo.scrollIntoView({ behavior: "smooth", block: "start" });
  alvo.classList.add("gl-realce"); setTimeout(() => alvo.classList.remove("gl-realce"), 1600);
});

// ============================================================================
// Versões, cenários e parâmetros
// ============================================================================
async function iniciar() {
  const { versoes } = await api("/api/versoes");
  const sel = $("#sel-versao");
  sel.innerHTML = versoes.map((v) => `<option>${v}</option>`).join("");
  sel.value = versoes.includes("v2") ? "v2" : versoes[0];   // v2: a versão entregue; v1: linha de base
  sel.onchange = () => carregarVersao(sel.value);
  await carregarVersao(sel.value);
  await carregarCorridas();
  desenharComo();
  // abre logo a corrida mais recente, para o mapa e os resultados não ficarem vazios
  const { corridas } = await api("/api/corridas");
  if (corridas.length) await carregarResultado(corridas[0].ficheiro);
  // #mapa, #resultados, ... abre essa página; #mapa&t=300 põe o relógio no minuto 300
  const [pag, ...extra] = location.hash.slice(1).split("&");
  if (pag) mostrarPagina(pag);
  const t = extra.find((x) => x.startsWith("t="));
  if (t && ESTADO.resultado) { REP.t = +t.slice(2); $("#tempo").value = REP.t; atualizarMapa(); }
  vigiar();
}

async function carregarVersao(v) {
  ESTADO.versao = v;
  ESTADO.info = await api("/api/versao?v=" + v);
  const sel = $("#sel-cenario");
  sel.innerHTML = Object.entries(ESTADO.info.cenarios)
    .map(([n, c]) => `<option value="${n}" title="${esc(c.descricao)}">${n} — ${esc(c.descricao)}</option>`).join("");
  sel.value = "S1";
  sel.onchange = () => desenharParametros();
  desenharParametros();
  desenharEscolhaBateria();
}

function valoresDoCenario() {
  const cen = ESTADO.info.cenarios[$("#sel-cenario").value];
  const base = {};
  for (const p of ESTADO.info.parametros) base[p.nome] = p.valor;
  return Object.assign(base, cen.parametros || {});
}

function desenharParametros() {
  const cen = ESTADO.info.cenarios[$("#sel-cenario").value];
  const m = cen.mundo;
  $("#desc-cenario").innerHTML = `${esc(cen.descricao)}<br><span class="mudo">${m.restaurantes.length} restaurantes · ` +
    `${m.resgatadores.length} resgatadores · ${m.ongs.length} receptores · ${m.armazens.length} armazém(ns)</span>`;
  const valores = valoresDoCenario();
  const caixa = $("#params");
  caixa.innerHTML = "";
  for (const p of ESTADO.info.parametros) {
    const v = valores[p.nome];
    const linha = el("div", { class: "linha-param", "data-nome": p.nome, "data-base": JSON.stringify(v) });
    let controlo;
    if (p.tipo === "bool") {
      controlo = `<select><option value="true">ligado</option><option value="false">desligado</option></select>`;
    } else if (p.tipo === "prob") {
      controlo = `<div><input type="range" min="0" max="1" step="0.05" value="${v}"><div class="valor-range">${Math.round(v * 100)}%</div></div>`;
    } else {
      controlo = `<input type="number" step="${p.tipo === "float" ? 0.1 : 1}" min="${p.min ?? 0}" max="${p.max ?? 9999}" value="${v}">`;
    }
    linha.innerHTML = `<div class="nome">${esc(p.rotulo)}<small>${esc(p.ajuda)}</small></div>${controlo}`;
    const inp = linha.querySelector("input, select");
    if (p.tipo === "bool") inp.value = String(v);
    const atualizar = () => {
      if (p.tipo === "prob") linha.querySelector(".valor-range").textContent = Math.round(inp.value * 100) + "%";
      linha.classList.toggle("mudado", JSON.stringify(lerValor(p, inp)) !== linha.dataset.base);
    };
    inp.addEventListener("input", atualizar);
    caixa.appendChild(linha);
  }
}

function lerValor(p, inp) {
  if (p.tipo === "bool") return inp.value === "true";
  if (p.tipo === "int") return parseInt(inp.value, 10);
  return parseFloat(inp.value);
}

function parametrosMudados() {
  const out = {};
  for (const p of ESTADO.info.parametros) {
    const linha = document.querySelector(`.linha-param[data-nome="${p.nome}"]`);
    const v = lerValor(p, linha.querySelector("input, select"));
    if (JSON.stringify(v) !== linha.dataset.base) out[p.nome] = v;
  }
  return out;
}

$("#bt-repor").onclick = () => desenharParametros();

// ============================================================================
// Correr e acompanhar
// ============================================================================
$("#bt-correr").onclick = async () => {
  try {
    await api("/api/correr", { versao: ESTADO.versao, cenario: $("#sel-cenario").value,
      seed: parseInt($("#seed").value, 10) || 1, parametros: parametrosMudados() });
    $("#consola").innerHTML = "";
    ESTADO.linhasVistas = 0;
  } catch (e) { alert(e.message); }
};
$("#bt-parar").onclick = () => api("/api/parar", {});

function corLinha(l) {
  if (/RESUMO|═/.test(l)) return "titulo";
  if (/^\d\d:\d\d  > /.test(l)) return "ok";
  if (/^\d\d:\d\d  x /.test(l) || /Traceback|Error/.test(l)) return "mau";
  if (/^\d\d:\d\d  ! /.test(l) || /AVISO/.test(l)) return "aviso";
  return "";
}

async function vigiar() {
  let ultimoOcupado = false;
  for (;;) {
    try {
      const e = await api("/api/estado?desde=" + ESTADO.linhasVistas);
      ESTADO.linhasVistas = e.total;
      $("#ponto").classList.toggle("on", e.ocupado);
      $("#estado-txt").textContent = e.ocupado ? (e.tipo === "bateria" ? "bateria a correr…" : "simulação a correr…") : "parado";
      $("#bt-correr").disabled = e.ocupado;
      $("#bt-bateria").disabled = e.ocupado;
      $("#bt-parar").style.display = e.ocupado ? "" : "none";
      const destino = e.tipo === "bateria" ? $("#bat-consola") : $("#consola");
      if (e.linhas.length) {
        if (destino.textContent === "—" || destino.textContent.startsWith("Ainda")) destino.innerHTML = "";
        const frag = document.createDocumentFragment();
        for (const l of e.linhas) frag.appendChild(el("div", { class: corLinha(l) }, esc(l) || "&nbsp;"));
        destino.appendChild(frag);
        destino.scrollTop = destino.scrollHeight;
        const ultHora = [...e.linhas].reverse().find((l) => /^\d\d:\d\d /.test(l));
        if (ultHora) $("#sim-info").textContent = "hora simulada " + ultHora.slice(0, 5) + " · " + e.segundos + " s";
      }
      if (ultimoOcupado && !e.ocupado) {
        if (e.tipo === "corrida" && e.codigo === 0) { await carregarResultado(); carregarCorridas(); }
        if (e.tipo === "bateria") { carregarComparacao(); }
      }
      ultimoOcupado = e.ocupado;
    } catch (err) { /* servidor a reiniciar */ }
    await new Promise((r) => setTimeout(r, 600));
  }
}

// "20261123-192512__v2__S1__seed5.json" -> { quando: "23/11 19:25", v: "v2", cen: "S1", seed: "5" }
function lerNomeCorrida(f) {
  const [q, v, cen, s] = f.replace(".json", "").split("__");
  return { quando: q.slice(6, 8) + "/" + q.slice(4, 6) + " " + q.slice(9, 11) + ":" + q.slice(11, 13), v, cen, seed: s.replace("seed", "") };
}

async function carregarCorridas() {
  const { corridas } = await api("/api/corridas");
  preencherCorridasMapa(corridas);
  const t = $("#tab-corridas");
  if (!corridas.length) { t.innerHTML = "<tr><td class='mudo'>Nenhuma ainda.</td></tr>"; return; }
  t.innerHTML = "<tr><th>Quando</th><th>Versão</th><th>Cenário</th><th>Seed</th><th></th></tr>" +
    corridas.map((c) => {
      const n = lerNomeCorrida(c.ficheiro);
      return `<tr><td>${n.quando}</td><td>${n.v}</td><td>${n.cen}</td><td>${n.seed}</td>` +
        `<td class="n"><button class="botao sec" style="padding:2px 10px" data-f="${c.ficheiro}">abrir</button></td></tr>`;
    }).join("");
  t.querySelectorAll("button").forEach((b) => (b.onclick = () => carregarResultado(b.dataset.f, true)));
}

// Mapa: escolher entre as 5 corridas mais recentes (a que está aberta entra sempre na lista,
// mesmo que seja mais antiga, por ter sido aberta na tabela de "Simular").
const N_CORRIDAS_MAPA = 5;
function preencherCorridasMapa(corridas) {
  const sel = $("#sel-corrida-mapa");
  const lista = corridas.slice(0, N_CORRIDAS_MAPA).map((c) => c.ficheiro);
  const aberta = ESTADO.ficheiro || lista[0];
  if (aberta && !lista.includes(aberta)) lista.push(aberta);
  if (!lista.length) { sel.innerHTML = "<option>nenhuma ainda</option>"; sel.disabled = true; return; }
  sel.disabled = false;
  sel.innerHTML = lista.map((f) => {
    const n = lerNomeCorrida(f);
    return `<option value="${esc(f)}">${n.quando} · ${n.v} · ${n.cen} · seed ${n.seed}</option>`;
  }).join("");
  sel.value = aberta;
  sel.onchange = () => carregarResultado(sel.value);
}
$("#bt-atualizar").onclick = carregarCorridas;

async function carregarResultado(ficheiro, irPara) {
  ESTADO.resultado = await api("/api/resultado" + (ficheiro ? "?ficheiro=" + encodeURIComponent(ficheiro) : ""));
  ESTADO.ficheiro = ficheiro || null;             // null: a corrida que acabou de correr (a mais recente)
  const sel = $("#sel-corrida-mapa");
  if (ficheiro && [...sel.options].some((o) => o.value === ficheiro)) sel.value = ficheiro;
  else if (ficheiro) carregarCorridas();          // aberta na tabela e fora das 5 últimas: entra na lista
  prepararRepeticao();
  desenharResultados();
  desenharMapa();
  if (irPara) mostrarPagina("resultados");
}

// ============================================================================
// Resultados de uma corrida
// ============================================================================
const CORES = { verde: "#2e7d5b", azul: "#2f6fa3", laranja: "#d9822b", vermelho: "#c0392b",
  roxo: "#6c4f9c", teal: "#1f8a8a", cinza: "#9aa5ad" };

function barras(itens, cor, unidade = " kg", max) {
  const m = max || Math.max(1, ...itens.map((i) => i[1]));
  return `<div class="barras">` + itens.map(([rot, v, c]) =>
    `<div class="item"><div>${esc(rot)}</div><div class="trilho"><div class="enchimento" style="width:${(100 * v) / m}%;background:${c || cor}"></div></div>` +
    `<div class="num">${Math.round(v * 10) / 10}${unidade}</div></div>`).join("") + `</div>`;
}

function desenharResultados() {
  const R = ESTADO.resultado; if (!R) return;
  const r = R.resumo, ev = R.eventos;
  const receptores = r.kg_direto_receptores + r.kg_armazem_para_receptores;
  const desperd = r.kg_descartados + r.kg_perdidos;
  const mud = Object.entries(R.parametros_mudados || {}).map(([k, v]) => `${k}=${v}`).join(", ");
  $("#res-sub").innerHTML = `<b>${R.cenario}</b> · seed ${R.seed} · ${esc(R.descricao)}` + (mud ? ` · <span style="color:var(--laranja)">mudado: ${esc(mud)}</span>` : "") +
    ` · noite das 18:00 às ${hora(r.duracao_min)}`;

  // por receptor e por resgatador
  const porReceptor = {};
  for (const o of R.mundo.ongs) porReceptor[o.nome] = 0;
  const porResg = {};
  for (const g of R.mundo.resgatadores) porResg[g.nome] = { viagens: 0, km: 0, desistiu: 0, falta: 0, caixa: 0, caminho: 0 };
  for (const e of ev) {
    if (e.evento === "entrega_aceita" && e.agente in porReceptor) porReceptor[e.agente] += e.kg;
    const g = porResg[e.agente];
    if (!g) continue;
    if (e.evento === "lote_recolhido") g.viagens++;
    if (e.evento === "viagem") g.km += e.km || 0;
    if (e.evento === "imprevisto") {
      if (e.tipo === "desistiu") g.desistiu++;
      else if (e.tipo === "não aparece") g.falta++;
      else if (/caixa/.test(e.tipo)) g.caixa++;
      else g.caminho++;
    }
  }
  const total = r.kg_gerados || 1;
  const seg = [
    ["Direto às ONGs", r.kg_direto_receptores, CORES.verde],
    ["Via armazém", r.kg_armazem_para_receptores, CORES.teal],
    ["Em estoque", r.kg_em_estoque_no_fim, CORES.azul],
    ["Desperdiçado", desperd, CORES.vermelho],
    ["Por resolver", Math.max(0, r.kg_por_resolver_no_fim || 0), CORES.cinza],
  ].filter((s) => s[1] > 0.5);

  const motivos = Object.entries(r.desperdicio_por_motivo || {}).sort((a, b) => b[1] - a[1]);
  const necessidade = Object.fromEntries(R.mundo.ongs.map((o) => [o.nome, o.necessidade_kg]));

  $("#res-conteudo").innerHTML = `
  <div class="kpis">
    <div class="kpi k-verde"><div class="v">${pct(r.taxa_de_resgate)}</div><div class="r">Taxa de resgate<br>${kg(receptores)} chegaram a quem precisa</div><div class="ic">🍲</div></div>
    <div class="kpi k-teal"><div class="v">${pct(r.taxa_sem_desperdicio)}</div><div class="r">Sem desperdício<br>entregue + em estoque</div><div class="ic">♻</div></div>
    <div class="kpi k-vermelho"><div class="v">${kg(desperd)}</div><div class="r">Desperdiçado<br>${pct(desperd / total)} do oferecido</div><div class="ic">🗑</div></div>
    <div class="kpi k-laranja"><div class="v">${r.recuperadas_em_nova_tentativa}/${r.partes_com_falha_de_transporte}</div><div class="r">Falhas recuperadas<br>desistências e no-shows</div><div class="ic">🔁</div></div>
    <div class="kpi k-azul"><div class="v">${r.tempo_oferta_entrega_min ? Math.round(r.tempo_oferta_entrega_min) + " min" : "–"}</div><div class="r">Oferta → entrega<br>tempo médio</div><div class="ic">⏱</div></div>
    <div class="kpi k-roxo"><div class="v">${Math.round(r.mensagens_por_entrega || 0)}</div><div class="r">Mensagens por entrega<br>${r.mensagens} no total</div><div class="ic">✉</div></div>
  </div>
  <div class="grelha g2">
    <div class="cartao topo-verde"><h3>Para onde foi a comida <span class="mudo">${kg(r.kg_gerados)} oferecidos em ${r.lotes_gerados} lotes</span></h3><div class="corpo">
      <div class="empilhada">${seg.map(([n, v, c]) => `<div style="width:${(100 * v) / total}%;background:${c}" title="${n}: ${Math.round(v)} kg">${v / total > 0.07 ? Math.round((100 * v) / total) + "%" : ""}</div>`).join("")}</div>
      <div class="legenda">${seg.map(([n, v, c]) => `<span><i style="background:${c}"></i>${n} · ${Math.round(v)} kg</span>`).join("")}</div>
      <h4 style="margin:18px 0 6px">Desperdício por motivo</h4>
      ${motivos.length ? barras(motivos.map(([m, v]) => [m, v]), CORES.vermelho) : "<p class='mudo'>Nada desperdiçado.</p>"}
    </div></div>
    <div class="cartao topo-verde"><h3>Quanto recebeu cada receptor <span class="mudo">equidade (Jain) ${r.equidade_jain}</span></h3><div class="corpo">
      ${barras(Object.entries(porReceptor).map(([n, v]) => [`${n} (precisa ${necessidade[n]} kg + consumo)`, v]), CORES.verde)}
      <h4 style="margin:18px 0 6px">Outros indicadores</h4>
      <table class="tab">
        <tr><td>Entrega direta (sem passar pelo armazém)</td><td class="n">${pct(r.taxa_entrega_direta)}</td></tr>
        <tr><td>km por kg entregue</td><td class="n">${r.km_por_kg_entregue}</td></tr>
        <tr><td>Violações da cadeia de frio</td><td class="n">${r.violacoes_cadeia_frio}</td></tr>
        <tr><td>Lotes mal rotulados apanhados na recolha</td><td class="n">${r.mal_rotulados_detetados}</td></tr>
        <tr><td>Conflitos de concorrência (dois doadores, um resgatador)</td><td class="n">${r.conflitos_de_concorrencia}</td></tr>
        <tr><td>Armazém: espera média até guardar</td><td class="n">${r.espera_armazem_min ?? "–"} min</td></tr>
        <tr><td>Armazém: operadores ocupados</td><td class="n">${pct(r.utilizacao_operadores)}</td></tr>
        <tr><td>Descartado no fecho pelos restaurantes</td><td class="n">${kg(r.kg_descartados_no_fecho)}</td></tr>
      </table>
    </div></div>
  </div>
  <div class="grelha g2" style="margin-top:16px">
    <div class="cartao"><h3>Resgatadores</h3><div class="corpo" style="overflow:auto"><table class="tab">
      <tr><th>Resgatador</th><th>Veículo</th><th class="n">Viagens</th><th class="n">km</th><th class="n">Desistiu</th><th class="n">Faltou</th><th class="n">Caixa falhou</th></tr>
      ${R.mundo.resgatadores.map((g) => { const s = porResg[g.nome]; return `<tr><td>${g.nome}</td><td>${g.capacidade_kg} kg${g.caixa_termica ? ", caixa" : ""}</td><td class="n">${s.viagens}</td><td class="n">${Math.round(s.km)}</td><td class="n">${s.desistiu}</td><td class="n">${s.falta}</td><td class="n">${s.caixa}</td></tr>`; }).join("")}
    </table></div></div>
    <div class="cartao"><h3>Sobras no fim da noite</h3><div class="corpo" style="overflow:auto">
      ${(r.sobras || []).length ? `<table class="tab"><tr><th>Lote</th><th>Tipo</th><th class="n">kg</th><th>Onde</th><th>O que se fez</th></tr>` +
        r.sobras.map((s) => `<tr><td>${s.lote}</td><td>${s.categoria}</td><td class="n">${s.kg}</td><td>${s.onde}</td><td>${esc(s.feito)}<br><span class="mudo">${esc(s.porque)}</span></td></tr>`).join("") + "</table>"
        : "<p class='mudo'>Nenhuma: tudo foi entregue ou já tinha destino.</p>"}
    </div></div>
  </div>`;
}

// ============================================================================
// Mapa animado (repetição da corrida a partir dos eventos)
// ============================================================================
const REP = { movs: {}, max: 600, t: 0, a_tocar: false, pos: {}, nos: {} };

function tipoResg(n) { return n.startsWith("carro") ? "🚗" : n.startsWith("bicicarga") ? "🛺" : "🚲"; }

function prepararRepeticao() {
  const R = ESTADO.resultado; if (!R) return;
  const E = R.mundo.escala_s || 0.05;
  const posDe = {};
  for (const r of R.mundo.restaurantes) posDe[r.nome] = r.pos;
  for (const o of R.mundo.ongs) posDe[o.nome] = o.pos;
  for (const a of R.mundo.armazens) posDe[a.nome] = a.pos;
  const atual = {}, movs = {};
  for (const g of R.mundo.resgatadores) { atual[g.nome] = g.pos; movs[g.nome] = []; }
  const pendente = {};   // resgatador -> {lote, t, origem}
  const ev = R.eventos.map((e) => ({ ...e, m: e.t_s / E }));
  for (let i = 0; i < ev.length; i++) {
    const e = ev[i];
    if (e.evento === "resgatador_escolhido") {
      pendente[nome(e.resgatador)] = { lote: e.lote, t: e.m, origem: posDe[e.agente] };
    } else if ((e.evento === "lote_recolhido" || e.evento === "recolha_recusada") && pendente[e.agente]) {
      const p = pendente[e.agente];
      movs[e.agente].push({ t0: p.t, t1: e.m, de: atual[e.agente], para: p.origem, carga: false });
      atual[e.agente] = p.origem;
      if (e.evento === "lote_recolhido") {
        // destino: o próximo evento de entrega deste lote
        const f = ev.slice(i + 1).find((x) => x.lote === e.lote && ["entrega_aceita", "entrega_recusada", "lote_desaparecido"].includes(x.evento));
        if (f && posDe[f.agente]) {
          movs[e.agente].push({ t0: e.m, t1: f.m, de: p.origem, para: posDe[f.agente], carga: true, kg: e.kg });
          atual[e.agente] = posDe[f.agente];
        }
      }
      delete pendente[e.agente];
    }
  }
  REP.movs = movs; REP.ev = ev; REP.posDe = posDe;
  REP.max = Math.ceil(R.resumo.duracao_min || 600);
  REP.t = 0;
  REP.a_tocar = false; $("#bt-play").textContent = "▶";   // trocar de corrida para a repetição
  $("#tempo").max = REP.max; $("#tempo").value = 0;
  $("#mapa-sub").textContent = `${R.cenario} · seed ${R.seed} — ${R.descricao}`;
}

function posResg(nomeR, t) {
  const g = ESTADO.resultado.mundo.resgatadores.find((x) => x.nome === nomeR);
  let p = g.pos, carga = false;
  for (const m of REP.movs[nomeR]) {
    if (t >= m.t1) { p = m.para; continue; }
    if (t >= m.t0) {
      const f = (t - m.t0) / Math.max(0.01, m.t1 - m.t0);
      return { x: m.de[0] + (m.para[0] - m.de[0]) * f, y: m.de[1] + (m.para[1] - m.de[1]) * f, carga: m.carga };
    }
    break;
  }
  return { x: p[0], y: p[1], carga };
}

function desenharMapa() {
  const R = ESTADO.resultado;
  const svg = $("#mapa");
  if (!R) { svg.setAttribute("viewBox", "0 0 800 200"); svg.innerHTML = `<text x="400" y="100" text-anchor="middle" fill="#888">Corre uma simulação (ou abre uma anterior) para ver o mapa.</text>`; return; }
  const W = R.mundo;
  const todos = [...W.restaurantes, ...W.ongs, ...W.armazens, ...W.resgatadores].map((x) => x.pos);
  const maxX = Math.max(9, ...todos.map((p) => p[0])), maxY = Math.max(9, ...todos.map((p) => p[1]));
  const u = Math.min(900 / (maxX + 1), 560 / (maxY + 1)), pad = 30;
  const X = (x) => pad + x * u, Y = (y) => pad + (maxY - y) * u;
  // Ícones e nomes crescem com a escala: num mapa de um bairro (S1, ~56 por km) ficam 1,24x maiores
  // do que no S1×2 (dois bairros, ~45 por km), onde já se liam bem.
  const k = Math.min(1.5, Math.max(1, u / 45));
  REP.k = k;
  const larg = X(maxX) + pad, alt = Y(0) + pad;
  svg.setAttribute("viewBox", `0 0 ${larg} ${alt}`);
  let s = "";
  for (let i = 0; i <= maxX; i++) s += `<line x1="${X(i)}" y1="${Y(0)}" x2="${X(i)}" y2="${Y(maxY)}" stroke="#eef1f4"/>`;
  for (let j = 0; j <= maxY; j++) s += `<line x1="${X(0)}" y1="${Y(j)}" x2="${X(maxX)}" y2="${Y(j)}" stroke="#eef1f4"/>`;
  s += `<text x="${X(maxX)}" y="${alt - 8}" text-anchor="end" font-size="11" fill="#9aa5ad">1 quadrado = 1 km</text>`;
  const no = (x, y, emo, cor, rot, id) => `<g class="no" ${id ? `id="${id}"` : ""} transform="translate(${X(x)},${Y(y)}) scale(${k})">` +
    `<circle r="16" fill="${cor}" opacity=".18"/><circle r="12" fill="#fff" stroke="${cor}" stroke-width="2"/>` +
    `<text text-anchor="middle" dy="5" font-size="14">${emo}</text>` +
    `<text text-anchor="middle" y="29" font-size="10.5" fill="#3f4a52">${rot}</text></g>`;
  for (const a of W.armazens) s += `<g transform="translate(${X(a.pos[0])},${Y(a.pos[1])}) scale(${k})"><rect x="-17" y="-17" width="34" height="34" rx="5" fill="#fff" stroke="${CORES.azul}" stroke-width="2"/><text text-anchor="middle" dy="6" font-size="17">🏭</text><text text-anchor="middle" y="31" font-size="10.5" fill="#3f4a52">${a.nome}</text><text id="stk-${a.nome}" text-anchor="middle" y="-22" font-size="10.5" font-weight="700" fill="${CORES.azul}"></text></g>`;
  for (const r of W.restaurantes) s += no(r.pos[0], r.pos[1], "🍽", CORES.laranja, r.nome.replace("restaurante", "rest."), "");
  for (const o of W.ongs) {
    s += no(o.pos[0], o.pos[1], o.nome.startsWith("abrigo") ? "⛺" : "🏠", CORES.verde, o.nome, "");
    s += `<g transform="translate(${X(o.pos[0]) - 15 * k},${Y(o.pos[1]) + 33 * k}) scale(${k})"><rect width="30" height="4" fill="#e3e8ec"/><rect id="enc-${o.nome}" width="0" height="4" fill="${CORES.verde}"/></g>`;
  }
  for (const g of W.resgatadores) s += `<g id="rg-${g.nome}"><circle r="11" fill="#fff" stroke="#555" stroke-width="1.2"/><text text-anchor="middle" dy="4.5" font-size="13">${tipoResg(g.nome)}</text><text class="rot" text-anchor="middle" y="-14" font-size="9.5" fill="#555">${g.nome}</text></g>`;
  svg.innerHTML = s;
  atualizarMapa();
}

function atualizarMapa() {
  const R = ESTADO.resultado; if (!R || !REP.ev) return;
  const t = REP.t;
  $("#relogio").textContent = hora(t);
  for (const g of R.mundo.resgatadores) {
    const p = posResg(g.nome, t);
    const n = document.getElementById("rg-" + g.nome); if (!n) continue;
    const u = n.ownerSVGElement;
    // recalcular escala igual a desenharMapa
    const vb = u.viewBox.baseVal;
    const W = R.mundo;
    const todos = [...W.restaurantes, ...W.ongs, ...W.armazens, ...W.resgatadores].map((x) => x.pos);
    const maxX = Math.max(9, ...todos.map((q) => q[0])), maxY = Math.max(9, ...todos.map((q) => q[1]));
    const uu = Math.min(900 / (maxX + 1), 560 / (maxY + 1)), pad = 30;
    n.setAttribute("transform", `translate(${pad + p.x * uu},${pad + (maxY - p.y) * uu}) scale(${REP.k || 1})`);
    n.querySelector("circle").setAttribute("stroke", p.carga ? CORES.laranja : "#555");
    n.querySelector("circle").setAttribute("stroke-width", p.carga ? 3 : 1.2);
  }
  // contadores, receptores e estoque até ao instante t
  let entregue = 0, perdido = 0, gerado = 0;
  const rec = {}, stock = {};
  for (const e of REP.ev) {
    if (e.m > t) break;
    if (e.evento === "lote_gerado") gerado += e.kg;
    if (e.evento === "entrega_aceita" && e.agente in REP.posDe && !e.agente.startsWith("armazem")) { entregue += e.kg; rec[e.agente] = (rec[e.agente] || 0) + e.kg; }
    if (e.evento === "lote_descartado" || e.evento === "lote_perdido") perdido += e.kg;
    if (e.evento === "lote_armazenado") stock[e.agente] = (stock[e.agente] || 0) + e.kg;
    if (e.agente.startsWith("armazem") && e.evento === "lote_entregue") stock[e.agente] = (stock[e.agente] || 0) - e.kg;
    if (e.agente.startsWith("armazem") && e.evento === "lote_descartado") stock[e.agente] = (stock[e.agente] || 0) - e.kg;
  }
  for (const o of R.mundo.ongs) {
    const b = document.getElementById("enc-" + o.nome);
    // recebido face ao que já podia ter recebido: necessidade inicial + o que distribuiu até agora
    const capacidade = o.necessidade_kg + ((o.consumo_kg_h || 0) * t) / 60;
    if (b) b.setAttribute("width", Math.min(30, (30 * (rec[o.nome] || 0)) / capacidade));
  }
  for (const a of R.mundo.armazens) {
    const s = document.getElementById("stk-" + a.nome);
    if (s) s.textContent = Math.max(0, Math.round(stock[a.nome] || 0)) + " kg";
  }
  $("#contadores").innerHTML = `<span>Oferecido <b>${Math.round(gerado)} kg</b></span><span style="color:${CORES.verde}">Entregue <b>${Math.round(entregue)} kg</b></span>` +
    `<span style="color:${CORES.vermelho}">Desperdiçado <b>${Math.round(perdido)} kg</b></span>`;
  // feed
  const linhas = [];
  for (const e of REP.ev) {
    if (e.m > t) break;
    const txt = textoEvento(e);
    if (txt) linhas.push(txt);
  }
  $("#feed").innerHTML = linhas.slice(-60).reverse().map(([c, x, m]) => `<div class="${c}"><span class="t">${hora(m)}</span>${esc(x)}</div>`).join("");
}

function textoEvento(e) {
  if (e.evento === "lote_gerado") return ["", `${e.agente} oferece ${e.lote}: ${e.categoria} ${e.kg} kg`, e.m];
  if (e.evento === "lote_entregue") return ["ok", `${e.lote} ${e.kg} kg ${e.tipo_destino === "armazem" ? "guardados no" : "entregues a"} ${nome(e.destino)}`, e.m];
  if (e.evento === "lote_descartado" || e.evento === "lote_perdido") return ["mau", `${e.lote} ${e.kg} kg perdidos: ${e.motivo}`, e.m];
  if (e.evento === "imprevisto") return ["aviso", `${e.agente}: ${e.tipo} (${e.lote})`, e.m];
  if (e.evento === "recolha_recusada") return ["aviso", `${e.agente} recusou ${e.lote} na recolha (lote quente)`, e.m];
  if (e.evento === "lote_recolhido") return ["", `${e.agente} recolheu ${e.lote} (${e.kg} kg)`, e.m];
  return null;
}

$("#tempo").oninput = (e) => { REP.t = +e.target.value; atualizarMapa(); };
$("#bt-play").onclick = () => {
  REP.a_tocar = !REP.a_tocar;
  $("#bt-play").textContent = REP.a_tocar ? "❚❚" : "▶";
  if (REP.a_tocar && REP.t >= REP.max) REP.t = 0;
  let antes = performance.now();
  const passo = (agora) => {
    if (!REP.a_tocar) return;
    const dt = (agora - antes) / 1000; antes = agora;
    REP.t = Math.min(REP.max, REP.t + dt * +$("#velocidade").value);
    $("#tempo").value = REP.t;
    atualizarMapa();
    if (REP.t >= REP.max) { REP.a_tocar = false; $("#bt-play").textContent = "▶"; return; }
    requestAnimationFrame(passo);
  };
  requestAnimationFrame(passo);
};

// ============================================================================
// Comparar cenários (bateria)
// ============================================================================
const METRICAS = [
  ["taxa_de_resgate", "Taxa de resgate", "pct"], ["taxa_sem_desperdicio", "Sem desperdício", "pct"],
  ["taxa_entrega_direta", "Entrega direta", "pct"], ["kg_descartados", "Desperdiçado (kg)", "kg"],
  ["kg_em_estoque_no_fim", "Em estoque no fim (kg)", "kg"], ["tempo_oferta_entrega_min", "Oferta → entrega (min)", "n"],
  ["taxa_de_recuperacao", "Recuperação de falhas", "pct"], ["km_por_kg_entregue", "km por kg", "n"],
  ["equidade_jain", "Equidade (Jain)", "n"], ["mensagens_por_entrega", "Mensagens por entrega", "n"],
  ["utilizacao_operadores", "Operadores ocupados", "pct"],
];
$("#sel-metrica").innerHTML = METRICAS.map(([k, r]) => `<option value="${k}">${r}</option>`).join("");
$("#sel-metrica").onchange = () => carregarComparacao();

const fmt = (v, tipo) => v == null ? "–" : tipo === "pct" ? Math.round(v * 100) + "%" : tipo === "kg" ? Math.round(v) : (Math.round(v * 100) / 100);

async function carregarComparacao() {
  const versoes = [...$("#sel-versao").options].map((o) => o.value);
  const dados = {};
  for (const v of versoes) dados[v] = await api("/api/bateria?v=" + v);
  const chave = $("#sel-metrica").value;
  const [, rotulo, tipo] = METRICAS.find((m) => m[0] === chave);
  const cens = [...new Set(versoes.flatMap((v) => Object.keys(dados[v])))];
  if (!cens.length) { $("#cmp-grafico").innerHTML = "<p class='mudo'>Ainda não há bateria. Corre uma na página Bateria de testes.</p>"; $("#cmp-tabela").innerHTML = ""; return; }
  const max = Math.max(...cens.flatMap((c) => versoes.map((v) => (dados[v][c] || {})[chave + "_min_max"]?.[1] ?? (dados[v][c] || {})[chave] ?? 0)), tipo === "pct" ? 1 : 0.0001);
  const corV = { v1: CORES.verde, v2: CORES.laranja };
  let g = `<div class="legenda" style="margin-bottom:8px">${versoes.map((v) => `<span><i style="background:${corV[v]}"></i>${v}</span>`).join("")}<span class="mudo">traço = mínimo–máximo entre corridas</span></div>`;
  for (const c of cens) {
    g += `<div style="display:grid;grid-template-columns:150px 1fr;gap:10px;align-items:center;margin:8px 0"><div><b>${c}</b><br><span class="mudo">${(dados[versoes[0]][c] || dados[versoes[1]]?.[c] || {}).corridas || "?"} corridas</span></div><div>`;
    for (const v of versoes) {
      const d = dados[v][c]; if (!d) continue;
      const val = d[chave], mm = d[chave + "_min_max"];
      g += `<div style="display:flex;gap:10px;align-items:center;margin:3px 0"><div style="position:relative;flex:1;height:18px;background:#f2f4f6;border-radius:3px">` +
        `<div style="height:100%;width:${(100 * (val || 0)) / max}%;background:${corV[v]};border-radius:3px"></div>` +
        (mm ? `<div style="position:absolute;top:8px;height:2px;background:#1f2933;left:${(100 * mm[0]) / max}%;width:${(100 * (mm[1] - mm[0])) / max}%"></div>` : "") +
        `</div><span style="width:95px;font-size:12.5px;font-variant-numeric:tabular-nums">${v} · <b>${fmt(val, tipo)}</b></span></div>`;
    }
    g += `</div></div>`;
  }
  $("#cmp-grafico").innerHTML = g;
  const col = METRICAS.filter((m) => ["taxa_de_resgate", "taxa_sem_desperdicio", "taxa_entrega_direta", "kg_descartados", "kg_em_estoque_no_fim", "tempo_oferta_entrega_min", "taxa_de_recuperacao", "km_por_kg_entregue", "equidade_jain", "mensagens_por_entrega"].includes(m[0]));
  let t = `<table class="tab"><tr><th>Versão</th><th>Cenário</th><th class="n">Corridas</th>${col.map(([, r]) => `<th class="n">${r}</th>`).join("")}</tr>`;
  for (const c of cens) for (const v of versoes) {
    const d = dados[v][c]; if (!d) continue;
    t += `<tr class="${v === "v2" ? "destaque" : ""}"><td>${v}</td><td style="white-space:nowrap" title="${esc(d.descricao || "")}">${c}</td><td class="n">${d.corridas}</td>${col.map(([k, , tp]) => `<td class="n">${fmt(d[k], tp)}</td>`).join("")}</tr>`;
  }
  $("#cmp-tabela").innerHTML = t + "</table>";
}

// ============================================================================
// Bateria
// ============================================================================
function desenharEscolhaBateria() {
  const cens = Object.keys(ESTADO.info.cenarios);
  $("#bat-cenarios").innerHTML = cens.map((c) => `<label style="display:block;margin:3px 0"><input type="checkbox" value="${c}" ${["S1", "S2", "S3", "S4"].includes(c) ? "checked" : ""}> <b>${c}</b> <span class="mudo">${esc(ESTADO.info.cenarios[c].descricao)}</span></label>`).join("");
  const est = () => {
    const n = document.querySelectorAll("#bat-cenarios input:checked").length * (+$("#bat-corridas").value || 1);
    $("#bat-estimativa").textContent = `${n} corridas · cerca de ${Math.ceil((n * 45) / 60)} min.`;
  };
  document.querySelectorAll("#bat-cenarios input").forEach((i) => (i.onchange = est));
  $("#bat-corridas").oninput = est; est();
}
$("#bt-bateria").onclick = async () => {
  const cenarios = [...document.querySelectorAll("#bat-cenarios input:checked")].map((i) => i.value);
  if (!cenarios.length) return alert("Escolhe pelo menos um cenário.");
  try {
    await api("/api/bateria", { versao: ESTADO.versao, cenarios, corridas: +$("#bat-corridas").value || 5 });
    $("#bat-consola").innerHTML = ""; ESTADO.linhasVistas = 0;
  } catch (e) { alert(e.message); }
};

// ============================================================================
// Como funciona
// ============================================================================
function desenharComo() {
  const A = [
    ["🍽", CORES.laranja, "Restaurante (doador)", "Gera os lotes do fim do dia e conduz as negociações: oferece às ONGs, manda o excedente ao armazém e contrata um resgatador para cada parte. Guarda a reputação de cada resgatador."],
    ["🚗", "#555", "Resgatador (voluntário)", "Carro, bicicleta de carga ou bicicleta. Recusa o que não consegue cumprir (ocupado, capacidade, sem caixa térmica, viagem longa para frio) e propõe o tempo da viagem. Verifica a temperatura na recolha."],
    ["🏠", CORES.verde, "ONG / abrigo (receptor)", "Propõe os kg de que precisa e reserva-os (nada é prometido duas vezes). Inspeciona à chegada e distribui um tanto por hora, o que liberta espaço."],
    ["🏭", CORES.azul, "Armazém (serviço)", "Guarda o excedente em zonas (seco, refrigerado, congelado) com operadores internos e volta a oferecê-lo às ONGs, o que vence primeiro primeiro. Não decide por ninguém."],
  ];
  $("#como-agentes").innerHTML = A.map(([e, c, t, d]) => `<div class="cartao"><div class="corpo agente"><div class="emo" style="background:${c}22">${e}</div><div><h4>${t}</h4><p>${d}</p></div></div></div>`).join("");
}

iniciar();

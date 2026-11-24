// Apresentação Food Rescue Descentralizado (v2, com a v1 como linha de base) — gerada com pptxgenjs.
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const path = require("path");
const { applyTheme } = require(process.env.SKILL_DIR + "/scripts/apply_theme.js");

const OUT = process.argv[2] || "deck.pptx";
const DIR = __dirname;

const THEME = {
  name: "Food Rescue",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1F2933", lt1: "FFFFFF", dk2: "1F4D3A", lt2: "EEF3F0",
    accent1: "2E7D5B", accent2: "D9822B", accent3: "2F6FA3", accent4: "C0392B",
    accent5: "1F8A8A", accent6: "6B7280", hlink: "2F6FA3", folHlink: "6C4F9C",
  },
};
const HEX = { verde: "2E7D5B", laranja: "D9822B", azul: "2F6FA3", vermelho: "C0392B", teal: "1F8A8A",
  cinza: "6B7280", texto: "1F2933", escuro: "1F4D3A", tint: "EEF3F0", grelha: "DDE3E8", branco: "FFFFFF" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Food Rescue Descentralizado";
pres.author = "Victor, Joe, Rodrigo, Marvin";
pres.subject = "ISIA 2026/27, tema K";
const C = pres.SchemeColor;
const P = { verde: C.accent1, laranja: C.accent2, azul: C.accent3, vermelho: C.accent4, teal: C.accent5,
  cinza: C.accent6, texto: C.text1, escuro: C.text2, tint: C.background2, branco: C.background1 };

const W = 13.333, M = 0.6;

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "TITULO",
  background: { color: P.escuro },
  objects: [],
});
pres.defineSlideMaster({
  title: "CONTEUDO",
  background: { color: P.branco },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 1.05,
      fontSize: 28, bold: true, color: P.texto, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Food Rescue Descentralizado · ISIA 2026/27 · tema K",
      options: { x: M, y: 7.08, w: 7, h: 0.3, fontSize: 10, color: P.cinza, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.08, w: 0.6, h: 0.3, fontSize: 10, color: P.cinza, align: "right" },
});
pres.defineSlideMaster({
  title: "ANEXO",
  background: { color: P.branco },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 0.9,
      fontSize: 24, bold: true, color: P.texto, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Anexo · Food Rescue Descentralizado",
      options: { x: M, y: 7.08, w: 7, h: 0.3, fontSize: 10, color: P.cinza, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.08, w: 0.6, h: 0.3, fontSize: 10, color: P.cinza, align: "right" },
});

// ---------------------------------------------------------------- helpers
const iconCache = {};
async function icone(nome, cor = "#FFFFFF") {
  const k = nome + cor;
  if (iconCache[k]) return iconCache[k];
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(fa[nome], { color: cor, size: 256 }));
  const buf = await sharp(Buffer.from(svg)).resize(256, 256).png().toBuffer();
  return (iconCache[k] = "image/png;base64," + buf.toString("base64"));
}
async function circuloIcone(s, nome, x, y, d, corFundo, objectName) {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: corFundo }, line: { type: "none" }, objectName: objectName + " fundo" });
  const pad = d * 0.24;
  s.addImage({ data: await icone(nome), x: x + pad, y: y + pad, w: d - 2 * pad, h: d - 2 * pad, objectName: objectName + " ícone",
    altText: nome });
}
function cartao(s, x, y, w, h, nome, cor = P.tint) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: cor }, line: { type: "none" }, objectName: nome });
}
function texto(s, t, o) { s.addText(t, { isTextBox: true, fontSize: 14, color: P.texto, valign: "top", margin: 0, ...o }); }
function seta(s, x1, y1, x2, y2, cor, o = {}) {
  const x = Math.min(x1, x2), y = Math.min(y1, y2), w = Math.abs(x2 - x1), h = Math.abs(y2 - y1);
  s.addShape(pres.shapes.LINE, { x, y, w: w || 0.001, h: h || 0.001, flipH: x2 < x1, flipV: y2 < y1,
    line: { color: cor, width: o.largura || 1.75, endArrowType: o.semPonta ? undefined : "triangle", dashType: o.tracejado ? "dash" : "solid" },
    objectName: o.nome || "seta" });
}
const bullets = (itens, o = {}) => itens.map((t, i) => ({ text: t, options: { bullet: { indent: 14 }, breakLine: i < itens.length - 1, paraSpaceAfter: o.esp ?? 6 } }));
const rich = (partes) => partes.map(([t, o]) => ({ text: t, options: o || {} }));

// ======================================================================================
async function construir() {
  // ---------------------------------------------------------------- 1. TÍTULO
  pres.addSection({ title: "Abertura" });
  let s = pres.addSlide({ masterName: "TITULO", sectionTitle: "Abertura" });
  texto(s, "Food Rescue Descentralizado", { x: M + 0.1, y: 1.7, w: 6.9, h: 1.6, fontSize: 44, bold: true, color: P.branco, fontFace: THEME.headFontFace, valign: "bottom" });
  texto(s, "Um sistema multiagente em SPADE que leva os excedentes dos restaurantes a quem precisa, antes de estragarem e sem despachante central",
    { x: M + 0.1, y: 3.45, w: 6.4, h: 1.2, fontSize: 18, color: "DCEBE3" });
  texto(s, "Victor · Joe · Rodrigo · Marvin", { x: M + 0.1, y: 5.0, w: 6.4, h: 0.4, fontSize: 16, bold: true, color: P.branco });
  texto(s, "Introdução aos Sistemas Inteligentes e Autónomos · FCUP/FEUP 2026/27\nAssignment 1, tema K · metodologia Gaia · novembro de 2026",
    { x: M + 0.1, y: 5.45, w: 6.6, h: 0.7, fontSize: 12, color: "BFD6CA" });
  // rede ilustrativa: cada viagem passa por um resgatador (origem -> resgatador -> destino) e cada
  // resgatador faz uma só viagem (6, como no S1); o armazém fica no meio da rede. Seta só do
  // resgatador ao destino (23/11)
  const nos = { r1: [8.3, 2.2], r2: [8.0, 4.6], r3: [9.6, 5.9], a: [10.2, 3.6], o1: [12.2, 1.9], o2: [12.0, 4.9], o3: [11.6, 6.2],
    g1: [9.2, 3.0], g2: [11.2, 2.6], g3: [10.9, 4.9], g4: [10.5, 5.55], g5: [9.1, 4.3], g6: [10.1, 1.75] };
  const viagens = [["r1", "g6", "o1"], ["r1", "g1", "a"], ["r2", "g5", "a"], ["a", "g2", "o1"], ["a", "g3", "o2"], ["r3", "g4", "o3"]];
  const raioNo = (k) => (k[0] === "a" ? 0.31 + 0.06 : k[0] === "g" ? 0.19 + 0.03 : 0.25 + 0.03);
  for (const v of viagens) for (let i = 0; i < v.length - 1; i++) {
    const [p, q] = [v[i], v[i + 1]], [x1, y1] = nos[p], [x2, y2] = nos[q];
    const d = Math.hypot(x2 - x1, y2 - y1), ux = (x2 - x1) / d, uy = (y2 - y1) / d;   // da borda de um nó à borda do outro
    seta(s, x1 + ux * raioNo(p), y1 + uy * raioNo(p), x2 - ux * raioNo(q), y2 - uy * raioNo(q), "5E8F78",
      { tracejado: true, largura: 1.25, semPonta: p[0] !== "g", nome: `viagem ${p}-${q}` });
  }
  for (const [k, [x, y]] of Object.entries(nos)) {
    const tipo = k[0], d = tipo === "a" ? 0.62 : tipo === "g" ? 0.38 : 0.5;
    const cor = tipo === "r" ? P.laranja : tipo === "o" ? "7CC4A0" : tipo === "a" ? P.branco : "BFD6CA";
    if (tipo === "a") s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x - d / 2, y: y - d / 2, w: d, h: d, rectRadius: 0.06, fill: { color: cor }, line: { type: "none" }, objectName: "armazém" });
    else s.addShape(pres.shapes.OVAL, { x: x - d / 2, y: y - d / 2, w: d, h: d, fill: { color: cor }, line: { type: "none" }, objectName: "nó " + k });
  }
  const leg = [["Restaurante", P.laranja], ["Resgatador", "BFD6CA"], ["Armazém", P.branco], ["ONG / abrigo", "7CC4A0"]];
  leg.forEach(([t, c], i) => {
    s.addShape(pres.shapes.OVAL, { x: 8.0 + i * 1.3, y: 6.82, w: 0.16, h: 0.16, fill: { color: c }, line: { type: "none" }, objectName: "legenda " + t });
    texto(s, t, { x: 8.22 + i * 1.3, y: 6.76, w: 1.1, h: 0.28, fontSize: 10, color: "BFD6CA" });
  });
  s.addNotes(`[~40 s] Bom dia. O nosso trabalho é o tema K: resgate de excedentes alimentares de forma descentralizada. Construímos em SPADE um sistema em que restaurantes, voluntários com veículos, ONGs, abrigos e um armazém se coordenam só por mensagens, sem nenhum agente central a decidir por eles. Vou mostrar o problema, o sistema que desenvolvemos, os testes que fizemos e o que concluímos, incluindo o que não correu como esperávamos.`);

  // ---------------------------------------------------------------- 2. CONTEXTO
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Abertura" });
  s.addText("Ao fim do expediente, os restaurantes não têm o que fazer com a comida que sobra", { placeholder: "title" });
  texto(s, "O problema", { x: M, y: 1.65, w: 5.4, h: 0.35, fontSize: 16, bold: true, color: P.verde });
  texto(s, bullets([
    "Cada restaurante tem lotes que já não vai vender e decide doá-los",
    "Comida de frio só viaja em veículos com caixa térmica e pouco tempo fora do frio",
    "Quem transporta são voluntários: aceitam, desistem, faltam; e as ONGs e os abrigos têm capacidade limitada",
    "O tema exige coordenação sem despachante central: cada agente decide com o que sabe",
  ], { esp: 10 }), { x: M, y: 2.1, w: 5.4, h: 3.3, fontSize: 15 });
  cartao(s, M, 5.55, 5.4, 1.25, "objetivo");
  texto(s, rich([["Objetivo: ", { bold: true, color: P.verde }], ["maximizar a comida segura que chega a quem precisa antes de expirar, sem coordenador central, e recuperar das falhas pelo caminho.", {}]]),
    { x: M + 0.25, y: 5.72, w: 4.95, h: 0.95, fontSize: 14, valign: "middle" });
  // tabela tema -> resposta
  texto(s, "O que o tema K pede, e como respondemos", { x: 6.6, y: 1.65, w: 6.1, h: 0.35, fontSize: 16, bold: true, color: P.verde });
  const pede = [
    ["FaClock", "Perecibilidade", "validade por lote, FEFO no armazém, fecho da noite às 04h"],
    ["FaSnowflake", "Cadeia de frio", "caixa térmica, máx. 60 min fora do frio, inspeção à chegada"],
    ["FaSyncAlt", "Cancelamentos de última hora", "o resgatador avisa que desiste e contrata-se logo outro"],
    ["FaUsers", "Disponibilidade dos voluntários", "cada resgatador recusa o que não consegue cumprir"],
    ["FaClipboardCheck", "Verificação", "na recolha (lotes mal rotulados) e na entrega"],
    ["FaStar", "Reputação", "de cada resgatador, guardada por cada doador e partilhada por testemunhos: tempo ÷ reputação"],
  ];
  for (let i = 0; i < pede.length; i++) {
    const y = 2.12 + i * 0.78;
    await circuloIcone(s, pede[i][0], 6.6, y, 0.55, i % 2 ? P.laranja : P.verde, "tema " + i);
    texto(s, pede[i][1], { x: 7.35, y: y - 0.02, w: 5.3, h: 0.3, fontSize: 14, bold: true });
    texto(s, pede[i][2], { x: 7.35, y: y + 0.27, w: 5.3, h: 0.32, fontSize: 13, color: P.cinza });
  }
  s.addNotes(`[~1 min] O problema: ao fim do expediente, que na simulação é às 18h, cada restaurante tem lotes que já não vai vender e decide doá-los. Os refrigerados só podem viajar em veículos com caixa térmica e pouco tempo fora do frio. Quem transporta são voluntários, que podem desistir ou faltar, e as ONGs e os abrigos só aceitam o que conseguem guardar. O enunciado pede que isto funcione sem um despachante central. À direita está o que o tema K pede explicitamente, perecibilidade, cadeia de frio, cancelamentos, disponibilidade, verificação e reputação, e o mecanismo com que respondemos a cada um. Vou voltar a estes mecanismos nos próximos slides.`);

  // ---------------------------------------------------------------- 3. SISTEMA
  pres.addSection({ title: "Trabalho desenvolvido" });
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Trabalho desenvolvido" });
  s.addText("Quatro tipos de agente coordenam-se só por mensagens FIPA-ACL, sem despachante central", { placeholder: "title" });
  const caixa = async (x, y, ic, cor, nome, papeis, desc, on) => {
    cartao(s, x, y, 3.25, 1.75, on, P.branco);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 3.25, h: 1.75, rectRadius: 0.08, fill: { type: "none" }, line: { color: HEX.grelha, width: 1 }, objectName: on + " contorno" });
    await circuloIcone(s, ic, x + 0.18, y + 0.2, 0.62, cor, on);
    texto(s, nome, { x: x + 0.95, y: y + 0.18, w: 2.2, h: 0.32, fontSize: 15, bold: true });
    texto(s, papeis, { x: x + 0.95, y: y + 0.5, w: 2.2, h: 0.3, fontSize: 11, color: cor, bold: true });
    texto(s, desc, { x: x + 0.2, y: y + 0.92, w: 2.9, h: 0.75, fontSize: 12, color: P.cinza });
  };
  await caixa(0.6, 3.05, "FaUtensils", P.laranja, "Restaurante", "Doador · Emparelhador · Org. transporte", "Oferece os lotes, reparte-os e contrata quem os leve; avalia os resgatadores", "restaurante");
  await caixa(5.05, 1.6, "FaCarSide", P.cinza, "Resgatadores", "Transportador · Verificador (recolha)", "Carro, bicicleta de carga ou bicicleta; propõem ou recusam cada viagem", "resgatador");
  await caixa(9.5, 3.05, "FaHome", P.verde, "ONG / abrigo", "Receptor · Verificador (entrega)", "Reservam o que precisam, inspecionam à chegada e distribuem por hora", "ong");
  await caixa(5.05, 4.95, "FaWarehouse", P.azul, "Armazém (serviço)", "Armazenador · Operador · Doador", "Zonas seco, refrigerado e congelado; operadores internos; volta a oferecer o estoque", "armazem");
  // setas
  seta(s, 3.85, 3.55, 5.05, 2.75, P.laranja, { nome: "P3 restaurante-resgatador" });
  texto(s, "P3 contrata transporte\nP4 confirma a recolha", { x: 2.55, y: 2.05, w: 2.4, h: 0.6, fontSize: 11, color: P.laranja, bold: true, align: "right" });
  seta(s, 8.3, 2.75, 9.5, 3.55, P.teal, { nome: "P5 entrega" });
  texto(s, "P5 entrega\ncom inspeção", { x: 8.45, y: 2.05, w: 2.2, h: 0.6, fontSize: 11, color: P.teal, bold: true });
  seta(s, 3.85, 3.95, 9.5, 3.95, P.verde, { nome: "P2 oferta às ONGs" });
  texto(s, "P2 oferta: o lote reparte-se pelas ONGs que o querem", { x: 3.9, y: 3.6, w: 5.5, h: 0.3, fontSize: 11, color: P.verde, bold: true, align: "center" });
  seta(s, 3.85, 4.35, 5.05, 5.6, P.verde, { nome: "P2 excedente" });
  texto(s, "P2 o excedente\nvai ao armazém", { x: 1.6, y: 5.05, w: 2.6, h: 0.6, fontSize: 11, color: P.verde, bold: true, align: "right" });
  seta(s, 8.3, 5.6, 9.5, 4.35, P.azul, { nome: "P2 reoferta" });
  texto(s, "P2 reoferta do estoque\n(o que vence primeiro)", { x: 9.35, y: 5.05, w: 2.8, h: 0.6, fontSize: 11, color: P.azul, bold: true });
  cartao(s, M, 6.78, W - 2 * M, 0.28, "nota", P.branco);
  texto(s, "Quem tem o lote conduz a conversa (o restaurante, ou o armazém com o seu estoque). Todos conhecem todos.",
    { x: M, y: 6.72, w: W - 2 * M, h: 0.32, fontSize: 12, color: P.cinza, italic: true });
  s.addNotes(`[~1 min] Temos quatro tipos de agente. O restaurante é o doador: gera os lotes e conduz as negociações. Os resgatadores são os voluntários com veículo. As ONGs e abrigos são os receptores. O armazém é um serviço de armazenagem, não um coordenador: guarda o que as ONGs não querem agora e volta a oferecê-lo mais tarde. A regra é que quem tem o lote conduz a conversa: o restaurante, ou o armazém quando oferece o seu estoque. Ninguém decide por ninguém. Os papéis da análise Gaia aparecem em cada caixa; as setas são os protocolos P2 a P5, que mostro a seguir.`);

  // ---------------------------------------------------------------- 4. PROTOCOLOS
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Trabalho desenvolvido" });
  s.addText("Duas Contract Nets, uma confirmação de recolha e uma entrega inspecionada levam cada lote ao destino", { placeholder: "title" });
  const lx = { Restaurante: 1.25, "ONGs": 3.45, "Armazém": 5.4, Resgatador: 7.45 };
  for (const [n, x] of Object.entries(lx)) {
    cartao(s, x - 0.72, 1.62, 1.44, 0.38, "cabeça " + n, P.escuro);
    texto(s, n, { x: x - 0.72, y: 1.62, w: 1.44, h: 0.38, fontSize: 12, bold: true, color: P.branco, align: "center", valign: "middle" });
    s.addShape(pres.shapes.LINE, { x, y: 2.0, w: 0.001, h: 4.75, line: { color: HEX.grelha, width: 1.25, dashType: "dash" }, objectName: "linha de vida " + n });
  }
  const msgs = [
    ["Restaurante", "ONGs", "cfp (P2): lote, kg, validade", HEX.verde],
    ["ONGs", "Restaurante", "propose kg (e reserva) | refuse", HEX.verde, true],
    ["Restaurante", "ONGs", "accept: kg de cada ONG | reject", HEX.verde],
    ["Restaurante", "Armazém", "cfp: o excedente", HEX.verde],
    ["Armazém", "Restaurante", "propose kg | refuse", HEX.verde, true],
    ["Restaurante", "Resgatador", "cfp (P3): origem, destino", HEX.laranja],
    ["Resgatador", "Restaurante", "propose tempo, hora de recolha | refuse(motivo)", HEX.laranja, true],
    ["Restaurante", "Resgatador", "accept: menor tempo ÷ reputação (+ folga)", HEX.laranja],
    ["Resgatador", "Restaurante", "inform (P4): recolhi, kg, °C", HEX.azul, true],
    ["Resgatador", "ONGs", "inform (P5): lote, temperatura", HEX.teal],
    ["ONGs", "Resgatador", "inform: confirmada | recusada", HEX.teal, true],
    ["Resgatador", "Restaurante", "inform: resultado (fecha a CN)", HEX.laranja, true],
  ];
  msgs.forEach(([de, para, rot, cor, volta], i) => {
    const y = 2.4 + i * 0.36;
    seta(s, lx[de], y, lx[para], y, cor, { tracejado: !!volta, largura: 1.5, nome: "msg " + i });
    const x1 = Math.min(lx[de], lx[para]);
    texto(s, rot, { x: x1 + 0.08, y: y - 0.27, w: Math.abs(lx[para] - lx[de]) - 0.16, h: 0.25, fontSize: 10.5, color: cor, align: "center" });
  });
  // tabela P1..P7
  const linhasP = [
    ["P1 AnunciarNecessidade", "inform", "ONG → armazém"],
    ["P2 AnunciarOferta", "Contract Net", "reparte pelas ONGs"],
    ["P3 ContratarResgate", "Contract Net", "nova tentativa"],
    ["P4 ConfirmarColeta", "inform", "deteta no-show"],
    ["P5 EntregarLote", "inform", "com inspeção"],
    ["P6 DistribuirTarefas", "interno", "operadores"],
    ["P7 TratarImprevisto", "failure, cancel", "+ transbordo"],
    ["P8 TrocarTestemunho", "inform", "entre doadores"],
  ];
  const hdr = (t) => ({ text: t, options: { bold: true, color: P.branco, fill: { color: P.escuro } } });
  s.addTable([[hdr("Protocolo"), hdr("Forma FIPA"), hdr("Na v2")], ...linhasP.map((l) => l.map((t) => ({ text: t })))],
    { x: 8.65, y: 1.62, w: 4.1, colW: [1.75, 1.05, 1.3], fontSize: 10.5, color: P.texto, border: { type: "solid", pt: 0.75, color: HEX.grelha }, rowH: 0.36, margin: 0.05, objectName: "tabela protocolos" });
  cartao(s, 8.65, 5.1, 4.1, 1.6, "nota prazo");
  texto(s, rich([["Prazos de resposta: ", { bold: true }], ["cada pergunta espera no máximo 3 s reais (60 min simulados); quem não responde fica de fora.\n", {}],
    ["Templates por lote: ", { bold: true }], ["cada lote tem o seu comportamento SPADE, que só vê as respostas desse lote.", {}]]),
    { x: 8.85, y: 5.2, w: 3.7, h: 1.45, fontSize: 12 });
  s.addNotes(`[~1 min 15 s] Cada lote passa por quatro protocolos. P2: o restaurante faz uma Contract Net às ONGs; cada uma propõe os kg de que precisa e reserva-os logo, para nada ser prometido duas vezes. O lote reparte-se pelas ONGs pela ordem da pontuação, que conta os kg, a distância e o que cada uma já recebeu: cada escolhida recebe um accept com os kg que lhe cabem, as outras um reject, e só o excedente vai ao armazém. P3: segunda Contract Net, agora aos resgatadores; cada um propõe o tempo e a hora a que chega à recolha, ou recusa com o motivo; ganha o menor tempo dividido pela reputação, com uma penalização por deixar capacidade por usar. P4: ao recolher, o resgatador avisa; se o aviso não chegar até à hora prevista mais 15 minutos, é uma falta e tenta-se outro. P5: quem recebe inspeciona e confirma ou recusa. À direita, os protocolos da análise, todos implementados na v2: o P1, em que cada ONG diz ao armazém quanto espaço tem, e o P8, em que os doadores trocam testemunhos sobre os resgatadores.`);

  // ---------------------------------------------------------------- 5. DECISÕES
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Trabalho desenvolvido" });
  s.addText("Cada agente decide com informação local; a alocação coletiva emerge das Contract Nets", { placeholder: "title" });
  const colX = [M, 4.75, 8.9], colW = 3.85;
  const cab = async (i, ic, cor, t) => { await circuloIcone(s, ic, colX[i], 1.65, 0.5, cor, "col " + i); texto(s, t, { x: colX[i] + 0.62, y: 1.7, w: colW - 0.62, h: 0.42, fontSize: 15, bold: true, valign: "middle" }); };
  await cab(0, "FaCarSide", P.cinza, "Resgatador: aceita ou recusa");
  const checks = ["Já está noutro transporte → ocupado", "Lote acima da capacidade do veículo", "Frio e veículo sem caixa térmica", "Frio e viagem com carga > 60 min", "Chegaria depois da validade"];
  checks.forEach((c, i) => {
    const y = 2.35 + i * 0.6;
    s.addShape(pres.shapes.OVAL, { x: colX[0], y: y + 0.04, w: 0.38, h: 0.38, fill: { color: P.escuro }, line: { type: "none" }, objectName: "num " + i });
    texto(s, String(i + 1), { x: colX[0], y: y + 0.04, w: 0.38, h: 0.38, fontSize: 12, bold: true, color: P.branco, align: "center", valign: "middle" });
    texto(s, c, { x: colX[0] + 0.5, y, w: colW - 0.5, h: 0.48, fontSize: 13, valign: "middle" });
  });
  cartao(s, colX[0], 5.4, colW, 0.75, "propõe", P.verde);
  texto(s, "Senão: propõe o tempo total e a hora a que chega à recolha", { x: colX[0] + 0.18, y: 5.45, w: colW - 0.36, h: 0.65, fontSize: 13, bold: true, color: P.branco, valign: "middle" });

  await cab(1, "FaUtensils", P.laranja, "Doador: escolhe");
  texto(s, [
    { text: "Destino: ", options: { bold: true } }, { text: "ONGs/abrigos primeiro, por kg − 2 × km − 0,5 × kg que a ONG/abrigo já recebeu; o lote reparte-se; o excedente vai ao armazém (refrigerados esperam até 1/3 da validade)", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 6 } },
    { text: "Resgatador: ", options: { bold: true } }, { text: "menor tempo ÷ reputação + 0,5 × kg de capacidade por usar; se só há veículos pequenos livres, divide-se o lote", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 6 } },
    { text: "Reputação: ", options: { bold: true } }, { text: "(cumpridas + 1) ÷ (total + 2); o que os outros doadores contam pesa metade. Desconhecido vale 0,5", options: { breakLine: true } },
  ], { x: colX[1], y: 2.3, w: colW, h: 2.3, fontSize: 12 });
  cartao(s, colX[1], 4.6, colW, 1.6, "OL2");
  texto(s, rich([["Se o transporte falha, depende do motivo\n", { bold: true, color: P.laranja }],
    ["o escolhido falhou → tenta já outro\ntodos ocupados → espera 20 min\nninguém consegue a viagem → desiste\navaria a meio → outro vai buscar (transbordo)", {}]]),
    { x: colX[1] + 0.18, y: 4.68, w: colW - 0.36, h: 1.45, fontSize: 12 });

  await cab(2, "FaHome", P.verde, "Receptor e armazém");
  texto(s, bullets([
    "Reservam os kg logo ao propor: nada é prometido duas vezes",
    "Inspecionam à chegada: frio partido ou kg a mais → recusam",
    "A ONG/abrigo distribui um tanto por hora e diz ao armazém quanto espaço tem (P1)",
    "No armazém, cada operador livre pega na tarefa mais urgente que sabe fazer",
  ], { esp: 8 }), { x: colX[2], y: 2.35, w: colW, h: 3.0, fontSize: 13 });
  cartao(s, M, 6.3, W - 2 * M, 0.55, "spade", P.tint);
  texto(s, rich([["Em SPADE: ", { bold: true, color: P.verde }], ["CyclicBehaviour = caixa de entrada de cada agente · OneShotBehaviour = a vida de cada lote e de cada entrega · PeriodicBehaviour = ciclo do armazém e consumo das ONGs/abrigos", {}]]),
    { x: M + 0.2, y: 6.33, w: W - 2 * M - 0.4, h: 0.5, fontSize: 12, valign: "middle" });
  s.addNotes(`[~1 min 15 s] As decisões são todas locais. O resgatador verifica cada pedido por esta ordem e recusa o que não consegue cumprir: se está ocupado, se o lote não cabe, se é frio e não tem caixa térmica, se a viagem com carga passa os 60 minutos, ou se chegaria fora da validade. Senão propõe. O doador escolhe o destino por uma pontuação: os kg que a ONG aceita, menos 2 por km, menos meio ponto por kg que essa ONG já recebeu esta noite, para não favorecer sempre a mesma. Os refrigerados esperam um terço da validade por uma ONG antes de irem ao armazém. O resgatador escolhe-se pelo menor tempo dividido pela reputação, com uma penalização por deixar capacidade vazia, para poupar os carros para os lotes grandes; e, se só há veículos pequenos livres, o lote divide-se. A reputação soma 1 às cumpridas e 2 ao total, para um desconhecido valer 0,5 e uma única falha não o excluir; o que os outros doadores contam pesa metade. Quando o transporte falha, o que se faz depende do motivo: tenta já, espera, desiste, ou, se o veículo avariou a meio, manda outro buscar a carga. A alocação global ninguém a calcula: emerge das Contract Nets.`);

  // ---------------------------------------------------------------- 6. MECANISMOS
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Trabalho desenvolvido" });
  s.addText("O armazém é um buffer no tempo; faltas e lotes mal rotulados são apanhados na recolha", { placeholder: "title" });
  texto(s, "Dentro do armazém (operadores internos, sem mensagens)", { x: M, y: 1.6, w: 8, h: 0.35, fontSize: 15, bold: true, color: P.azul });
  const etapas = [["Doca", "espera um operador livre"], ["Receber", "10 min, entra na zona"], ["Zonas", "seco 500 · refr. 200 · cong. 100 kg"], ["Controlar", "de hora a hora, descarta vencidos"], ["Reoferta", "FEFO: vence primeiro, sai primeiro"], ["Preparar", "15 min, depois P3"]];
  const ew = 1.92, eg = 0.12;
  etapas.forEach(([t, d], i) => {
    const x = M + i * (ew + eg);
    s.addShape(pres.shapes.CHEVRON, { x, y: 2.05, w: ew, h: 0.95, fill: { color: i === 4 ? P.azul : P.tint }, line: { type: "none" }, objectName: "etapa " + t });
    texto(s, t, { x: x + 0.5, y: 2.12, w: ew - 0.85, h: 0.32, fontSize: 13, bold: true, color: i === 4 ? P.branco : P.texto });
    texto(s, d, { x: x + 0.5, y: 2.43, w: ew - 0.85, h: 0.52, fontSize: 10.5, color: i === 4 ? P.branco : P.cinza });
  });
  texto(s, "Lote de frio sem operador ao fim de 60 min na doca: descartado na hora. As ONGs/abrigos distribuem por hora; o armazém devolve o excedente quando voltam a ter espaço.",
    { x: M, y: 3.1, w: W - 2 * M, h: 0.4, fontSize: 12, color: P.cinza, italic: true });
  const mec = [
    ["FaClipboardCheck", P.azul, "ConfirmarColeta (P4)", "O resgatador diz a que horas chega e avisa ao recolher. Sem aviso até essa hora + 15 min → falta, tenta-se outro. Deteção em 20–38 min (antes: até ~140)."],
    ["FaThermometerHalf", P.vermelho, "Verificação na recolha", "Quem doa não certifica o próprio alimento: o resgatador mede a temperatura e recusa um lote de frio que já vem quente, sem perder reputação."],
    ["FaMoon", P.escuro, "Uma noite com hora de fecho", "18h às 04h. No fecho, o que ficou no restaurante sem transporte é descartado; o que está em viagem termina; o armazém guarda o resto para amanhã."],
    ["FaProjectDiagram", P.verde, "Sem páginas amarelas", "Todos conhecem todos. O raio de 10 km foi retirado porque fazia do armazém um ponto central; o limite é a viabilidade de cada viagem."],
  ];
  for (let i = 0; i < mec.length; i++) {
    const x = M + i * 3.07, y = 3.75, w = 2.9;
    cartao(s, x, y, w, 3.05, "mecanismo " + i);
    await circuloIcone(s, mec[i][0], x + 0.2, y + 0.22, 0.55, mec[i][1], "mec " + i);
    texto(s, mec[i][2], { x: x + 0.2, y: y + 0.9, w: w - 0.4, h: 0.4, fontSize: 14, bold: true });
    texto(s, mec[i][3], { x: x + 0.2, y: y + 1.32, w: w - 0.4, h: 1.65, fontSize: 13, color: P.texto });
  }
  s.addNotes(`[~1 min] Outros mecanismos. O armazém tem operadores internos que recebem, controlam e preparam; o estoque volta a ser oferecido às ONGs pelo que vence primeiro. É um buffer no tempo: as ONGs distribuem por hora e voltam a ter espaço. Três mecanismos vieram dos testes: a ConfirmarColeta, que deteta uma falta na hora da recolha em vez de esperar pelo fim da viagem; a verificação na recolha, que apanha lotes mal rotulados antes de fazerem uma viagem inútil; e a noite com hora de fecho às 4 da manhã. Não há páginas amarelas: todos conhecem todos, e o que limita é a viabilidade da viagem. Temos também uma interface web para correr e ver as simulações, que está nos anexos.`);

  // ---------------------------------------------------------------- 7. CENÁRIOS + RESULTADO GLOBAL
  pres.addSection({ title: "Experiências e resultados" });
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Experiências e resultados" });
  s.addText("Seis cenários à escala real: o resgate depende do transporte, e a v2 sobe-o onde ele falta", { placeholder: "title" });
  const cens = [
    ["S1", "Dia normal: 5 restaurantes, 6 resgatadores, 1 armazém (4 operadores), 3 ONGs, 2 abrigos"],
    ["S2", "Pico com escassez: o dobro dos lotes, 2 dos 6 resgatadores, 2 operadores"],
    ["S3", "Falhas simultâneas: 30% de desistências, 80% da zona refrigerada avariada, menos 1 operador"],
    ["S4", "Pouco fiáveis: 2 resgatadores faltam 50% das vezes; 3 lotes mal rotulados (± reputação)"],
    ["S1×2", "Escalabilidade: o dobro de todos os agentes (um segundo bairro igual)"],
    ["S5", "Avarias a meio do caminho, com transbordo (só v2). Diagnóstico: S1/S3 com 4 resgatadores, S4 com o dobro dos veículos"],
  ];
  cens.forEach(([n, d], i) => {
    const y = 1.68 + i * 0.66;
    cartao(s, M, y, 0.75, 0.52, "cen " + n, i === 5 ? P.cinza : P.verde);
    texto(s, n, { x: M, y, w: 0.75, h: 0.52, fontSize: 14, bold: true, color: P.branco, align: "center", valign: "middle" });
    texto(s, d, { x: M + 0.9, y, w: 4.75, h: 0.52, fontSize: 12.5, valign: "middle" });
  });
  cartao(s, M, 5.75, 5.65, 1.05, "metodo");
  texto(s, rich([["Métricas (§1.7): ", { bold: true }], ["taxa de resgate, desperdício por motivo, tempo oferta → entrega, recuperação de falhas, km/kg, equidade (Jain), mensagens por entrega.\n", {}],
    ["5 a 15 corridas por cenário, mesmas seeds na v1 e na v2: ", { bold: true }], ["as mensagens são assíncronas, por isso compara-se a média.", {}]]),
    { x: M + 0.18, y: 5.82, w: 5.3, h: 0.95, fontSize: 11.5 });
  s.addChart(pres.charts.BAR, [
    { name: "v1 (linha de base)", labels: ["S1", "S2", "S3", "S1 sem folga", "S4", "S1×2"], values: [0.91, 0.27, 0.92, 0.69, 0.76, 0.89] },
    { name: "v2 (entregue)", labels: ["S1", "S2", "S3", "S1 sem folga", "S4", "S1×2"], values: [0.91, 0.33, 0.92, 0.78, 0.76, 0.93] },
  ], {
    x: 6.55, y: 1.6, w: 6.2, h: 4.25, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
    chartColors: ["9CC9B3", HEX.verde], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0%",
    dataLabelFontSize: 11, dataLabelColor: HEX.texto, dataLabelFontFace: "+mn-lt",
    valAxisHidden: true, valAxisMaxVal: 1.05, valAxisMinVal: 0, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    catAxisLabelColor: HEX.texto, catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt",
    showLegend: true, legendPos: "t", legendFontSize: 11, legendColor: HEX.texto, legendFontFace: "+mn-lt",
    showTitle: true, title: "Taxa de resgate: kg que chegaram a quem precisa ÷ kg oferecidos (média)", titleFontSize: 13, titleColor: HEX.texto, titleFontFace: "+mn-lt",
    objectName: "gráfico resultados",
  });
  cartao(s, 6.55, 5.95, 6.2, 0.85, "s2 callout", "FBEFE3");
  texto(s, rich([["S2: ", { bold: true, color: P.laranja }], ["2 resgatadores para 30 lotes. Na v2, ~180 kg vencem à espera de transporte e ~70 kg sobram no fecho; os operadores do armazém só estão ocupados 21% do tempo. O gargalo é o transporte, não o armazém.", {}]]),
    { x: 6.72, y: 6.0, w: 5.9, h: 0.78, fontSize: 12, valign: "middle" });
  s.addNotes(`[~1 min] Testámos seis cenários, todos a partir do mesmo mundo base, mudando só o que cada um testa. Como as mensagens são assíncronas, a mesma seed não reproduz a corrida, por isso cada número é a média de 5 a 15 corridas. Comparamos sempre a v2, a versão entregue, com a v1, a linha de base: o mesmo modelo sem as melhorias. Num dia normal, 91% da comida chega a quem precisa nas duas. As falhas simultâneas do S3 não baixam esse valor, e duplicar o número de agentes também não. O que faz cair é a falta de transporte: com 4 resgatadores, a v1 fica em 69% e a v2 em 78%; no S2, com dois resgatadores para o dobro dos lotes, 27% contra 33%. A v2 ganha aí porque divide os lotes grandes pelos veículos que há. E o gargalo do S2 não é o armazém, que estava previsto, mas o transporte.`);

  // ---------------------------------------------------------------- 8. ROBUSTEZ
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Experiências e resultados" });
  s.addText("As falhas custam tempo, não comida: os protocolos recuperam-nas, mas não criam transporte", { placeholder: "title" });
  texto(s, "Taxa de resgate: falhas do S3 × folga de transporte", { x: M, y: 1.62, w: 6, h: 0.35, fontSize: 15, bold: true, color: P.verde });
  const mx = M + 1.9, my = 2.45, cw = 1.95, ch = 1.3;
  texto(s, "6 resgatadores", { x: mx, y: my - 0.4, w: cw, h: 0.35, fontSize: 13, bold: true, align: "center" });
  texto(s, "4 resgatadores", { x: mx + cw + 0.15, y: my - 0.4, w: cw, h: 0.35, fontSize: 13, bold: true, align: "center" });
  texto(s, "Sem falhas (S1)", { x: M, y: my, w: 1.8, h: ch, fontSize: 13, bold: true, valign: "middle" });
  texto(s, "Com as falhas do S3", { x: M, y: my + ch + 0.15, w: 1.8, h: ch, fontSize: 13, bold: true, valign: "middle" });
  const celulas = [[0.91, 0.78], [0.92, 0.76]];
  celulas.forEach((linha, i) => linha.forEach((v, j) => {
    const x = mx + j * (cw + 0.15), y = my + i * (ch + 0.15);
    cartao(s, x, y, cw, ch, `célula ${i}${j}`, j === 0 ? P.verde : "9CC9B3");
    texto(s, Math.round(v * 100) + "%", { x, y, w: cw, h: ch, fontSize: 36, bold: true, color: j === 0 ? P.branco : P.escuro, align: "center", valign: "middle" });
  }));
  texto(s, rich([["Tirar 2 resgatadores: −13 pontos (v1: −22). ", { bold: true, color: P.vermelho }], ["As falhas do S3: ~0, com e sem folga (5 corridas por célula).", {}]]),
    { x: M, y: 5.35, w: 6.0, h: 0.6, fontSize: 13 });
  texto(s, "Porque as falhas saem baratas", { x: 7.3, y: 1.62, w: 5.4, h: 0.35, fontSize: 15, bold: true, color: P.verde });
  const porque = [
    ["FaSyncAlt", P.laranja, "A desistência é avisada e tenta-se logo outro: 98% das falhas recuperadas"],
    ["FaClipboardCheck", P.azul, "A falta é detetada na hora da recolha (ConfirmarColeta), não no fim da viagem"],
    ["FaTruck", P.verde, "Se o veículo avaria já com a carga (S5), outro vai buscá-la onde parou: 3 em 4 avarias recuperadas"],
  ];
  for (let i = 0; i < porque.length; i++) {
    const y = 2.1 + i * 0.85;
    await circuloIcone(s, porque[i][0], 7.3, y, 0.55, porque[i][1], "porque " + i);
    texto(s, porque[i][2], { x: 8.0, y: y - 0.02, w: 4.75, h: 0.62, fontSize: 13, valign: "middle" });
  }
  cartao(s, 7.3, 4.75, 5.45, 1.25, "falha cara", "E7F0F7");
  texto(s, rich([["~7 pontos ", { bold: true, color: P.azul, fontSize: 22 }], ["é quanto vale a deteção rápida: com o no-show detetado só 120 min depois, o S4 cai de 76% para 69% (S4-falha-cara, v1, 15 corridas).", {}]]),
    { x: 7.5, y: 4.83, w: 5.1, h: 1.1, fontSize: 13, valign: "middle" });
  cartao(s, M, 6.2, W - 2 * M, 0.62, "mensagem", P.escuro);
  texto(s, "A capacidade de transporte define o teto; os protocolos mantêm o sistema perto dele quando há falhas.", { x: M + 0.25, y: 6.2, w: W - 2 * M - 0.5, h: 0.62, fontSize: 15, bold: true, color: P.branco, valign: "middle" });
  s.addNotes(`[~1 min 15 s] Este é o resultado de que mais gostamos, e começou por desmentir uma hipótese nossa. Esperávamos que, sem folga de transporte, as falhas do S3 se propagassem em cascata. Testámos com 6 e com 4 resgatadores. Tirar dois resgatadores custa 13 pontos na v2, contra 22 na v1, porque a v2 divide os lotes pelos veículos que há; as falhas do S3 custam praticamente zero nos dois casos. A razão é que, no nosso modelo, as falhas custam tempo e não comida: a desistência é avisada e tenta-se outro logo, e a falta é detetada na hora da recolha, com a comida ainda segura no restaurante. Na v2 juntámos falhas depois da recolha: um veículo avaria a meio do caminho e outro vai buscar a carga onde ele parou. Isso recupera três em cada quatro avarias; as outras perdem-se porque o frio ou a validade já não dão tempo. Quando tornámos a deteção lenta, o S4 caiu 7 pontos: é isso que a ConfirmarColeta vale. Em resumo: a capacidade define o teto, e os protocolos mantêm o sistema perto dele.`);

  // ---------------------------------------------------------------- 9. CONFIANÇA E ESCALA
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Experiências e resultados" });
  s.addText("A verificação trava todos os lotes mal rotulados; a reputação só corta faltas quando há alternativa", { placeholder: "title" });
  cartao(s, M, 1.65, 3.9, 2.2, "mal rotulados", P.verde);
  texto(s, "3 de 3", { x: M + 0.25, y: 1.75, w: 3.4, h: 0.85, fontSize: 40, bold: true, color: P.branco });
  texto(s, "lotes mal rotulados apanhados, em todas as corridas do S4. Nenhum chegou a um receptor: o máximo possível no S4 é 81%.", { x: M + 0.25, y: 2.6, w: 3.45, h: 1.15, fontSize: 13, color: P.branco });
  texto(s, "Faltas por corrida (15 corridas cada)", { x: 4.8, y: 1.65, w: 4.3, h: 0.35, fontSize: 15, bold: true, color: P.verde });
  const hdr2 = (t) => ({ text: t, options: { bold: true, color: P.branco, fill: { color: P.escuro }, align: t === "Teste" ? "left" : "center" } });
  const cel = (t, o = {}) => ({ text: t, options: { align: "center", ...o } });
  s.addTable([
    [hdr2("Teste"), hdr2("Sem rep."), hdr2("Local"), hdr2("Partilhada")],
    [{ text: "S4 (6 veículos)" }, cel("22,3"), cel("19,7"), cel("19,5")],
    [{ text: "Dobro dos veículos" }, cel("18,4"), cel("14,8"), cel("10,3", { bold: true })],
    [{ text: "Resgate (6 / 12)" }, cel("76 / 78%"), cel("76 / 79%"), cel("76 / 79%")],
  ], { x: 4.8, y: 2.1, w: 4.3, colW: [1.45, 0.9, 0.9, 1.05], fontSize: 11.5, color: P.texto, border: { type: "solid", pt: 0.75, color: HEX.grelha }, rowH: 0.4, margin: 0.06, objectName: "tabela reputação" });
  texto(s, bullets([
    "Com 6 veículos, o pouco fiável é muitas vezes o único livre: −13% de faltas",
    "Com o dobro, há alternativa: −20% só local, −44% partilhada (aprende com as falhas que os outros viram)",
    "O resgate não muda: a falta é detetada a tempo e custa tempo, não comida",
  ], { esp: 6 }), { x: M, y: 4.15, w: 8.5, h: 1.55, fontSize: 12.5 });
  cartao(s, M, 5.85, 8.5, 0.95, "leitura reputação");
  texto(s, rich([["Leitura: ", { bold: true }], ["a reputação evita quem falha e, partilhada, aprende mais depressa, mas só quando há alternativa. O teto do S4 (81%) são os lotes mal rotulados, que nenhuma reputação salva.", {}]]),
    { x: M + 0.2, y: 5.9, w: 8.1, h: 0.85, fontSize: 12.5, valign: "middle" });
  // escalabilidade
  cartao(s, 9.4, 1.65, 3.35, 5.15, "escala", P.tint);
  texto(s, "Escalabilidade: S1 → S1×2", { x: 9.6, y: 1.8, w: 3.0, h: 0.35, fontSize: 15, bold: true, color: P.verde });
  const esc = [["Taxa de resgate", "91%", "93%", P.verde], ["Mensagens por entrega", "46", "87", P.laranja], ["km por kg entregue", "1,78", "2,29", P.laranja]];
  esc.forEach(([n, a, b, cor], i) => {
    const y = 2.35 + i * 1.18;
    texto(s, n, { x: 9.6, y, w: 3.0, h: 0.3, fontSize: 12.5, color: P.cinza });
    texto(s, rich([[a, { color: P.texto }], ["  →  ", { color: P.cinza, fontSize: 18 }], [b, { color: cor }]]), { x: 9.6, y: y + 0.3, w: 3.0, h: 0.6, fontSize: 28, bold: true });
  });
  texto(s, "Todos falam com todos, e ~1/3 das entregas atravessam para o outro bairro: as ONGs/abrigos do bairro enchem.", { x: 9.6, y: 5.85, w: 3.0, h: 0.9, fontSize: 11.5, color: P.texto });
  s.addNotes(`[~1 min] Confiança e escala. A verificação na recolha apanhou os três lotes mal rotulados em todas as corridas. A reputação, no S4 normal, quase não se nota: as faltas descem 13%, porque muitas vezes o pouco fiável é o único livre ou o único que leva lotes grandes. Testámos se o problema era falta de alternativa, com o dobro dos veículos: aí a reputação só local corta as faltas 20% e a partilhada 44%, de 18 para 10 por corrida, porque cada doador aprende também com o que os outros viram. O resgate fica igual, porque cada falta é detetada a tempo e só custa tempo. E o teto do S4 é 81%: os lotes mal rotulados perdem-se sempre. Na escalabilidade, com o dobro dos agentes, o resgate mantém-se; o custo aparece nas mensagens, que quase duplicam porque todos falam com todos, e nos quilómetros, porque cerca de um terço das entregas vai para o outro bairro quando as ONGs do próprio bairro já estão cheias.`);

  // ---------------------------------------------------------------- 10. CONCLUSÕES
  pres.addSection({ title: "Conclusões" });
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Conclusões" });
  s.addText("Conclusões e trabalho futuro", { placeholder: "title" });
  const colunas = [
    ["FaCheckCircle", P.verde, "O que funciona", [
      "Coordenação sem despachante: só Contract Nets e decisões locais",
      "Robusto a falhas: o S3 fica igual ao S1; 3 em 4 avarias com carga recuperadas",
      "A verificação apanha 100% dos lotes mal rotulados",
      "v2 contra v1: sem folga 69% → 78%, S2 27% → 33%; S1×2 desperdiça metade",
    ]],
    ["FaSearch", P.laranja, "Análise crítica", [
      "O teto é o transporte (S2: 33%); nenhum protocolo o cria",
      "Ablação: o ganho vem de dividir lotes e de os refrigerados esperarem",
      "A reputação só corta faltas quando há alternativa (−44%); o resgate não muda",
      "Custos: mais km por kg e mais mensagens (testemunhos)",
      "Variância alta entre corridas; todos conhecem todos",
    ]],
    ["FaLightbulb", P.azul, "Trabalho futuro", [
      "Autonomia da caixa térmica por veículo (hoje, 60 min para todos)",
      "Reatribuir entregas já aceites",
      "Avaria de uma zona do armazém a meio da noite",
      "Receptores a avaliar os doadores (rotulagem errada)",
      "Vizinhança limitada, para as mensagens não crescerem com a escala",
    ]],
  ];
  for (let i = 0; i < 3; i++) {
    const x = M + i * 4.1, w = 3.9;
    cartao(s, x, 1.6, w, 5.2, "conclusão " + i);
    await circuloIcone(s, colunas[i][0], x + 0.25, 1.82, 0.55, colunas[i][1], "concl " + i);
    texto(s, colunas[i][2], { x: x + 0.95, y: 1.85, w: w - 1.1, h: 0.5, fontSize: 17, bold: true, valign: "middle" });
    texto(s, bullets(colunas[i][3], { esp: 12 }), { x: x + 0.25, y: 2.6, w: w - 0.5, h: 4.05, fontSize: 15 });
  }
  s.addNotes(`[~1 min] Para concluir. O que funciona: a coordenação é feita só por Contract Nets e decisões locais; o sistema é robusto a falhas, incluindo avarias já com a carga, em que outro resgatador vai buscá-la; e a verificação apanha todos os lotes mal rotulados. Comparada com a v1, a v2 sobe o resgate onde falta transporte, de 69 para 78% com quatro resgatadores e de 27 para 33% no S2, e desperdiça menos com folga. Criticamente: o teto continua a ser o transporte; a ablação mostra que o ganho vem de duas coisas, dividir lotes e os refrigerados esperarem por uma ONG, e que poupar veículos grandes e anunciar a necessidade não mudam o resultado; a reputação só corta faltas quando há alternativa, e mesmo aí não muda a comida resgatada; e pagamos com mais quilómetros e mais mensagens. Como trabalho futuro ficam a autonomia da caixa térmica por veículo, reatribuir entregas já aceites, avarias do armazém a meio da noite, os receptores avaliarem os doadores e uma vizinhança limitada para a escala. Obrigado; estamos disponíveis para perguntas.`);

  // ======================================================== ANEXOS
  pres.addSection({ title: "Anexos" });
  // A1 interface
  s = pres.addSlide({ masterName: "ANEXO", sectionTitle: "Anexos" });
  s.addText("Interface web para correr e ver as simulações (python -m interface)", { placeholder: "title" });
  s.addImage({ path: path.join(DIR, "ui_mapa.png"), x: M, y: 1.45, w: 6.0, h: 4.0, sizing: { type: "contain", w: 6.0, h: 4.0 }, altText: "Mapa animado da noite" });
  s.addImage({ path: path.join(DIR, "ui_resultados.png"), x: 6.73, y: 1.45, w: 6.0, h: 4.0, sizing: { type: "contain", w: 6.0, h: 4.0 }, altText: "Página de resultados" });
  texto(s, "Mapa da noite: repetição animada de quem levou o quê, de onde e para onde.", { x: M, y: 5.55, w: 6.0, h: 0.5, fontSize: 12, color: P.cinza });
  texto(s, "Resultados: indicadores, destino da comida, desperdício por motivo, receptores, resgatadores e sobras.", { x: 6.73, y: 5.55, w: 6.0, h: 0.5, fontSize: 12, color: P.cinza });
  cartao(s, M, 6.15, W - 2 * M, 0.7, "nota interface");
  texto(s, "Servidor local (biblioteca padrão do Python) em http://localhost:8765. Escolhe-se o cenário, a seed e os parâmetros; também compara cenários e corre baterias. Não faz parte do sistema multiagente: lança o mesmo comando do terminal e lê os ficheiros de resultados.",
    { x: M + 0.2, y: 6.18, w: W - 2 * M - 0.4, h: 0.65, fontSize: 11.5, valign: "middle" });

  // A2 consola
  s = pres.addSlide({ masterName: "ANEXO", sectionTitle: "Anexos" });
  s.addText("Exemplo de execução: S1, seed 2, com 20% de desistências", { placeholder: "title" });
  s.addImage({ path: path.join(DIR, "ui_simular.png"), x: M, y: 1.4, w: 8.2, h: 5.45, sizing: { type: "contain", w: 8.2, h: 5.45 }, altText: "Execução na interface" });
  texto(s, bullets([
    "Uma linha por acontecimento, com a hora simulada (18:00 = início)",
    "+ lote oferecido · > entregue ou guardado · x perdido · ! imprevisto",
    "No fim: para onde foi a comida, indicadores e sobras da noite",
    "No terminal: python -m v2.src.main S1 --seed 2 --param PROB_DESISTE=0.2",
    "--detalhe mostra todas as mensagens e decisões",
  ], { esp: 10 }), { x: 9.1, y: 1.6, w: 3.65, h: 5.0, fontSize: 13 });

  // A3 tabela completa
  s = pres.addSlide({ masterName: "ANEXO", sectionTitle: "Anexos" });
  s.addText("Resultados completos da v2 (médias; mínimo–máximo do resgate entre corridas)", { placeholder: "title" });
  const T = [
    ["S1", "5", "91% (87–93)", "94%", "69%", "21", "10", "185", "0,98", "1,78", "0,96", "46"],
    ["S2", "15", "33% (29–37)", "52%", "26%", "313", "120", "281", "0,82", "1,59", "0,88", "108"],
    ["S3", "5", "92% (89–96)", "95%", "69%", "16", "12", "196", "0,99", "1,83", "0,96", "54"],
    ["S4", "15", "76% (72–80)", "77%", "54%", "77", "3", "190", "0,79", "1,55", "0,96", "65"],
    ["S4 sem reputação", "15", "76% (73–81)", "78%", "54%", "73", "5", "190", "0,86", "1,45", "0,96", "56"],
    ["S4 dobro dos veículos", "15", "79% (76–81)", "79%", "56%", "70", "0", "154", "0,81", "1,40", "0,96", "86"],
    ["S1×2", "5", "93% (89–96)", "95%", "68%", "32", "18", "216", "0,98", "2,29", "0,97", "87"],
    ["S1 sem folga", "5", "78% (76–82)", "85%", "60%", "51", "23", "201", "0,96", "1,73", "0,93", "54"],
    ["S3 sem folga", "5", "76% (72–80)", "83%", "55%", "59", "23", "211", "0,96", "1,83", "0,94", "61"],
    ["S5 (avarias, transbordo)", "10", "82% (74–89)", "85%", "64%", "50", "10", "180", "0,89", "1,73", "0,93", "61"],
    ["S5 sem transbordo", "10", "78% (69–83)", "80%", "63%", "68", "6", "157", "0,92", "1,69", "0,94", "52"],
  ];
  const h3 = ["Cenário", "Corr.", "Resgate", "Sem desp.", "Direto", "Desp. kg", "Estoque kg", "Oferta→entr. min", "Recup.", "km/kg", "Jain", "Msg/entr."];
  s.addTable([h3.map((t) => ({ text: t, options: { bold: true, color: P.branco, fill: { color: P.escuro }, align: "center" } })),
    ...T.map((l) => l.map((t, j) => ({ text: t, options: { align: j === 0 ? "left" : "center" } })))],
  { x: M, y: 1.4, w: W - 2 * M, colW: [2.15, 0.6, 1.4, 0.95, 0.8, 0.9, 1.0, 1.35, 0.75, 0.75, 0.65, 0.83], fontSize: 11.5, color: P.texto,
    border: { type: "solid", pt: 0.75, color: HEX.grelha }, rowH: 0.36, margin: 0.05, objectName: "tabela completa" });
  texto(s, "Sem desperdício = entregue + em estoque. Desperdício por motivo, mínimos e máximos de todas as métricas: v2/resultados/resumo.json e docs/01-requisitos.md §1.9.9 (a v1: v1/resultados/ e §1.9.7).",
    { x: M, y: 6.35, w: W - 2 * M, h: 0.5, fontSize: 11.5, color: P.cinza });

  // A3b v2: trabalho futuro já testado
  s = pres.addSlide({ masterName: "ANEXO", sectionTitle: "Anexos" });
  s.addText("v1 (linha de base) contra v2 (entregue): mesmos cenários e seeds", { placeholder: "title" });
  const T2 = [
    ["S1", "91%", "91%", "27 → 21", "1,73 → 1,78", "0,96 → 0,96", "39 → 46"],
    ["S2", "27%", "33%", "341 → 313", "2,04 → 1,59", "0,83 → 0,88", "96 → 108"],
    ["S3", "92%", "92%", "27 → 16", "1,77 → 1,83", "0,93 → 0,96", "49 → 54"],
    ["S1 sem folga", "69%", "78%", "66 → 51", "1,33 → 1,73", "0,87 → 0,93", "71 → 54"],
    ["S3 sem folga", "68%", "76%", "70 → 59", "1,39 → 1,83", "0,87 → 0,94", "78 → 61"],
    ["S4 (v2: reputação partilhada)", "76%", "76%", "80 → 77", "1,41 → 1,55", "0,94 → 0,96", "52 → 65"],
    ["S4 sem reputação", "77%", "76%", "78 → 73", "1,32 → 1,45", "0,94 → 0,96", "55 → 56"],
    ["S1×2", "89%", "93%", "61 → 32", "2,23 → 2,29", "0,93 → 0,97", "75 → 87"],
  ];
  const h4 = ["Cenário", "Resgate v1", "Resgate v2", "Desperdício kg", "km/kg", "Jain", "Msg/entrega"];
  s.addTable([h4.map((t) => ({ text: t, options: { bold: true, color: P.branco, fill: { color: P.escuro }, align: "center" } })),
    ...T2.map((l) => l.map((t, j) => ({ text: t, options: { align: j === 0 ? "left" : "center", bold: j === 2 } })))],
  { x: M, y: 1.4, w: W - 2 * M, colW: [3.5, 1.3, 1.4, 1.7, 1.5, 1.4, 1.3].map((c) => c * (W - 2 * M) / 12.1), fontSize: 12, color: P.texto,
    border: { type: "solid", pt: 0.75, color: HEX.grelha }, rowH: 0.36, margin: 0.04, objectName: "tabela v2" });
  texto(s, rich([["O que mudou: ", { bold: true }], ["distância e equidade na escolha do destino; poupar veículos grandes; dividir lotes entre resgatadores; refrigerados esperam por uma ONG/abrigo; AnunciarNecessidade (P1); TrocarTestemunho (P8); S5 (avarias depois da recolha, com transbordo). Ganha onde falta transporte e desperdiça menos; custa mais km por kg (cada viagem leva menos) e mais mensagens (testemunhos). Detalhe: v2/src/README.md e docs/01-requisitos.md §1.9.9.", {}]]),
    { x: M, y: 6.05, w: W - 2 * M, h: 0.65, fontSize: 11, color: P.cinza });
  s.addNotes(`Se perguntarem pela comparação: os mesmos cenários e seeds, com e sem as melhorias. A v2 ganha onde falta transporte (sem folga, 69 para 78%; S2, 27 para 33%), porque os lotes se dividem entre os veículos livres. Com folga, o resgate fica parecido, mas desperdiça menos, porque os refrigerados esperam por uma ONG em vez de irem ao armazém. Custa mais quilómetros por kg, porque cada viagem leva menos, e mais mensagens, sobretudo dos testemunhos entre doadores.`);

  // A3c ablação
  s = pres.addSlide({ masterName: "ANEXO", sectionTitle: "Anexos" });
  s.addText("Ablação: o ganho da v2 vem de dividir lotes e de os refrigerados esperarem", { placeholder: "title" });
  const T3 = [
    ["v2 completa", "78%", "51", "33%", "1,59"],
    ["sem dividir o lote", "71%", "55", "27%", "2,11"],
    ["sem refrigerados à espera", "74%", "75", "30%", "1,77"],
    ["sem distância", "79%", "57", "29%", "1,79"],
    ["sem equidade", "78%", "50", "32%", "1,62"],
    ["sem poupar veículos grandes", "79%", "48", "30%", "1,85"],
    ["sem AnunciarNecessidade", "82%", "37", "30%", "1,80"],
    ["v1 (tudo desligado)", "69%", "66", "27%", "2,04"],
  ];
  const h5 = ["Desligado (um de cada vez)", "Resgate S1 sem folga", "Desperdício kg S1 sem folga", "Resgate S2", "km/kg S2"];
  s.addTable([h5.map((t) => ({ text: t, options: { bold: true, color: P.branco, fill: { color: P.escuro }, align: "center" } })),
    ...T3.map((l, i) => l.map((t, j) => ({ text: t, options: { align: j === 0 ? "left" : "center", bold: i === 1 || i === 2 } })))],
  { x: M, y: 1.4, w: 8.3, colW: [2.9, 1.35, 1.45, 1.3, 1.3], fontSize: 12, color: P.texto,
    border: { type: "solid", pt: 0.75, color: HEX.grelha }, rowH: 0.42, margin: 0.05, objectName: "tabela ablação" });
  texto(s, bullets([
    "Dividir o lote é o que mais vale: sem ele, o resgate cai para perto da v1",
    "Os refrigerados à espera de uma ONG/abrigo cortam o desperdício e o que entra no armazém",
    "A distância poupa km; a equidade melhora a distribuição, não o resgate (S2: Jain 0,78 → 0,88)",
    "Poupar veículos grandes e AnunciarNecessidade: sem efeito mensurável",
  ], { esp: 12 }), { x: 9.2, y: 1.5, w: 3.55, h: 4.6, fontSize: 13 });
  texto(s, "5 corridas por linha (v2 completa e S2 sem equidade: 15). Diferenças de resgate abaixo de ~3 pontos estão dentro da variação entre corridas. Cada mecanismo tem um interruptor em v2/src/config.py.",
    { x: M, y: 5.35, w: 8.3, h: 0.8, fontSize: 11.5, color: P.cinza });
  s.addNotes(`Se perguntarem que melhoria vale o quê: desligámos uma de cada vez nos dois cenários onde falta transporte. Dividir o lote entre resgatadores é a que mais vale; sem ela, o resgate volta para perto da v1. Os refrigerados esperarem por uma ONG cortam o desperdício. A distância poupa quilómetros, e a equidade melhora a distribuição entre ONGs sem custar comida. Poupar veículos grandes e anunciar a necessidade não mudam o resultado: ficam porque não custam comida e o P1 é um protocolo do modelo.`);

  // A4 S2 detalhe
  s = pres.addSlide({ masterName: "ANEXO", sectionTitle: "Anexos" });
  s.addText("S2 em detalhe (v2): para onde foram os 650 kg do pico", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "kg", labels: ["Chegou às ONGs", "Fica em estoque (amanhã)", "Venceu à espera de transporte", "Sobra deitada fora no fecho", "Outros (frio partido, vencido em estoque)"], values: [215, 120, 175, 75, 66] }], {
    x: M, y: 1.45, w: 7.4, h: 5.2, barDir: "bar", chartColors: [HEX.verde, HEX.azul, HEX.vermelho, HEX.laranja, HEX.cinza], invertedColors: [HEX.verde],
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0\" kg\"", dataLabelFontSize: 12, dataLabelColor: HEX.texto, dataLabelFontFace: "+mn-lt",
    valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, catAxisLabelColor: HEX.texto, catAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt",
    catAxisOrientation: "maxMin", showLegend: false, objectName: "gráfico S2",
  });
  texto(s, bullets([
    "Na v1, antes do fecho às 04h, o S2 chegava a 62%: a \"noite\" ia até às 16h do dia seguinte",
    "Os 2 resgatadores andam ocupados a noite toda. Na v1, um lote de 30 kg chegou a 70 tentativas (só o carro o leva); na v2, divide-se pelos veículos livres",
    "Operadores do armazém ocupados 21% do tempo: não são o gargalo",
  ], { esp: 12 }), { x: 8.3, y: 1.7, w: 4.45, h: 4.8, fontSize: 13 });

  // A5 regras
  s = pres.addSlide({ masterName: "ANEXO", sectionTitle: "Anexos" });
  s.addText("Regras organizacionais (Gaia) e onde estão no código", { placeholder: "title" });
  const regras = [
    ["OS1", "Nenhuma entidade decide destinos por terceiros nem vê a necessidade de todos", "quem tem o lote conduz; o armazém é um serviço"],
    ["OS2", "Um lote (ou parte) nunca está prometido a dois destinos ou dois resgatadores", "reserva na proposta; accept com os kg"],
    ["OS3", "Quem doa não certifica o próprio alimento; quem entrega não o inspeciona", "verificação na recolha e na entrega"],
    ["OS4/5", "Frio no máximo 60 min fora do frio; nada vencido ou inseguro é entregue", "recusa de viagens; inspeção; descarte na doca"],
    ["OS6", "Ninguém aceita acima da capacidade (veículo, zona, receptor, operador)", "livre_kg, recusa_porque"],
    ["OL1/5", "Todo o lote acaba entregue, em estoque ou descartado, nunca esquecido", "reoferta de 20 em 20 min; ciclo do armazém"],
    ["OL2", "Uma falha de transporte leva a nova tentativa enquanto o lote for seguro", "nova tentativa pelo motivo da falha"],
    ["OL3", "Toda a entrega alimenta a reputação", "tempo ÷ reputação; só conta depois de aceitar; testemunhos (P8)"],
  ];
  s.addTable([["Regra", "O que garante", "Como"].map((t) => ({ text: t, options: { bold: true, color: P.branco, fill: { color: P.escuro } } })),
    ...regras.map((l) => [{ text: l[0], options: { bold: true, color: P.verde } }, { text: l[1] }, { text: l[2], options: { color: P.cinza } }])],
  { x: M, y: 1.4, w: W - 2 * M, colW: [1.0, 6.6, 4.53], fontSize: 12, color: P.texto, border: { type: "solid", pt: 0.75, color: HEX.grelha }, rowH: 0.52, margin: 0.07, objectName: "tabela regras" });

  // A6 exemplo de decisão + reputação
  s = pres.addSlide({ masterName: "ANEXO", sectionTitle: "Anexos" });
  s.addText("Exemplo de decisão local e evolução da reputação", { placeholder: "title" });
  cartao(s, M, 1.45, 5.9, 2.6, "exemplo decisão", "FBEFE3");
  texto(s, rich([["Lote congelado do restaurante (2,3) para o abrigo (9,9)\n", { bold: true }],
    ["Bicicleta de carga: 13 km ÷ 0,25 km/min = 52 min + 10 min de carga e descarga = ", {}], ["62 min > 60 → recusa", { bold: true, color: P.vermelho }],
    ["\nCarro: 36 min com carga (≤ 60) → ", {}], ["propõe e fica com o lote", { bold: true, color: P.verde }]]),
    { x: M + 0.25, y: 1.6, w: 5.4, h: 2.35, fontSize: 14 });
  texto(s, "Cada resgatador faz esta conta sozinho, com a sua posição, velocidade e caixa térmica; ninguém a faz por ele.", { x: M, y: 4.25, w: 5.9, h: 0.8, fontSize: 13, color: P.cinza });
  s.addChart(pres.charts.LINE, [{ name: "Reputação", labels: ["Início", "1.ª falha", "2.ª falha", "3.ª falha", "4.ª falha"], values: [0.5, 0.33, 0.25, 0.2, 0.17] }], {
    x: 6.9, y: 1.45, w: 5.85, h: 4.2, chartColors: [HEX.laranja], lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 8,
    showValue: true, dataLabelPosition: "t", dataLabelFormatCode: "0.00", dataLabelFontSize: 11, dataLabelColor: HEX.texto, dataLabelFontFace: "+mn-lt",
    valAxisMinVal: 0, valAxisMaxVal: 1, valAxisLabelColor: HEX.cinza, valAxisLabelFontFace: "+mn-lt", valGridLine: { color: HEX.grelha, size: 0.5 }, catGridLine: { style: "none" },
    catAxisLabelColor: HEX.texto, catAxisLabelFontFace: "+mn-lt", showLegend: false,
    showTitle: true, title: "Reputação de um carro que desiste sempre (vista por um restaurante)", titleFontSize: 12, titleColor: HEX.texto, titleFontFace: "+mn-lt",
    objectName: "gráfico reputação",
  });
  texto(s, "As novas tentativas foram para a bicicleta de carga, cuja reputação subiu até 0,80; os 3 lotes foram entregues.", { x: 6.9, y: 5.8, w: 5.85, h: 0.6, fontSize: 12, color: P.cinza });

  // A7 como chegámos aqui
  s = pres.addSlide({ masterName: "ANEXO", sectionTitle: "Anexos" });
  s.addText("Como chegámos aqui: o que a primeira bateria de testes mostrou", { placeholder: "title" });
  texto(s, "Primeira bateria (5 corridas): S1 0,89 · S2 0,27 · S3 0,33 · S4 0,59. Separámos o que era efeito legítimo do cenário do que eram defeitos do modelo:", { x: M, y: 1.4, w: W - 2 * M, h: 0.65, fontSize: 14 });
  const corr = [
    ["Perda de mensagens retirada", "Era um acréscimo nosso ao tema; perder o aviso de entrega fazia descartar comida que tinha chegado. O tema K não a pede."],
    ["Fim da corrida pelo destino dos lotes", "Antes parava aos 600 min com lotes a meio. Agora a noite fecha às 04h, as viagens terminam e as sobras ficam identificadas."],
    ["ConfirmarColeta (P4)", "O no-show só era detetado ao fim de 3 × a viagem (até ~140 min). Agora na hora da recolha + 15 min."],
    ["Voltar a oferecer (OL1)", "Com ONGs/abrigos momentaneamente reservados, o restaurante desistia da parte. Agora volta a oferecer de 20 em 20 min (S3: 18% → 92%)."],
    ["Lote repartido (D13)", "Proposta do grupo: o lote ia a uma só ONG/abrigo e o resto ao armazém (3 viagens). Agora reparte-se pelas ONGs/abrigos."],
  ];
  corr.forEach(([t, d], i) => {
    const y = 2.2 + i * 0.92;
    cartao(s, M, y, W - 2 * M, 0.8, "correção " + i, i % 2 ? P.branco : P.tint);
    texto(s, t, { x: M + 0.2, y, w: 3.4, h: 0.8, fontSize: 13.5, bold: true, color: P.verde, valign: "middle" });
    texto(s, d, { x: M + 3.7, y, w: W - 2 * M - 3.9, h: 0.8, fontSize: 12.5, valign: "middle" });
  });

  // A8 Gaia
  s = pres.addSlide({ masterName: "ANEXO", sectionTitle: "Anexos" });
  s.addText("Processo Gaia: dos papéis aos agentes SPADE", { placeholder: "title" });
  const fases = ["Requisitos", "Análise", "Design arquitetural", "Design detalhado", "Implementação", "Avaliação"];
  fases.forEach((f, i) => {
    const x = M + i * 2.03;
    s.addShape(pres.shapes.CHEVRON, { x, y: 1.45, w: 1.95, h: 0.75, fill: { color: P.verde }, line: { type: "none" }, objectName: "fase " + f });
    texto(s, f, { x: x + 0.3, y: 1.45, w: 1.4, h: 0.75, fontSize: 11.5, bold: true, color: P.branco, valign: "middle", align: "center" });
  });
  const mapa = [
    ["DOADOR, EMPARELHADOR, ORG. DE TRANSPORTE, AVALIADOR", "RestauranteAgent (e ArmazemAgent, com o seu estoque)"],
    ["TRANSPORTADOR, VERIFICADOR (recolha)", "ResgatadorAgent"],
    ["RECEPTOR, VERIFICADOR (entrega)", "OngAgent (ONGs e abrigos, com parâmetros diferentes)"],
    ["ARMAZENADOR, OPERADOR", "ArmazemAgent (operadores internos, decisão D7)"],
  ];
  s.addTable([["Papéis Gaia", "Agente SPADE"].map((t) => ({ text: t, options: { bold: true, color: P.branco, fill: { color: P.escuro } } })),
    ...mapa.map(([a, b]) => [{ text: a }, { text: b, options: { bold: true } }])],
  { x: M, y: 2.55, w: W - 2 * M, colW: [6.0, 6.13], fontSize: 13, color: P.texto, border: { type: "solid", pt: 0.75, color: HEX.grelha }, rowH: 0.5, margin: 0.08, objectName: "tabela papéis" });
  texto(s, "Estrutura organizacional: coletivo de pares com mercado (Contract Net), sem hierarquia. Documentação: docs/01 (requisitos e decisões D1–D13), docs/02 (análise Gaia), docs/03 (protocolos FIPA).",
    { x: M, y: 5.35, w: W - 2 * M, h: 0.8, fontSize: 13, color: P.cinza });

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("escrito", OUT);
}

construir().catch((e) => { console.error(e); process.exit(1); });

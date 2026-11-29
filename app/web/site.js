"use strict";

const $ = id => document.getElementById(id);
const esc = value => String(value ?? "—").replace(/[&<>"']/g, char =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
const title = value => value.replaceAll("_", " ");
const table = (headers, rows) => rows.length
  ? `<div class="scroll" tabindex="0"><table><thead><tr>${headers.map(h => `<th scope="col">${esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.map(row => `<tr>${row.map(value => `<td>${esc(value)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`
  : "<p>Nenhum resultado.</p>";
const detail = row => `<details><summary>Ver campos</summary>${table(["Campo", "Valor"], Object.entries(row).map(([key, value]) => [title(key), typeof value === "object" && value !== null ? JSON.stringify(value) : value]))}</details>`;

async function api(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw Error(typeof data.detail === "string" ? data.detail : "Confira os campos informados.");
  return data;
}

async function display(id, load) {
  $(id).textContent = "Carregando…";
  try {
    $(id).innerHTML = await load();
  } catch (error) {
    $(id).innerHTML = `<p class="error">${esc(error.message)}</p>`;
  }
}

function bars(rows, max) {
  return rows.map(([name, value, label]) =>
    `<div class="bar"><span>${esc(name)}</span><progress aria-label="${esc(name)}" value="${esc(value)}" max="${esc(max)}"></progress><strong>${esc(label ?? value)}</strong></div>`).join("");
}

const pageSize = 15;
let offset = 0;
let requestId = 0;
async function catalog() {
  const current = ++requestId;
  const params = new URLSearchParams({ limite: pageSize + 1, offset });
  for (const [name, value] of new FormData($("local"))) {
    if (value.trim()) params.set(name, value.trim());
  }
  $("anterior").disabled = $("proximo").disabled = true;
  $("catalogo").textContent = "Carregando…";
  try {
    const data = await api("/produtos/?" + params);
    if (current !== requestId) return;
    $("anterior").disabled = offset === 0;
    $("proximo").disabled = data.length <= pageSize;
    $("catalogo").innerHTML = data.length ? `<p>Resultados ${offset + 1} a ${offset + Math.min(pageSize, data.length)} do filtro atual.</p><div class="scroll" tabindex="0"><table><thead><tr><th>Produto</th><th>Marca</th><th>Categoria</th><th>Sabor</th><th>Ficha</th></tr></thead><tbody>${data.slice(0,pageSize).map(row => `<tr><td>${esc(row.nome)}</td><td>${esc(row.marca_padronizada)}</td><td>${esc(row.categoria_final)}</td><td>${esc(row.sabores_padronizados)}</td><td>${detail(row)}</td></tr>`).join("")}</tbody></table></div>` : "<p>Nenhum produto encontrado.</p>";
  } catch (error) {
    if (current === requestId) $("catalogo").textContent = error.message;
  }
}

$("local").onsubmit = event => { event.preventDefault(); offset = 0; catalog(); };
$("anterior").onclick = () => { offset -= pageSize; catalog(); };
$("proximo").onclick = () => { offset += pageSize; catalog(); };
let composition;
function renderComposition() {
  display("composicao", async () => {
    const stats = composition ??= await api("/ingredientes");
    const field = $("indicador").value;
    const selected = stats[field];
    if (field === "nutricao") return table(["Componente", "Unidade", "Valores válidos", "Ausentes", "Mediana"], Object.entries(selected).map(([key, value]) => [title(key), value.unidade, value.validos, value.ausentes, value.mediana?.toLocaleString("pt-BR", {maximumFractionDigits: 2})]));
    return `<p>${selected.validos} preenchidos de ${stats.total_produtos} produtos. Até dez itens mais frequentes. Um produto pode contribuir com mais de um item em campos de respostas múltiplas.</p>` + bars(selected.itens.slice(0,10).map(item => [item.valor, item.quantidade]), selected.validos || 1);
  });
}
$("indicador").onchange = renderComposition;

$("off").onsubmit = event => {
  event.preventDefault();
  const params = new FormData(event.currentTarget);
  const code = params.get("codigo").trim();
  const button = event.currentTarget.querySelector("button");
  button.disabled = true;
  display("externo", async () => {
    const url = code ? "/produtos/open-food-facts/" + encodeURIComponent(code) : "/produtos/open-food-facts?" + new URLSearchParams({categoria: params.get("categoria"), limite: 5});
    const result = await api(url);
    if (result.estado !== "ok") return `<p>Open Food Facts · ${esc(result.mensagem || (result.estado === "vazio" ? "Nenhum produto encontrado." : result.estado))}</p>`;
    return `<p>Open Food Facts · ${result.quantidade} registros retornados nesta consulta · ${esc(new Date(result.consultado_em).toLocaleString("pt-BR"))}</p>` + result.dados.map(item => `<article><h3>${esc(item.nome || item.codigo_barras)}</h3>${detail(item)}</article>`).join("");
  }).finally(() => { button.disabled = false; });
};

const themes = {
  estudos_cientificos: ["Estudo e amostra", "Contexto, metodologia e participantes."],
  perfil_demografico: ["Perfil dos participantes", "Composição da amostra estudada."],
  habitos_consumo: ["Hábitos de consumo", "Hábitos declarados, como frequência. O estudo informa 107 participantes que consomem mais de três vezes por semana em um trecho e 31 em outro. As duas extrações estão disponíveis abaixo."],
  preferencias_sabores: ["Sabores mencionados", "Morango e frutas vermelhas aparecem com 50 e 42 menções. Esses sabores podem ser priorizados para investigação de formulações."],
  ingredientes_funcionais_preferidos: ["Ingredientes funcionais", "Probióticos receberam 75 menções. Esse resultado ajuda a escolher hipóteses para testar, junto com estabilidade e aceitação sensorial."],
  motivacoes_consumo: ["Motivações", "Saúde intestinal, digestão e praticidade aparecem entre as razões registradas."],
  barreiras_consumo: ["Barreiras", "Preço, sabor e disponibilidade aparecem entre as barreiras registradas."],
  classes_tematicas: ["Classes temáticas", "Temas de análise do corpus e características valorizadas. Percentuais do corpus têm unidade própria."],
  evidencias_qualitativas: ["Aspectos qualitativos", "Contexto e atributos que podem orientar hipóteses de formulação."],
  limitacoes_estudos: ["Limitações do estudo", "Restrições de interpretação e notas sobre o acesso aos resultados."]
};
let study;
Object.entries(themes).forEach(([key, values]) => $("tema").add(new Option(values[0], key)));
async function preferences() {
  display("freire", async () => {
    study ??= await api("/preferencias");
    const key = $("tema").value;
    const rows = study.tabelas[key];
    const heading = `<p>${esc(themes[key][1])} ${rows.length} registros neste tema. O acervo tem ${study.registros} registros em dez tabelas.</p>`;
    if (key === "estudos_cientificos") return heading + rows.map(detail).join("");
    const confirmed = rows.filter(row => row.status_validacao === "Conferido no PDF" && Number.isFinite(row.frequencia_absoluta));
    const units = new Set(confirmed.map(row => row.unidade));
    const chart = confirmed.length > 1 && units.size === 1 ? bars(confirmed.slice(0,10).map(row => [row.variavel, row.frequencia_absoluta]), Math.max(1, ...confirmed.map(row => row.frequencia_absoluta))) : "";
    return heading + chart + rows.map(row => `<details><summary>${esc(row.variavel || row.descricao || row.categoria)} · ${esc(row.status_validacao)}</summary>${table(["Campo", "Valor"], Object.entries(row).map(([name, value]) => [title(name), value]))}</details>`).join("");
  });
}
$("tema").onchange = preferences;

$("reviews").onsubmit = event => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const button = event.currentTarget.querySelector("button");
  button.disabled = true;
  display("resultado", async () => {
    const data = await api("/avaliacoes", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({
      autorizacao: form.has("autorizacao"), natureza: "autorizado",
      textos: form.get("textos").split(/\r?\n/).map(text => text.trim()).filter(Boolean)
    })});
    return table(["Aspecto", "Avaliações com menção", "Ocorrências", "Total do lote"], data.dados.map(item => [title(item.aspecto), item.avaliacoes_com_mencao, item.ocorrencias_lexicais, item.denominador]));
  }).finally(() => { button.disabled = false; });
};

let sources;
function dictionary() {
  if (!sources) return;
  const term = $("variavel").value.trim().toLocaleLowerCase("pt-BR");
  const rows = sources.variaveis.filter(item => item.base === $("base").value && (item.nome + " " + item.tabela).toLocaleLowerCase("pt-BR").includes(term));
  $("dicionario").innerHTML = `<p>${rows.length} variáveis encontradas.</p>` + table(["Tabela", "Variável", "Significado", "Unidade", "Preenchidos", "Ausentes"], rows.map(item => [item.tabela, item.nome, item.descricao, item.unidade, item.validos, item.ausentes]));
}
$("base").onchange = $("variavel").oninput = dictionary;

const visited = new Set();
function navigate() {
  const id = ["inicio", "produtos", "preferencias", "avaliacoes", "dados"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "inicio";
  document.querySelectorAll("main > section").forEach(section => { section.hidden = section.id !== id; });
  document.querySelectorAll("nav a").forEach(link => {
    if (link.hash === "#" + id) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  if (visited.has(id)) return;
  visited.add(id);
  if (id === "produtos") { catalog(); renderComposition(); }
  if (id === "preferencias") preferences();
  if (id === "dados") display("fontes", async () => {
    sources ??= await api("/fontes");
    dictionary();
    return sources.bases.map(base => `<article class="panel"><h2>${esc(base.nome)}</h2><p>${esc(base.metodo)} ${esc(base.limite)}</p><p>${esc(base.contribuicao)}</p><a href="${esc(base.referencia)}">Consultar fonte original</a></article>`).join("");
  });
}
window.addEventListener("hashchange", navigate);
navigate();

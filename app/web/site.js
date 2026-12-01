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

const filtros = $("filtros");
const contagem = new Intl.NumberFormat("pt-BR");
const reais = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const numero = value => value == null ? "—" : contagem.format(value);
const moeda = value => value == null ? "—" : reais.format(value);
const tamanhoPagina = 20;
let modo;
let opcoes;
let painel;
let consulta = new URLSearchParams();
let offset = 0;
let buscaPainel = 0;
let buscaRegistros = 0;

function preencher(select, valores) {
  select.replaceChildren(new Option("Todos", ""), ...valores.map(([id, nome]) => new Option(nome, id)));
}

function estados() {
  const regiao = filtros.elements.regiao.value;
  const ufs = regiao ? opcoes.regioes[regiao] : Object.assign({}, ...Object.values(opcoes.regioes));
  const anterior = filtros.elements.uf.value;
  preencher(filtros.elements.uf, Object.entries(ufs));
  if (anterior in ufs) filtros.elements.uf.value = anterior;
}

async function carregarMercado() {
  try {
    opcoes ??= await api("/pof/opcoes");
    const e = filtros.elements;
    preencher(e.categoria, opcoes.categorias.map(c => [c, c]));
    preencher(e.regiao, Object.keys(opcoes.regioes).map(r => [r, r]));
    preencher(e.situacao, Object.entries(opcoes.situacoes));
    preencher(e.faixa, opcoes.faixas.map(f => [f.codigo, f.descricao]));
    preencher(e.forma, opcoes.formas.map(f => [f.codigo, f.descricao]));
    preencher(e.modulo, Object.entries(opcoes.modulos));
    estados();
    await atualizar();
  } catch (error) {
    $("indicadores").textContent = error.message;
  }
}

function rotulo(dim, valor) {
  const ufs = Object.assign({}, ...Object.values(opcoes.regioes));
  const nomes = {
    geografia: ufs[valor],
    "situacao-domiciliar": opcoes.situacoes[valor],
    "faixas-renda": opcoes.faixas.find(f => f.codigo === valor)?.descricao,
    "formas-aquisicao": opcoes.formas.find(f => f.codigo === valor)?.descricao
  };
  return nomes[dim] ?? valor;
}

function grafico() {
  if (!painel) return;
  const dim = $("dimensao").value;
  const medida = $("medida").value;
  const linhas = painel[dim].slice().sort((a, b) => (b[medida] ?? 0) - (a[medida] ?? 0));
  const formatar = medida === "registros_amostrais" ? numero : moeda;
  const max = Math.max(1, ...linhas.map(linha => linha[medida] ?? 0));
  $("grafico").innerHTML = bars(linhas.map(linha => [rotulo(dim, linha.grupo), linha[medida], formatar(linha[medida])]), max)
    + table(["Grupo", "Registros na amostra", "UCs com registro", "UCs na amostra do domínio",
      "Despesa mensal total ponderada", "Despesa mensal média ponderada por UC"],
      linhas.map(linha => [rotulo(dim, linha.grupo), numero(linha.registros_amostrais),
        numero(linha.ucs_com_registro), numero(linha.ucs_amostrais_dominio),
        moeda(linha.despesa_mensal_expandida_rs), moeda(linha.despesa_media_mensal_por_uc_rs)]));
}

async function registros() {
  const atual = ++buscaRegistros;
  const recorte = $("recorte").value;
  const params = new URLSearchParams(consulta);
  if (recorte === "classificacao-incerta") params.delete("categoria");
  params.set("offset", offset);
  params.set("limite", tamanhoPagina);
  $("anterior").disabled = $("proximo").disabled = true;
  $("aquisicoes").textContent = "Carregando…";
  try {
    const resposta = await api("/pof/" + recorte + "?" + params);
    if (atual !== buscaRegistros) return;
    const nota = recorte === "classificacao-incerta" ? "<p>Este recorte ignora o filtro de categoria e fica fora dos indicadores principais.</p>" : "";
    $("aquisicoes").innerHTML = nota + `<p>Mostrando ${numero(resposta.dados.length)} de ${numero(resposta.total)} registros (${numero(offset)} anteriores).</p>`
      + table(["Código", "Produto", "UF", "Contexto", "Forma", "Valor corrente", "Valor deflacionado"],
        resposta.dados.map(r => [r.v9001, r.produto, rotulo("geografia", r.uf),
          r.contexto, r.forma, moeda(r.valor_corrente), moeda(r.valor_deflacionado)]));
    $("anterior").disabled = offset === 0;
    $("proximo").disabled = offset + tamanhoPagina >= resposta.total;
  } catch (error) {
    if (atual === buscaRegistros) $("aquisicoes").textContent = error.message;
  }
}

async function atualizar() {
  const atual = ++buscaPainel;
  consulta = new URLSearchParams([...new FormData(filtros)].filter(([, valor]) => valor));
  offset = 0;
  $("indicadores").textContent = "Carregando…";
  const lista = registros();
  try {
    const resposta = await api("/pof/painel?" + consulta);
    if (atual !== buscaPainel) return;
    painel = resposta.dados;
    const total = painel.indicadores[0];
    $("indicadores").innerHTML = total ? table(
      ["Registros na amostra", "UCs com registro", "Despesa mensal média ponderada por UC"],
      [[numero(total.registros_amostrais), numero(total.ucs_com_registro),
        moeda(total.despesa_media_mensal_por_uc_rs)]]
    ) + `<p>${esc(resposta.metodologia.despesa)}</p><p>${esc(resposta.metodologia.formas)} ${esc(resposta.metodologia.limites)}</p>` : "<p>Nenhum registro para os filtros aplicados.</p>";
    const p = painel.perfil;
    $("perfil-pof").innerHTML = table(["Medida", "Valor"], [
      ["UCs com registro", numero(p.unidades_com_registro)],
      ["Moradores vinculados às UCs", numero(p.moradores_vinculados_as_ucs)],
      ["Média de moradores por UC", numero(p.media_amostral_moradores_por_uc)],
      ["UCs com menores de 18 anos identificados", numero(p.ucs_com_menores_identificados)],
      ["Renda bruta mensal média por UC", moeda(p.media_amostral_renda_mensal_uc_rs)],
      ["UCs com renda disponível", numero(p.ucs_com_renda_disponivel)]
    ]);
    grafico();
  } catch (error) {
    if (atual === buscaPainel) {
      painel = undefined;
      $("indicadores").textContent = error.message;
      $("perfil-pof").replaceChildren();
      $("grafico").replaceChildren();
    }
  }
  await lista;
}

filtros.elements.regiao.onchange = estados;
filtros.onsubmit = event => { event.preventDefault(); atualizar(); };
filtros.onreset = () => setTimeout(() => { estados(); atualizar(); }, 0);
$("dimensao").onchange = $("medida").onchange = grafico;
$("recorte").onchange = () => { offset = 0; registros(); };
$("anterior").onclick = () => { offset -= tamanhoPagina; registros(); };
$("proximo").onclick = () => { offset += tamanhoPagina; registros(); };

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
$("tema").value = "perfil_demografico";
async function preferences() {
  display("freire", async () => {
    study ??= await api("/preferencias");
    const key = $("tema").value;
    const rows = study.tabelas[key];
    const heading = `<p>${esc(themes[key][1])} ${rows.length} registros neste tema. O acervo tem ${study.registros} registros em dez tabelas.</p>`;
    if (key === "estudos_cientificos") {
      return heading + table(["Campo", "Valor"], rows.flatMap(row =>
        Object.entries(row).map(([name, value]) => [title(name), value])));
    }
    const confirmed = rows.filter(row => row.status_validacao === "Conferido no PDF" && Number.isFinite(row.frequencia_absoluta));
    const units = new Set(confirmed.map(row => row.unidade));
    const chart = confirmed.length > 1 && units.size === 1 ? bars(confirmed.slice(0,10).map(row => [row.variavel, row.frequencia_absoluta]), Math.max(1, ...confirmed.map(row => row.frequencia_absoluta))) : "";
    const results = table(
      ["Resultado", "Frequência", "Percentual (%)", "Unidade", "Denominador"],
      rows.map(row => [row.variavel || row.descricao || row.categoria,
        row.frequencia_absoluta, row.percentual, row.unidade, row.denominador])
    );
    return heading + chart + results + rows.map(row => `<details><summary>${esc(row.variavel || row.descricao || row.categoria)} · ${esc(row.status_validacao)}</summary>${table(["Campo", "Valor"], Object.entries(row).map(([name, value]) => [title(name), value]))}</details>`).join("");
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
async function carregarPublicacao() {
  await display("publicacao-pof", async () => {
    const resultado = await api("/pof/publico");
    const metodo = resultado.metodologia;
    return "<h2>Indicadores nacionais por categoria</h2>"
      + `<p>${esc(metodo.abrangencia)} ${esc(metodo.arredondamento)}</p>`
      + "<p>São estimativas pontuais sem intervalos de confiança. As unidades de consumo representam famílias da amostra. As linhas do levantamento descrevem aquisições e despesas.</p>"
      + bars(resultado.categorias.map(c => [c.categoria, c.registros_amostrais_aproximados,
        numero(c.registros_amostrais_aproximados)]), Math.max(1, ...resultado.categorias.map(c => c.registros_amostrais_aproximados)))
      + table(["Categoria", "Registros aproximados na amostra", "Despesa mensal média aproximada por UC"],
        resultado.categorias.map(c => [c.categoria, numero(c.registros_amostrais_aproximados),
          moeda(c.despesa_media_mensal_por_uc_rs_aproximada)]));
  });
}

function navigate() {
  const secoes = ["inicio", "mercado", "preferencias", "dados"];
  if (modo === "local") secoes.push("avaliacoes");
  const id = secoes.includes(location.hash.slice(1)) ? location.hash.slice(1) : "inicio";
  document.querySelectorAll("main > section").forEach(section => { section.hidden = section.id !== id; });
  document.querySelectorAll("nav a").forEach(link => {
    if (link.hash === "#" + id) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  if (visited.has(id)) return;
  visited.add(id);
  if (id === "mercado") {
    if (modo === "local") carregarMercado();
    else carregarPublicacao();
  }
  if (id === "preferencias") preferences();
  if (id === "dados") display("fontes", async () => {
    sources ??= await api("/fontes");
    dictionary();
    return sources.bases.map(base => `<article class="panel"><h2>${esc(base.nome)}</h2><p>${esc(base.metodo)} ${esc(base.limite)}</p><p>${esc(base.contribuicao)}</p><a href="${esc(base.referencia)}">Consultar fonte original</a></article>`).join("");
  });
}
async function iniciar() {
  try {
    ({modo} = await api("/pof/metadados"));
  } catch (error) {
    modo = "publico";
  }
  $("exploracao-local").hidden = modo !== "local";
  $("publicacao-pof").hidden = modo !== "publico";
  document.querySelector('nav a[href="#avaliacoes"]').hidden = modo !== "local";
  if (modo === "publico") {
    $("base").querySelector('option[value="pof"]').remove();
  }
  window.addEventListener("hashchange", navigate);
  navigate();
}

iniciar();

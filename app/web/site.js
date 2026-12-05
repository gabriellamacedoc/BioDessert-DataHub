"use strict";

const $ = id => document.getElementById(id);
const escape = value => String(value ?? "").replace(/[&<>"']/g, ch => (
  {"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[ch]
));
const number = new Intl.NumberFormat("pt-BR", {maximumFractionDigits: 2});
const money = new Intl.NumberFormat("pt-BR", {style: "currency", currency: "BRL"});
const percent = new Intl.NumberFormat("pt-BR", {style: "percent", maximumFractionDigits: 2});
const n = v => v == null ? "—" : number.format(v);
const rs = v => v == null ? "—" : money.format(v);
const pct = v => v == null ? "—" : percent.format(v);
const noData = "Nenhum registro para a seleção.";
const normalize = v => String(v ?? "").normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
const readable = v => String(v ?? "").replaceAll("_", " ");
const surface = (title, html, note = "") => `<section class="surface"><h2>${escape(title)}</h2>${note ? `<p class="note">${escape(note)}</p>` : ""}${html}</section>`;
const disclosure = (title, html) => `<details class="disclosure supplemental"><summary>${escape(title)}</summary>${html}</details>`;
const empty = (msg = noData) => `<p class="status">${escape(msg)}</p>`;
const fields = pairs => `<dl class="field-list">${pairs.map(([key,value]) =>
  `<dt>${escape(key)}</dt><dd>${escape(value ?? "Indisponível")}</dd>`).join("")}</dl>`;

async function api(path, options) {
  let response;
  try { response = await fetch(path, options); }
  catch { throw Error("Falha de conexão. Verifique se o servidor está ativo."); }
  if (!response.ok) {
    if (response.status === 503) throw Error("A fonte está temporariamente indisponível.");
    if (response.status === 413) throw Error("O lote ultrapassa o tamanho permitido.");
    if (response.status === 415) throw Error("Use o formato JSON para enviar o lote.");
    if (response.status === 422) throw Error("Confira os filtros ou os dados informados.");
    throw Error("A consulta não pôde ser concluída.");
  }
  return response.json();
}
const requests = new Map();
function cached(path) {
  if (!requests.has(path)) requests.set(path, api(path).catch(error => { requests.delete(path); throw error; }));
  return requests.get(path);
}

const loads = new WeakMap();
async function load(target, work, renderDone) {
  const token = Symbol();
  loads.set(target, token);
  target.setAttribute("aria-busy", "true");
  target.innerHTML = '<p class="status" role="status">Carregando…</p>';
  try {
    const html = await work();
    if (loads.get(target) === token) {
      target.innerHTML = html;
      renderDone?.();
    }
  } catch (error) {
    if (loads.get(target) === token) {
      target.innerHTML = `<p class="error" role="alert">${escape(error.message)}</p><button type="button">Tentar novamente</button>`;
      target.querySelector("button").onclick = () => load(target, work, renderDone);
    }
  } finally {
    if (loads.get(target) === token) target.removeAttribute("aria-busy");
  }
}

function table(headers, rows, sortable = false) {
  if (!rows.length) return empty();
  return `<div class="table-wrap" tabindex="0" role="region" aria-label="Tabela de resultados"><table><thead><tr>${headers.map((h,i) =>
    `<th scope="col">${sortable ? `<button type="button" data-sort="${i}" title="Ordenar por ${escape(h)}">${escape(h)}</button>` : escape(h)}</th>`
  ).join("")}</tr></thead><tbody>${rows.map(row => `<tr>${row.map(cell => {
    const value = Array.isArray(cell) ? cell : [cell, cell];
    return `<td data-value="${escape(value[0])}">${escape(value[1] ?? "—")}</td>`;
  }).join("")}</tr>`).join("")}</tbody></table></div>`;
}

function bars(rows, title, scaleMax, scaleMin = 0) {
  const available = rows.filter(row => Number.isFinite(row.value));
  if (!available.length) return empty("Nenhum valor disponível para o gráfico.");
  const max = scaleMax ?? Math.max(...available.map(row => row.value), 1e-9);
  return `<ul class="bar-chart" aria-label="${escape(title)}">${available.map(row => `<li class="${row.approx ? "approx" : ""}">
    <span>${escape(row.label)}</span><span class="bar-track" aria-hidden="true"><span style="--width:${Math.max(0, (row.value - scaleMin) / (max - scaleMin) * 100).toFixed(2)}%"></span></span><strong>${escape(row.display)}</strong></li>`).join("")}</ul>`;
}

function card(title, value, description) {
  return `<article class="card"><span>${escape(title)}</span><strong>${escape(value)}</strong><p>${escape(description)}</p></article>`;
}

let mode = "publico";
const pages = {
  inicio: home, mercado: market, preferencias: preferences, comportamento: behavior,
  oportunidades: opportunities, amazon: amazonPage, dados: () => dataTab("fontes"),
};
const loaded = new Set();

function navigate() {
  const hash = location.hash.slice(1);
  if (hash === "conteudo") return;
  const page = hash === "preferencias-kowalska" ? "preferencias" :
    (hash === "avaliacoes" || hash === "comportamento-fcq") && mode === "local" ? "comportamento" :
    Object.hasOwn(pages, hash) && (!["oportunidades", "amazon"].includes(hash) || mode === "local") ? hash : "inicio";
  document.querySelectorAll(".page").forEach(section => { section.hidden = section.id !== page; });
  document.querySelectorAll("#navegacao a").forEach(link => {
    if (link.hash === "#" + page) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  if (page === "preferencias") {
    preferences(mode === "local" && hash === "preferencias-kowalska" ? "kowalska" : "freire");
  } else if (page === "comportamento") {
    behavior(mode === "local" && hash === "comportamento-fcq" ? "fcq" : "freire");
  } else if (!loaded.has(page)) { loaded.add(page); pages[page](); }
  if (hash === "avaliacoes" && mode === "local") $("avaliacoes").open = true;
  $("conteudo").focus({preventScroll: true});
  window.scrollTo(0, 0);
}

const publicMarket = () => cached("/pof/publico");
const legacyFreire = () => cached("/preferencias");
const byValue = (...fields) => (a, b) => {
  const value = row => fields.map(field => row[field]).find(Number.isFinite) ?? -Infinity;
  return value(b) - value(a);
};

function home() {
  const target = $("visao");
  if (mode === "local") {
    if (!document.querySelector('[data-source="amazon"]')) {
      document.querySelector(".source-cards").insertAdjacentHTML("beforeend",
        '<article class="card source-card" data-source="amazon"><h3>Amazon Reviews 2023</h3>' +
        '<p>Recorte histórico de anúncios, relatos de consumo e percepções classificadas da categoria Grocery &amp; Gourmet Food.</p>' +
        '<a href="https://amazon-reviews-2023.github.io/">Consultar fonte original</a> · ' +
        '<a href="#amazon">Explorar a fonte local</a></article>');
    }
    const inventario = $("fcq-inventario-inicio");
    cached("/fcq/resumo").then(({inventario: acervo, qualidade}) => {
      const bruta = qualidade.find(item => item.origem === "bruta");
      const medias = qualidade.find(item => item.origem === "medias");
      inventario.textContent = `${n(bruta.n_registros)} participantes na planilha bruta, ${n(bruta.n_registros)} registros brutos e ${n(medias.n_registros)} linhas de escores na planilha de médias. ${n(acervo.tabelas)} tabelas, ${n(acervo.visoes)} visões e ${n(acervo.campos_documentados)} campos documentados.`;
    }).catch(() => { inventario.textContent = "Inventário local indisponível no momento."; });
    load(target, async () => {
      const result = await api("/frente-c/visao-geral");
      const first = ["contexto_economico", "sabores", "consumo_declarado"];
      const sections = first.flatMap(tema => result.secoes.filter(section => section.tema === tema));
      sections.push(...result.secoes.filter(section => !first.includes(section.tema)));
      return sections.map(section => {
        const source = result.fontes.find(f => f.id === section.fonte);
        const isKowalska = section.fonte === "kowalska";
        const values = section.cartoes.map(c => {
          let value = c.unidade.startsWith("R$") ? rs(c.resultado) : c.unidade.startsWith("fração") ?
            pct(c.resultado) : c.unidade === "%" ? pct(c.resultado == null ? null : c.resultado / 100) :
            `${n(c.resultado)} ${c.unidade}`;
          if (c.estado_resultado === "aproximado") value = "≈ " + value;
          return card(c.titulo, value, isKowalska ? c.metodologia :
            (c.unidade === "R$/UC/mês" ? "Reais por UC/mês. " : "") + c.limitacao);
        });
        const links = {contexto_economico:"mercado", sabores:"preferencias", ingredientes_funcionais:"preferencias",
          motivacoes:"comportamento", barreiras:"comportamento", percepcoes:"comportamento",
          consumo_declarado:"preferencias-kowalska"};
        const limite = isKowalska ? values.length : 2;
        const destaque = values.slice(0, limite);
        const extras = values.slice(limite);
        const base = section.cartoes[0]?.denominador;
        const contexto = isKowalska && base ?
          `<p class="note">Respostas declaradas no questionário com ${escape(n(base.valor))} participantes da amostra polonesa.</p>` : "";
        return surface(section.titulo, values.length ?
          `${contexto}<div class="metrics">${destaque.join("")}</div>
          ${extras.length ? disclosure("Mais resultados", `<div class="metrics">${extras.join("")}</div>`) : ""}<p class="muted">Fonte: ${escape(source.nome)} · ${escape(source.periodo_referencia)}</p>
          <a href="#${links[section.tema]}">Ver análise completa</a>` :
          empty(section.estado === "indisponivel" ? "Fonte indisponível neste momento." : noData),
          section.tema === "contexto_economico" ? "Estimativas pontuais com precisão ainda não determinada." : "");
      }).join("");
    });
    return;
  }
  const targets = [
    ["Aquisição no Brasil", async () => {
      const data = await publicMarket();
      const campo = "despesa_media_mensal_por_uc_rs_aproximada";
      const rows = data.categorias.slice().sort(byValue(campo)).slice(0, 3);
      return `<div class="metrics">${rows.map(row => card(row.categoria, "≈ " + rs(row[campo]), "Por UC/mês · POF/IBGE")).join("")}</div>
        <p class="note">Valores arredondados da publicação nacional. A precisão estatística ainda não foi determinada.</p>`;
    }],
    ["Sabores e ingredientes", async () => {
      const {tabelas} = await legacyFreire();
      const rows = [tabelas.preferencias_sabores, tabelas.ingredientes_funcionais_preferidos].flatMap(items =>
        items.filter(row => row.frequencia_absoluta != null).slice().sort(byValue("frequencia_absoluta")).slice(0, 2));
      return `<div class="metrics">${rows.map(row => card(row.variavel, n(row.frequencia_absoluta) + " " + row.unidade, "Freire et al. · resultados agregados")).join("")}</div>
        <p class="note">As contagens não são percentuais de participantes e descrevem o estudo sobre iogurte funcional.</p>`;
    }],
  ];
  mountSections(target, targets);
}

function mountSections(target, sections) {
  loads.delete(target);
  target.removeAttribute("aria-busy");
  target.innerHTML = sections.map(([title], index) => surface(title, `<div data-section="${index}" aria-live="polite"></div>`)).join("");
  sections.forEach(([, render], index) => load(target.querySelector(`[data-section="${index}"]`), render));
}

const marketForm = $("filtros");
const state = { options: null, selection: new URLSearchParams(), offsets: {conservador: 0, incerto: 0} };
const PAGE_SIZE = 20;

function optionList(element, options) {
  const selected = element.value;
  element.replaceChildren(new Option("Todos", ""), ...options.map(([value, label]) => new Option(label, value)));
  if (options.some(([value]) => value === selected)) element.value = selected;
}

function regions() {
  if (!state.options) return;
  const selected = marketForm.elements.regiao.value;
  const list = selected ? state.options.regioes[selected] : Object.assign({}, ...Object.values(state.options.regioes));
  optionList(marketForm.elements.uf, Object.entries(list));
}

function market() {
  if (mode === "publico") {
    load($("mercado-publico"), async () => {
      const data = await publicMarket();
      const rows = data.categorias.slice().sort(byValue("despesa_media_mensal_por_uc_rs_aproximada"));
      return surface("Valores de aquisição por categoria", bars(rows.map(row => ({
        label: row.categoria, value: row.despesa_media_mensal_por_uc_rs_aproximada,
        display: "≈ " + rs(row.despesa_media_mensal_por_uc_rs_aproximada),
      })), "Valor médio aproximado mensal por UC") + table(["Categoria", "Valor médio mensal por UC",
        "Registros amostrais aproximados"], rows.map(row => [row.categoria,
        [row.despesa_media_mensal_por_uc_rs_aproximada, "≈ " + rs(row.despesa_media_mensal_por_uc_rs_aproximada)],
        [row.registros_amostrais_aproximados, "≈ " + n(row.registros_amostrais_aproximados)]]), true),
      "Brasil · publicação fixa e arredondada. Estimativas pontuais com precisão não determinada.");
    });
    return;
  }
  load($("opcoes-estado"), async () => {
    const data = await api("/pof/opcoes");
    state.options = data;
    const inputs = marketForm.elements;
    optionList(inputs.categoria, data.categorias.map(name => [name, name]));
    optionList(inputs.regiao, Object.keys(data.regioes).map(name => [name, name]));
    optionList(inputs.situacao, Object.entries(data.situacoes));
    optionList(inputs.faixa, data.faixas.map(row => [row.codigo, row.descricao]));
    optionList(inputs.forma, data.formas.map(row => [String(row.codigo), row.descricao]));
    optionList(inputs.modulo, Object.entries(data.modulos));
    regions();
    return "";
  });
  refreshMarket();
}

function params(extra = {}) {
  const result = new URLSearchParams(state.selection);
  Object.entries(extra).forEach(([key, value]) => result.set(key, value));
  return result.toString();
}
const analytica = (route, extra) => api("/pof/analitica/" + route + "?" + params(extra));

function refreshMarket() {
  publishFilters();
  load($("resumo-mercado"), async () => {
    const {dados: [row]} = await analytica("resumo-economico");
    const note = !row.registros_amostrais ? empty(row.ucs_amostrais_dominio ? noData : "Nenhuma UC pertence ao domínio selecionado.") : "";
    return surface("Resumo econômico", note + `<div class="metrics">${[
      card("Valor médio de aquisição", rs(row.valor_medio_mensal_aquisicao_por_uc_rs), "Por UC/mês · todas as formas selecionadas"),
      card("Desembolso monetário", rs(row.desembolso_medio_mensal_por_uc_rs), "Por UC/mês · formas monetárias"),
      card("Valor mensal expandido", rs(row.valor_mensal_expandido_rs), "Estimativa para todo o domínio"),
      card("Ocorrência ponderada", pct(row.proporcao_ponderada_ucs_com_registro), `${n(row.ucs_distintas_com_registro)} UCs amostrais com registro`),
    ].join("")}</div><p class="muted">Denominador: ${n(row.ucs_amostrais_dominio)} UCs na amostra, inclusive sem registro. Soma dos pesos: ${n(row.ucs_ponderadas_dominio)}.</p>`,
    "POF/IBGE · estimativas pontuais, precisão não determinada. Aquisição não mede ingestão, preferência ou faturamento.");
  });
  compare();
  load($("perfil-mercado"), async () => {
    const data = await analytica("perfil-socioeconomico");
    return table(
      ["Grupo","UCs","Moradores vinculados","Moradores por UC vinculada","UCs com idades completas","UCs com menores entre idades completas"],
      data.composicao_amostral.map(r => [r.grupo === "dominio" ? "Domínio" : "Com registro",
        [r.ucs, n(r.ucs)], [r.moradores_vinculados, n(r.moradores_vinculados)],
        [r.media_amostral_moradores_por_uc_vinculada, n(r.media_amostral_moradores_por_uc_vinculada)],
        [r.ucs_com_idades_completas, n(r.ucs_com_idades_completas)],
        [r.proporcao_amostral_ucs_com_menores_entre_idades_completas, pct(r.proporcao_amostral_ucs_com_menores_entre_idades_completas)]]
      ), true) + `<p class="muted supplemental">${escape(data.interpretacao)}</p>`;
  });
  for (const kind of ["conservador", "incerto"]) {
    state.offsets[kind] = 0;
    if ($("detalhe-" + kind).open) records(kind);
  }
}

function publishFilters() {
  const labels = [...state.selection].map(([key,value]) => {
    const field = marketForm.elements[key];
    const name = field.closest("label").firstChild.textContent.trim();
    return `${name}: ${field.selectedOptions?.[0]?.text || value}`;
  });
  $("filtros-ativos").textContent = labels.length ? "Filtros ativos: " + labels.join(" · ") : "Sem filtros · domínio Brasil.";
}

const measures = {
  valor_medio_mensal_aquisicao_por_uc_rs: rs, desembolso_medio_mensal_por_uc_rs: rs,
  valor_mensal_expandido_rs: rs, proporcao_ponderada_ucs_com_registro: pct, registros_amostrais: n,
};
function compare() {
  const dimension = $("dimensao-mercado").value;
  const measure = $("medida-mercado").value;
  const route = ["categorias", "monetariedade", "produtos"].includes(dimension) ? dimension :
    ["regiao", "uf", "situacao"].includes(dimension) ? "geografia" :
    ["forma", "modulo", "contexto"].includes(dimension) ? "contexto" : "ocorrencia";
  const extra = route === dimension ? {} : {dimensao: dimension};
  const format = measures[measure];
  load($("comparacao"), async () => {
    const {dados} = await analytica(route, extra);
    if (!dados.length) return empty();
    const rows = dados.slice().sort(byValue(measure));
    const label = row => dimension === "produtos" ? row.rotulo + " · " + row.grupo : row.rotulo;
    const chart = bars(rows.slice(0, 10).map(row => ({
      label: label(row), value: row[measure], display: format(row[measure]),
    })), $("medida-mercado").selectedOptions[0].text);
    const isCategory = dimension === "categorias";
    return chart + (rows.length > 10 ? empty("O gráfico apresenta até dez grupos. A tabela contém todos.") : "") +
      disclosure("Tabela completa da comparação", table(["Grupo", "Valor por UC/mês", "Desembolso por UC/mês", "Valor expandido/mês", "Ocorrência ponderada",
        "Registros", "UCs com registro", "UCs no domínio", ...(isCategory ? ["Participação no recorte"] : [])],
      rows.map(row => [label(row), [row.valor_medio_mensal_aquisicao_por_uc_rs, rs(row.valor_medio_mensal_aquisicao_por_uc_rs)],
        [row.desembolso_medio_mensal_por_uc_rs, rs(row.desembolso_medio_mensal_por_uc_rs)],
        [row.valor_mensal_expandido_rs, rs(row.valor_mensal_expandido_rs)],
        [row.proporcao_ponderada_ucs_com_registro, pct(row.proporcao_ponderada_ucs_com_registro)],
        [row.registros_amostrais, n(row.registros_amostrais)], [row.ucs_distintas_com_registro, n(row.ucs_distintas_com_registro)],
        [row.ucs_amostrais_dominio, n(row.ucs_amostrais_dominio)],
        ...(isCategory ? [[row.participacao_categoria_no_valor, pct(row.participacao_categoria_no_valor)]] : [])]), true));
  });
}

function records(kind) {
  const offset = state.offsets[kind];
  const incerto = kind === "incerto";
  const request = new URLSearchParams(state.selection);
  const unsupported = ["contexto", "codigo_produto", ...(incerto ? ["categoria"] : [])].filter(key => request.has(key));
  unsupported.forEach(key => request.delete(key));
  request.set("limite", PAGE_SIZE);
  request.set("offset", offset);
  const target = $("registros-" + kind);
  load(target, async () => {
    const {dados, total} = await api(`/pof/${incerto ? "classificacao-incerta" : "aquisicoes"}?${request}`);
    const note = unsupported.length ? `<p class="note">Filtros de ${escape(unsupported.map(readable).join(", "))} se aplicam aos gráficos do recorte conservador e foram omitidos deste detalhe.</p>` : "";
    return note + table(["Código","Produto","UF","Forma","Contexto","Valor informado","Valor deflacionado"],
      dados.map(row => [row.v9001, row.produto, row.uf, row.forma, row.contexto, rs(row.valor_corrente), rs(row.valor_deflacionado)]), true) +
      `<div class="pager"><button type="button" data-registros="${kind}" data-offset="${offset - PAGE_SIZE}" ${offset === 0 ? "disabled" : ""}>Anterior</button>
      <span>${total ? `${n(offset + 1)}–${n(offset + dados.length)} de ${n(total)}` : "0 registros"}</span>
      <button type="button" data-registros="${kind}" data-offset="${offset + PAGE_SIZE}" ${offset + PAGE_SIZE >= total ? "disabled" : ""}>Próxima</button></div>`;
  });
}

const validationClass = value => normalize(value).split(" ")[0];
const badge = value => `<span class="tag ${escape(validationClass(value))}">${escape(value)}</span>`;
const freireTables = {
  sabores:"preferencias_sabores", "ingredientes-funcionais":"ingredientes_funcionais_preferidos",
  motivacoes:"motivacoes_consumo", barreiras:"barreiras_consumo", habitos:"habitos_consumo",
  "perfil-demografico":"perfil_demografico", "classes-tematicas":"classes_tematicas",
  limitacoes:"limitacoes_estudos", qualitativas:"evidencias_qualitativas",
};

async function evidenceList(path) {
  if (mode === "local") {
    const response = await cached("/freire/" + path);
    return response.evidencias;
  }
  const {tabelas} = await legacyFreire();
  const rows = tabelas[freireTables[path.split("?")[0]]] ?? [];
  return rows.map(row => ({
    ...row, valor_exato: row.frequencia_absoluta, valor_aproximado: row.frequencia_aproximada,
    percentual_publicado: row.percentual, unidade_original: row.unidade, margem_editorial: row.incerteza_aproximada,
    estado_validacao: row.status_validacao, resultado: row.descricao,
    origem: {pagina:row.pagina, referencia_artigo:row.tabela_figura, metodo_extracao:row.metodo_extracao},
  }));
}

function valueLabel(row, kind = "contagem") {
  if (kind === "percentual") return row.percentual_publicado == null ? "Indisponível" : n(row.percentual_publicado) + "%";
  if (row.valor_exato != null) return n(row.valor_exato);
  return row.valor_aproximado == null ? "Indisponível" : "≈ " + n(row.valor_aproximado);
}

function evidence(row) {
  const source = row.origem ?? {};
  const content = fields([
    ["Estado", row.estado_validacao], ["Frequência", valueLabel(row)], ["Unidade", row.unidade_original],
    ["Percentual publicado", row.percentual_publicado == null ? null : n(row.percentual_publicado) + "%"],
    ["Denominador", row.denominador], ["Origem", source.referencia_artigo],
    ["Página", source.pagina], ["Método", source.metodo_extracao],
    ...(row.margem_editorial == null ? [] : [["Margem editorial", "±" + n(row.margem_editorial) + " (leitura da figura)"]]),
    ...(row.aplicacao_frente_c ? [["Aplicação na Frente C", row.aplicacao_frente_c]] : []),
    ...(row.limitacoes?.length ? [["Limitações", row.limitacoes.join(" ")]] : []),
    ...(row.observacoes ? [["Observações", row.observacoes]] : []),
    ...(row.classe?.termos_associados ? [["Termos associados", row.classe.termos_associados]] : []),
  ]);
  return `<details class="evidence"><summary>${escape(row.variavel)} · ${badge(row.estado_validacao)}</summary>
    ${row.resultado ? `<p>${escape(row.resultado)}</p>` : ""}${content}</details>`;
}
function evidenceSet(rows) {
  return rows.length ? rows.map(evidence).join("") : empty();
}
function evidenceChart(rows, title, kind = "contagem", showTable = true) {
  const value = row => kind === "percentual" ? row.percentual_publicado : row.valor_exato ?? row.valor_aproximado;
  const chartRows = rows.filter(r => r.estado_validacao !== "Conflitante").map(row => ({
    label: row.variavel, value: value(row), display: valueLabel(row, kind),
    approx: kind === "contagem" && row.valor_exato == null && row.valor_aproximado != null,
  }));
  return bars(chartRows, title) + (showTable ? disclosure("Tabela com unidades e validação", table(["Resultado", "Medida", "Unidade", "Validação"], rows.map(row => [
    row.variavel, [value(row), valueLabel(row, kind)], row.unidade_original, row.estado_validacao,
  ]), true)) : "") + evidenceSet(rows);
}
const article = '<a href="https://doi.org/10.1016/j.foodres.2025.117874">Consultar o artigo de Freire et al.</a>';

let preferenceSource;
function preferences(source) {
  if (source === preferenceSource) return;
  preferenceSource = source;
  $("preferencias-fontes").querySelectorAll("button").forEach(button =>
    button.setAttribute("aria-pressed", button.dataset.fonte === source));
  const target = $("preferencias-corpo");
  if (source === "kowalska") {
    kowalskaPreferences(target);
    return;
  }
  mountSections(target, [
    ["Sabores mais mencionados", async () => {
      const rows = await evidenceList("sabores?ordem=frequencia_desc");
      return '<p class="note">Contagens absolutas de menções nos sabores publicados. Denominador indisponível.</p>' +
        evidenceChart(rows.slice().sort(byValue("valor_exato")), "Menções de sabores") + article;
    }],
    ["Ingredientes funcionais", async () =>
      '<p class="note">As barras marcadas com ≈ são aproximações. Menções não demonstram benefício clínico.</p>' +
      evidenceChart(await evidenceList("ingredientes-funcionais"), "Menções de ingredientes funcionais")],
    ["Características sensoriais", async () => {
      const rows = mode === "local" ?
        await evidenceList("evidencias?dimensao=caracteristicas_sensoriais") :
        [...await evidenceList("classes-tematicas"), ...await evidenceList("barreiras")];
      return '<p class="note">Sabor e consistência aparecem em tipos distintos de evidência. Consulte as fichas para interpretar cada medida.</p>' +
        evidenceSet(rows.filter(row => /sabor|consistência/i.test(row.variavel)));
    }],
  ]);
}

const kowTopics = [
  ["Consumo e escolha", [
    ["frequencia-consumo", "Frequência de consumo"], ["perfil-demografico", "Perfil dos consumidores"],
    ["barreiras", "Barreiras ao consumo"], ["criterios-escolha", "Critérios de escolha"],
    ["motivacoes", "Motivações de consumo"], ["tipos-iogurte", "Tipos de iogurte"],
    ["preferencias-textura", "Preferências de textura"], ["formas-consumo", "Formas de consumo"],
    ["fontes-informacao", "Fontes de informação"],
  ]],
  ["Qualidade e inovação", [
    ["qualidade-percebida", "Qualidade percebida"], ["interesse-inovacao", "Interesse em inovação"],
    ["ingredientes-desejados", "Ingredientes desejados"],
  ]],
  ["Protótipo e análise", [
    ["avaliacao-sensorial", "Avaliação sensorial"], ["ensaios-fisico-quimicos", "Ensaios físico-químicos"],
    ["testes-associacao", "Testes de associação"],
  ]],
];
const kowStates = {conferido: "Conferidos", aproximado: "Aproximados", conflitante: "Conflitantes"};
const kowDims = {sexo: "Sexo", idade: "Faixa etária", residencia: "Residência", ocupacao: "Ocupação"};
const kowNumber = new Intl.NumberFormat("pt-BR", {maximumFractionDigits: 6});
const kn = value => value == null ? "—" : kowNumber.format(value);

function kowReference(data) {
  const {fonte, componentes, limitacoes} = data;
  const survey = componentes.find(row => row.id === "questionario");
  const panel = componentes.find(row => row.id === "sensorial");
  return `<p>Amostra polonesa · <strong>${n(survey.n)} consumidores</strong> no questionário e
    <strong>${n(panel.n)} avaliadores</strong> no painel sensorial.</p>` +
    disclosure("Método, referência e licença", `
      <p>${escape(fonte.referencia)}</p>
      <p><a href="https://doi.org/${encodeURI(fonte.id)}">DOI ${escape(fonte.id)}</a>
      · <a href="${escape(fonte.url_licenca)}">${escape(fonte.licenca)}</a></p>
      ${fields(componentes.map(row => [row.nome_pt, row.descricao]))}
      <ul>${limitacoes.map(text => `<li>${escape(text)}</li>`).join("")}</ul>`);
}

function kowalskaPreferences(target) {
  target.innerHTML = `<div id="kow-referencia" aria-live="polite"></div>
    <section class="surface">
      <h2>Explorar resultados</h2>
      <form id="kow-filtros" aria-label="Filtros de Kowalska">
        <div class="filter-grid">
          <label>Tema<select name="tema">${kowTopics.map(([group, topics]) =>
            `<optgroup label="${escape(group)}">${topics.map(([id, title]) =>
              `<option value="${id}">${escape(title)}</option>`).join("")}</optgroup>`).join("")}</select></label>
          <label>Validação<select name="estado">${Object.entries(kowStates).map(([value, label]) =>
            `<option value="${value}">${label}</option>`).join("")}</select></label>
        </div>
        <div class="filter-grid supplemental" id="kow-recortes" hidden></div>
      </form>
      <div class="supplemental" id="kow-resultados" aria-live="polite"></div>
    </section>`;
  const form = $("kow-filtros");
  const recortes = $("kow-recortes");
  const resultados = $("kow-resultados");
  load($("kow-referencia"), async () => kowReference(await api("/kowalska/resumo")));
  let resposta;
  let filtros = {};
  form.addEventListener("submit", event => event.preventDefault());
  form.addEventListener("change", ({target: control}) => {
    if (control.name === "tema" || control.name === "estado") {
      filtros = {};
      consultar();
    } else {
      if (control.name === "variavel") filtros = {};
      filtros[control.name] = control.value;
      renderizar(control.name);
    }
  });

  function consultar() {
    const rota = form.elements.tema.value;
    const estado = form.elements.estado.value;
    const query = new URLSearchParams({estado_validacao: estado, limite: "100"});
    recortes.replaceChildren();
    recortes.hidden = true;
    let dados;
    load(resultados, async () => {
      dados = await api(`/kowalska/${rota}?${query}`);
      return "";
    }, () => {
      resposta = dados;
      renderizar();
    });
  }

  function renderizar(foco) {
    const rows = resposta.dados;
    const rota = form.elements.tema.value;
    const estado = form.elements.estado.value;
    const selecionados = kowFilter(rows, filtros, recortes);
    if (foco) form.elements[foco]?.focus();
    resultados.innerHTML = kowRender(rota, estado, selecionados, resposta.conceitos);
  }

  consultar();
}

// Cada seletor deriva das categorias e dos estratos efetivamente devolvidos pela API.
function kowFilter(rows, filtros, root) {
  const controls = [];
  const select = (name, label, items, unique = false) => {
    const options = new Map(items.filter(Boolean).map(item => [item.id, item.nome_pt]));
    if (options.size < (unique ? 1 : 2)) {
      delete filtros[name];
      return;
    }
    if (!options.has(filtros[name])) delete filtros[name];
    const wrapper = document.createElement("label");
    wrapper.textContent = label;
    const campo = document.createElement("select");
    campo.name = name;
    campo.add(new Option("Todos", ""));
    for (const [id, title] of options) campo.add(new Option(title, id));
    campo.value = filtros[name] || "";
    wrapper.append(campo);
    controls.push(wrapper);
  };
  select("variavel", "Variável", rows.map(row => row.variavel));
  const byVariable = rows.filter(row => !filtros.variavel || row.variavel?.id === filtros.variavel);
  select("categoria", "Categoria", byVariable.map(row => row.categoria ??
    row.base?.estratos.find(item => item.variavel_id === "produto")));
  select("cruzamento", "Cruzamento publicado", byVariable.map(row => row.estratificacao));
  const strata = byVariable.flatMap(row => row.base?.estratos.filter(item => kowDims[item.variavel_id]) ?? []);
  if (strata.length) select("estrato", kowDims[strata[0].variavel_id], strata, true);
  else delete filtros.estrato;
  root.replaceChildren(...controls);
  root.hidden = !controls.length;
  return byVariable.filter(row =>
    (!filtros.categoria || row.categoria?.id === filtros.categoria ||
      row.base?.estratos.some(item => item.variavel_id === "produto" && item.id === filtros.categoria)) &&
    (!filtros.cruzamento || row.estratificacao?.id === filtros.cruzamento) &&
    (!filtros.estrato || row.base?.estratos.some(item => item.id === filtros.estrato)));
}

const kowOrigin = origem => [
  origem.tabela ? `Tabela ${origem.tabela}` : origem.figura ? `Figura ${origem.figura}${origem.painel ?? ""}` : "Texto",
  `p. ${origem.pagina_impressa}`,
].join(" · ");
const kowLabel = row => row.categoria?.nome_pt ?? row.variavel?.nome_pt ?? "Índice sensorial";
const kowStratum = row => row.base.estratos.map(item => item.nome_pt).join(" · ") ||
  (row.base.componente_id === "questionario" && row.base.n != null ? "Total" : "—");
const kowBase = row => {
  const {n: size, tipo_denominador: unit} = row.base;
  return size == null ? "Indisponível" : `${kn(size)} ${unit}`;
};
const kowPercent = value => value == null ? "—" : `${kn(value)}%`;

function kowTable(rota, rows) {
  if (rota === "testes-associacao") {
    const p = (value, limit) => limit == null ? kn(value) : `< ${kn(limit)}`;
    return table(["Variável", "Cruzamento", "Coeficiente", "χ²", "gl", "p", "p Monte Carlo", "N", "Origem"], rows.map(row => [
      row.variavel.nome_pt, row.estratificacao.nome_pt, `${row.tipo_coeficiente} · ${kn(row.coeficiente)}`,
      kn(row.chi2), kn(row.gl), p(row.p, row.p_limite), p(row.p_mc, row.p_mc_limite),
      kn(row.n), kowOrigin(row.origem),
    ]), true);
  }
  if (rota === "avaliacao-sensorial") {
    return table(["Atributo", "Nota publicada (pontos)", "Peso", "Índice recalculado", "Base", "Origem"], rows.map(row => [
      kowLabel(row), kn(row.media ?? row.valor), kn(row.peso), kn(row.valor_recalculado),
      kowBase(row), kowOrigin(row.origem),
    ]), true);
  }
  if (rota === "ensaios-fisico-quimicos") {
    return table(["Propriedade", "Produto ou condição", "Valor", "Desvio-padrão", "Unidade", "Base", "Origem"], rows.map(row => [
      kowLabel(row), kowStratum(row), kn(row.media ?? row.valor), kn(row.desvio_padrao),
      row.variavel.unidade, kowBase(row), kowOrigin(row.origem),
    ]), true);
  }
  const measures = [
    ["contagem", rota === "qualidade-percebida" ? "Marcações" : "Contagem publicada", kn],
    ["pct_participantes", "% de participantes", kowPercent],
    ["pct_marcacoes", "% de marcações", kowPercent],
    ["pct_base_nao_explicitada", "% publicado · base indisponível", kowPercent],
  ].filter(([key]) => rows.some(row => row[key] != null));
  const cruzamento = rows.some(row => row.base.estratos.length);
  return table(["Categoria", ...(cruzamento ? ["Estrato"] : []), ...measures.map(([, label]) => label),
    "Base de participantes", ...(rota === "qualidade-percebida" ? ["Base de marcações"] : []), "Origem"], rows.map(row => [
    kowLabel(row), ...(cruzamento ? [kowStratum(row)] : []),
    ...measures.map(([key,, format]) => [row[key], format(row[key])]), kowBase(row),
    ...(rota === "qualidade-percebida" ? [kn(row.base.n_marcacoes)] : []), kowOrigin(row.origem),
  ]), true);
}

function kowChart(rota, estado, rows) {
  if (estado === "conflitante" || ["testes-associacao", "ensaios-fisico-quimicos"].includes(rota)) return "";
  const eligible = rows.filter(row => row.base.estratos.length === 0);
  const available = eligible.length ? eligible : rows;
  const first = available[0];
  if (!first) return "";
  const sensor = rota === "avaliacao-sensorial";
  const [key, label] = sensor ? ["media", "Notas do painel · escala de 1 a 5"] :
    first.pct_participantes != null ? ["pct_participantes", "Percentual de participantes"] :
    first.pct_base_nao_explicitada != null ? ["pct_base_nao_explicitada", "Percentual publicado · base indisponível"] :
    ["contagem", "Contagem publicada"];
  const comparable = available.filter(row => (sensor || row.base.id === first.base.id) && Number.isFinite(row[key]));
  if (comparable.length < 2 || (eligible.length === 0 && available.length !== comparable.length)) return "";
  const unit = key.startsWith("pct_") ? "%" : sensor ? " pontos" : "";
  const heading = `${label}${first.base.estratos.length ? " · " + kowStratum(first) : ""}`;
  return `<h3>${escape(heading)}</h3><p class="note">Base: ${escape(kowBase(first))}
    · ${escape(kowOrigin(first.origem))}</p>` + bars(comparable.map(row => ({
    label: kowLabel(row), value: row[key], display: `${kn(row[key])}${unit}`, approx: estado === "aproximado",
  })), heading, unit === "%" ? 100 : sensor ? 5 : undefined);
}

function kowRender(rota, estado, rows, conceitos = {}) {
  const notes = [...new Map(rows.flatMap(row => row.ressalvas.map(note => [note.id, note]))).values()];
  const contexto = rota === "interesse-inovacao" ? `<ul>${Object.values(conceitos).map(text =>
    `<li>${escape(text)}</li>`).join("")}</ul>` : "";
  if (!rows.length) {
    const orientacao = {
      "interesse-inovacao": "Selecione Conflitantes para consultar o percentual e as diferenças de descrição no artigo.",
      "ingredientes-desejados": "Selecione Aproximados para consultar os percentuais da Figura 3. O artigo não informa o denominador.",
    };
    return contexto + empty((estado === "conferido" && orientacao[rota]) || noData);
  }
  const chart = kowChart(rota, estado, rows);
  const details = kowTable(rota, rows);
  return contexto + chart + (chart ? disclosure("Tabela de resultados", details) : details) +
    (notes.length ? disclosure("Ressalvas e notas do artigo", `<ul>${notes.map(note =>
      `<li><strong>${escape(note.tema)}</strong> · ${escape(note.detalhe)} (${escape(kowOrigin(note.origem))})</li>`).join("")}</ul>`) : "");
}

function conflictTable(rows, heading, pages, labels) {
  const variables = [...new Set(rows.map(row => row.variavel))];
  return `<h3>${escape(heading)}</h3>` + table(["Característica", ...labels],
    variables.map(variable => [variable, ...pages.map((page) => {
      const row = rows.find(r => r.variavel === variable && r.origem.pagina === page);
      if (!row) return "Indisponível";
      const suffix = row.percentual_publicado == null ? "" : ` · ${n(row.percentual_publicado)}%`;
      return valueLabel(row) + suffix;
    })]));
}
function demographic(rows) {
  const groups = new Map();
  for (const row of rows) {
    if (!groups.has(row.categoria)) groups.set(row.categoria, []);
    groups.get(row.categoria).push(row);
  }
  return [...groups].map(([category, group]) => {
    if (category === "Escolaridade") return conflictTable(group, category, [9,10], ["Texto · p. 9", "Figura 6E · p. 10"]) + evidenceSet(group);
    return `<h3>${escape(category)}</h3>` + evidenceChart(group, "Participantes: " + category, "contagem", true);
  }).join("");
}

let behaviorSource;

function behavior(source) {
  if (source === behaviorSource) return;
  behaviorSource = source;
  $("comportamento-fontes").querySelectorAll("button").forEach(button =>
    button.setAttribute("aria-pressed", button.dataset.comportamentoFonte === source));
  $("avaliacoes").hidden = mode !== "local" || source === "fcq";
  if (source === "fcq") {
    fcqExplorer($("comportamento-corpo"));
    return;
  }
  mountSections($("comportamento-corpo"), [
    ["Motivações de consumo", async () => '<p class="note">Menções declaradas. O símbolo ≈ sinaliza valor aproximado.</p>' +
      evidenceChart((await evidenceList("motivacoes")).slice().sort(byValue("valor_exato","valor_aproximado")), "Menções de motivações")],
    ["Barreiras de consumo", async () => '<p class="note">Contagens aproximadas quando a fonte é uma figura. Resultados indisponíveis permanecem sem valor.</p>' +
      evidenceChart(await evidenceList("barreiras"), "Menções de barreiras")],
    ["Hábitos declarados", async () => {
      const rows = await evidenceList("habitos");
      return '<p class="note">As versões da frequência de iogurte divergem. Os valores foram mantidos tal como publicados.</p>' +
        conflictTable(rows, "Frequência de consumo", [2,9], ["Métodos · p. 2", "Resultados · p. 9 / Fig. 6F"]) + disclosure("Fichas das versões publicadas", evidenceSet(rows));
    }],
    ["Perfil dos participantes", async () => '<p class="note">A amostra por bola de neve descreve o grupo consultado. Os denominadores demográficos nem sempre foram publicados.</p>' +
      disclosure("Consultar perfil da amostra", demographic(await evidenceList("perfil-demografico")))],
    ["Classes temáticas", async () => '<p class="note">Percentuais do corpus textual classificado. Eles não representam proporções de consumidores nem segmentos de mercado.</p>' +
      disclosure("Consultar classes do corpus", evidenceChart(await evidenceList("classes-tematicas"), "Percentual do corpus textual", "percentual"))],
    ["Necessidades e percepções", async () => evidenceSet(mode === "local" ?
      await evidenceList("evidencias?dimensao=necessidades_e_percepcoes") : await evidenceList("qualitativas"))],
  ]);
}

const fcqAreas = {
  ranking: "Motivações de escolha · ranking",
  escores: "Distribuição dos escores por dimensão",
  perfil: "Perfil socioeconômico",
  questionario: "Questionário original",
  respostas: "Distribuição das respostas por item",
  estatisticas: "Estatísticas descritivas",
  cruzamentos: "Cruzamentos exploratórios",
  qualidade: "Qualidade dos dados",
  metodologia: "Metodologia, referência e licença",
};

const fcqEstratos = {
  sexo: "Sexo", faixa_etaria: "Faixa etária", estado_civil: "Estado civil",
  filhos: "Filhos", escolaridade: "Escolaridade", renda: "Renda familiar",
};

const fcqPath = (rota, params = {}) => {
  const query = new URLSearchParams(Object.entries(params).filter(([, valor]) => valor !== ""));
  return "/fcq/" + rota + (query.size ? "?" + query : "");
};

const fcqNumero = v => v == null ? "—" : n(v);
const fcqPercentual = v => v == null ? "—" : pct(v / 100);
const fcqCelula = (v, formatar = fcqNumero) => [v, formatar(v)];
const fcqGrupo = r => r.rotulo_pt ?? r.grupo ?? "Ausente";
const fcqMedida = r => r.item?.enunciado_pt ?
  `${r.item.coluna_original} · ${r.item.enunciado_pt} (vínculo aproximado)` :
  r.item?.coluna_original ? `${r.item.coluna_original} · vínculo indisponível` :
  r.dimensao ?? (r.medida === "idade" ? "Idade (anos)" : r.medida);

function fcqTabelaEstatisticas(rows, cruzamentos = false, rotuloGrupo = r => r.grupo ?? "Ausente") {
  return table(["Variável", ...(cruzamentos ? ["Estrato", "Grupo"] : []),
    "Base", "Válidas", "Inválidas", "Ausentes", "Média", "Mediana", "DP amostral"], rows.map(r => [
    fcqMedida(r), ...(cruzamentos ? [fcqEstratos[r.estrato], rotuloGrupo(r)] : []),
    ...[r.n_base, r.n_validos, r.n_invalidos, r.n_ausentes, r.media, r.mediana,
      r.desvio_padrao_amostral].map(v => fcqCelula(v)),
  ]), true);
}

function fcqPaginador(resultado) {
  if (resultado.total <= resultado.limite) return "";
  const inicio = resultado.offset;
  const fim = Math.min(inicio + resultado.limite, resultado.total);
  return `<div class="pager"><button type="button" data-fcq-offset="${Math.max(0, inicio - resultado.limite)}" ${inicio ? "" : "disabled"}>Anterior</button>
    <span>${n(inicio+1)}–${n(fim)} de ${n(resultado.total)}</span>
    <button type="button" data-fcq-offset="${fim}" ${fim >= resultado.total ? "disabled" : ""}>Próxima</button></div>`;
}

function fcqExplorer(target) {
  target.innerHTML = surface("FCQ Brazil", `
    <p class="note">Amostra de conveniência de Limeira (SP), sem representatividade nacional. O FCQ avalia motivações gerais de escolha alimentar. Esses resultados não medem demanda, compra efetiva ou preferências específicas por lácteos.</p>
    <form id="fcq-filtros" class="filter-grid" aria-label="Consultas FCQ Brazil">
      <label>Consultar<select name="tema">${Object.entries(fcqAreas).map(([key, label]) => `<option value="${key}">${escape(label)}</option>`).join("")}</select></label>
      <label hidden>Dimensão<select name="dimensao"></select></label>
      <label hidden>Item<select name="item"></select></label>
      <label hidden>Vínculo item–coluna<select name="estado_validacao"><option value="">Todos</option><option value="aproximado">Aproximado</option><option value="indisponivel">Indisponível</option></select></label>
      <label hidden>Medida<select name="escopo"><option value="item_bruto">Itens brutos</option><option value="escore_depositado">Escores marginais</option><option value="perfil_bruto">Idade observada</option></select></label>
      <label hidden>Estrato publicado<select name="estrato"><option value="">Todos separadamente</option>${Object.entries(fcqEstratos).map(([v, label]) => `<option value="${v}">${label}</option>`).join("")}</select></label>
      <label hidden>Grupo<select name="grupo"></select></label>
    </form>
    <div id="fcq-painel" class="supplemental" aria-live="polite"></div>`);
  const form = target.querySelector("form");
  const c = Object.fromEntries([...form.querySelectorAll("select")].map(select => [select.name, select]));
  const painel = target.querySelector("#fcq-painel");
  let offset = 0;
  let revisao = 0;

  const lista = async (rota, params) => api(fcqPath(rota, params));
  const catalogo = () => cached("/fcq/dicionario?limite=1");
  const dimensoes = async (estrutura) => (await cached(fcqPath("dimensoes", {estrutura}))).dados;

  const controlesVisiveis = () => {
    const tema = c.tema.value;
    const itens = tema === "respostas" || tema === "cruzamentos" ||
      (tema === "estatisticas" && c.escopo.value === "item_bruto");
    return {
      dimensao: tema === "escores" || tema === "questionario",
      item: itens,
      estado_validacao: tema === "questionario" || tema === "cruzamentos",
      escopo: tema === "estatisticas",
      estrato: tema === "cruzamentos" || tema === "perfil",
      grupo: tema === "cruzamentos" && !!c.estrato.value,
    };
  };

  async function preparar(tema, visiveis, atual) {
    const tarefas = [
      visiveis.dimensao ? dimensoes(tema === "questionario" ? "original" : "depositada") : [],
      visiveis.item ? catalogo() : null,
      visiveis.grupo || tema === "cruzamentos" ? cached("/fcq/perfil-socioeconomico") : null,
    ];
    const [dim, dic, perfil] = await Promise.all(tarefas);
    if (atual !== revisao) return null;
    if (visiveis.dimensao) {
      optionList(c.dimensao, dim.map(r => [r.id, r.nome_pt]));
      if (tema === "escores" && !c.dimensao.value) c.dimensao.value = dim[0]?.id ?? "";
    }
    if (visiveis.item) {
      optionList(c.item, dic.variaveis_logicas.filter(r => r.classe === "item_bruto").map(r => [r.id, r.nome_original]));
      if (tema === "respostas" && !c.item.value) c.item.value = c.item.options[1]?.value ?? "";
    }
    if (visiveis.grupo) {
      optionList(c.grupo, perfil.dados.filter(r => r.variavel_id === c.estrato.value)
        .map(r => [r.grupo ?? "ausente", r.rotulo_pt ?? r.grupo ?? "Ausente"]));
    }
    return {dim, perfil: perfil?.dados ?? []};
  }

  async function render(tema, visiveis, base, inicio) {
    const item = visiveis.item ? c.item.value : "";
    const dimensao = visiveis.dimensao ? c.dimensao.value : "";
    const estado = visiveis.estado_validacao ? c.estado_validacao.value : "";
    const estrato = visiveis.estrato ? c.estrato.value : "";
    const filtroGrupo = () => estrato && c.grupo.value ? {[estrato]: c.grupo.value} : {};
    switch (tema) {
      case "ranking": {
        const {dados} = await lista("ranking-dimensoes");
        return '<h3>Importância dos fatores · escala de 1 a 7</h3>' +
          bars(dados.map(r => ({label: r.dimensao, value: r.media, display: fcqNumero(r.media)})),
               "Médias dos escores depositados em escala de 1 a 7", 7, 1) +
          '<div class="fcq-legenda-escala" aria-hidden="true"><span>1</span><span>7</span></div>' +
          '<p class="note">Médias dos escores depositados. A base válida varia por dimensão e aparece na tabela.</p>' +
          disclosure("Bases e percentuais por dimensão", table(
            ["Dimensão", "Média", "Escores válidos", "Base total", "Ausentes", "% com escore ≥ 6"],
            dados.map(r => [r.dimensao, ...[r.media, r.n_validos, r.n_base, r.n_ausentes].map(v => fcqCelula(v)),
              fcqPercentual(r.pct_validos_6_ou_mais)]), true));
      }
      case "escores": {
        if (!dimensao) return empty();
        const [dist, resumo] = await Promise.all([
          lista("escores-depositados", {dimensao}), lista("estatisticas-descritivas", {escopo: "escore_depositado", dimensao}),
        ]);
        const nome = base.dim.find(r => r.id === dimensao)?.nome_pt;
        return '<p class="note">Escores marginais da planilha de médias. A base do percentual inclui os escores válidos da dimensão.</p>' +
          fcqTabelaEstatisticas(resumo.dados.map(r => ({...r, dimensao: nome}))) +
          disclosure("Frequências por valor de escore", table(["Escore", "Frequência", "% dos válidos"], dist.dados.map(r => [
            r.valor_original == null ? "Ausente" : fcqCelula(r.valor_original), fcqCelula(r.n), fcqPercentual(r.pct_validos),
          ]), true));
      }
      case "perfil": {
        const {dados} = await lista("perfil-socioeconomico");
        const rows = dados.filter(r => !estrato || r.variavel_id === estrato);
        return '<p class="note">Percentuais sobre a planilha bruta. Grupos pequenos e complementares são omitidos; o código do XLS é preservado.</p>' +
          table(["Variável", "Categoria", "Código", "N", "Base total", "% da base", "Validação"], rows.map(r => [
            fcqEstratos[r.variavel_id], fcqGrupo(r), r.grupo, fcqCelula(r.n), fcqCelula(r.n_base),
            fcqPercentual(r.pct_base), r.estado,
          ]), true);
      }
      case "questionario": {
        const [meta, resultado] = await Promise.all([
          cached("/fcq/questionario"), lista("itens", {dimensao, estado_validacao: estado}),
        ]);
        return '<p class="note">' + escape(meta.mapa.map(r => `${r.n} vínculos ${r.estado_validacao === "aproximado" ? "aproximados" : "indisponíveis"}`).join(" · ")) + '</p>' +
          table(["Ordem no PDF", "Item em português", "Original", "Coluna bruta", "Vínculo", "Página"],
            resultado.dados.map(r => [r.ordem_pdf, r.enunciado_pt, r.enunciado_original,
              r.coluna_original ?? "Indisponível", r.estado_validacao, r.pagina_pdf]), true) +
          disclosure("Escala do questionário", fields(Object.entries(meta.escala)));
      }
      case "respostas": {
        if (!item) return empty();
        const r = await lista("distribuicao-respostas", {item});
        const primeiro = r.dados[0];
        if (!primeiro) return empty();
        return `<h3>${escape(fcqMedida(primeiro))}</h3>
          <p class="note">Base total: ${n(primeiro.n_base)} · Válidas: ${n(primeiro.n_validos)} · Inválidas: ${n(primeiro.n_invalidos)} · Ausentes: ${n(primeiro.n_ausentes)}.</p>` +
          bars(r.dados.map(l => ({label: l.resposta, value: l.pct_validos, display: fcqPercentual(l.pct_validos)})),
               "Distribuição percentual das respostas válidas", 100) +
          disclosure("Frequências e percentuais válidos", table(["Escala", "Frequência", "% dos válidos"],
            r.dados.map(l => [l.resposta, fcqCelula(l.n), fcqPercentual(l.pct_validos)]), true));
      }
      case "estatisticas": {
        const r = await lista("estatisticas-descritivas", {escopo: c.escopo.value, item, limite: 20, offset: inicio});
        const dim = c.escopo.value === "escore_depositado" ? await dimensoes("depositada") : [];
        const rows = r.dados.map(l => ({...l, dimensao: dim.find(d => d.id === l.medida)?.nome_pt}));
        return `<p class="note">${escape(r.denominador)}</p>` + fcqTabelaEstatisticas(rows) + fcqPaginador(r);
      }
      case "cruzamentos": {
        const r = await lista("cruzamentos", {item, estado_validacao: estado, estrato, ...filtroGrupo(), limite: 20, offset: inicio});
        const rotuloGrupo = linha => {
          const perfil = base.perfil.find(p => p.variavel_id === linha.estrato && p.grupo === linha.grupo);
          return perfil?.rotulo_pt ? `${perfil.rotulo_pt} (${linha.grupo})` : linha.grupo ?? "Ausente";
        };
        return `<p class="note">Cruzamentos exploratórios da planilha bruta. Um estrato por consulta. Grupos abaixo do limite e grupos complementares são omitidos. ${escape(r.denominador)}</p>` +
          fcqTabelaEstatisticas(r.dados, true, rotuloGrupo) +
          fcqPaginador(r);
      }
      case "qualidade": {
        const [qual, audit] = await Promise.all([cached("/fcq/qualidade-dados"), cached("/fcq/auditoria")]);
        return table(["Origem", "Registros", "Células", "Válidas", "Inválidas", "Ausentes", "Completos"],
          qual.dados.map(r => [r.origem === "bruta" ? "Respostas brutas" : "Escores depositados",
            ...[r.n_registros, r.n_celulas, r.n_validos, r.n_invalidos, r.n_ausentes, r.n_registros_completos].map(v => fcqCelula(v))])) +
          `<p class="note">${escape(qual.incompatibilidade_planilhas)}</p>` +
          disclosure("Observações da auditoria", table(["Tema", "Estado", "Ocorrências", "Ressalva"], audit.dados.map(r => [
            r.tema, r.estado, fcqCelula(r.n_ocorrencias), r.descricao ?? "Contagem temática de ocorrências",
          ])));
      }
      default: {
        const meta = await cached("/fcq/metodologia");
        return `<h3>${escape(meta.fonte.titulo)}</h3>
          <p>${escape(meta.metodologia)}</p><p>${escape(meta.incompatibilidade_planilhas)}</p>
          <p><a href="https://doi.org/${encodeURI(meta.fonte.doi)}">DOI ${escape(meta.fonte.doi)}</a>
          · <a href="https://creativecommons.org/licenses/by/4.0/">${escape(meta.fonte.licenca)}</a></p>
          <ul>${meta.referencias.map(r => `<li>${escape(r)}</li>`).join("")}</ul>
          ${disclosure("Limitações e proteção de grupos", `<ul>${[...meta.limitacoes, meta.protecao_grupos]
            .map(r => `<li>${escape(r)}</li>`).join("")}</ul>`)}`;
      }
    }
  }

  function atualizar() {
    const atual = ++revisao;
    const tema = c.tema.value;
    const inicio = offset;
    const visiveis = controlesVisiveis();
    Object.entries(visiveis).forEach(([nome, visivel]) => { c[nome].parentElement.hidden = !visivel; });
    load(painel, async () => {
      const base = await preparar(tema, visiveis, atual);
      return base ? render(tema, visiveis, base, inicio) : "";
    });
  }
  form.addEventListener("submit", event => event.preventDefault());
  form.addEventListener("change", ({target: control}) => {
    offset = 0;
    if (control.name === "estrato") c.grupo.value = "";
    if (control.name === "tema") {
      c.estrato.value = "";
      c.grupo.value = "";
      c.item.value = "";
      c.dimensao.value = "";
      c.estado_validacao.value = "";
    }
    atualizar();
  });
  painel.addEventListener("click", event => {
    const button = event.target.closest("[data-fcq-offset]");
    if (!button || button.disabled) return;
    offset = Number(button.dataset.fcqOffset);
    atualizar();
  });
  atualizar();
}

function opportunities() {
  load($("oportunidades-corpo"), async () => {
    const result = await api("/freire/aplicacoes");
    const byId = new Map(result.evidencias.map(row => [row.id, row]));
    return result.aplicacoes.map(app => surface(app.caracteristica,
      fields([["Evidência observada", app.resultado_observado], ["Hipótese a testar", app.hipotese_a_testar],
        ["Informação para validar", app.informacao_adicional]]) +
      disclosure("Aplicação, limitações e fontes", fields([["Interpretação", app.interpretacao],
        ["Possível aplicação", app.possivel_aplicacao], ["Limitação", app.limitacao]]) +
        evidenceSet(app.evidencias.map(id => byId.get(id)).filter(Boolean)))
    )).join("");
  });
}

const amazonAreas = {
  "Produtos e mercado": {
    "Famílias por categoria":["produtos",{agrupar:"categoria"},"familias_n"],
    "Famílias de anúncios":["produtos",{}], Marcas:["caracteristicas",{grupo:"marca",natureza:"projecao_original"}],
    Fabricantes:["caracteristicas",{grupo:"fabricante",natureza:"projecao_original"}],
    "Características comerciais":["caracteristicas",{tipo:"caracteristica"}],
  },
  "Características funcionais": {
    "Ingredientes e composição":["caracteristicas",{tipo:"composicao"}],
    "Alegações comerciais":["caracteristicas",{tipo:"alegacao"}], "Restrições alimentares":["caracteristicas",{tipo:"restricao"}],
  },
  "Avaliações dos consumidores": {
    "Distribuição de notas":["avaliacoes",{},"avaliacoes_n"],
    "Avaliações por família":["avaliacoes",{agrupar:"familia"}],
    "Avaliações por ASIN":["avaliacoes",{agrupar:"variante"}], "Avaliações por ano":["avaliacoes",{agrupar:"ano"}],
  },
  "Percepções sensoriais": {"Percepções por atributo":["percepcoes",{},"avaliacoes_n"]},
  "Comportamento e experiências de consumo": {
    Recompra:["percepcoes",{atributo:"recompra"},"avaliacoes_n"],
    "Recomendação":["percepcoes",{atributo:"recomendacao"},"avaliacoes_n"],
    "Aceitação e rejeição":["percepcoes",{atributo:"aceitacao"},"avaliacoes_n"],
    "Preço":["percepcoes",{atributo:"preco"},"avaliacoes_n"],
    "Custo-benefício":["percepcoes",{atributo:"custo_beneficio"},"avaliacoes_n"],
    "Reclamações e problemas":["experiencias",{tipo:"problemas_identificados"},"avaliacoes_n"],
    "Sugestões de melhoria":["experiencias",{tipo:"sugestao_melhoria"},"avaliacoes_n"],
    "Candidatos a benefícios adjudicados":["beneficios",{},"avaliacoes_n"],
  },
  "Qualidade dos dados e metodologia": {
    Metodologia:["metodologia",{}], "Métricas de validação":["qualidade",{}],
    "Cobertura de campos":["qualidade",{secao:"cobertura"}],
    "Auditoria de polaridade":["qualidade",{secao:"auditoria_polaridade"}],
  },
};

const amazonMetrics = {
  familias:"Famílias candidatas", referencias_diretas:"Referências lácteas validadas",
  referencias_com_alegacoes:"Referências validadas com alegações comerciais", avaliacoes_elegiveis:"Avaliações elegíveis",
};
const amazonTechnicalMetrics = {
  produtos_revisados:"Anúncios revisados individualmente", avaliacoes:"Avaliações recuperadas",
  avaliacoes_duplicadas:"Avaliações duplicadas exatas", variantes:"ASINs distintos observados",
  avaliacoes_revisadas:"Avaliações revisadas individualmente", evidencias_etapa5:"Evidências automatizadas da etapa 5",
  avaliacao_atributo:"Pares avaliação–atributo",
};
const amazonLabels = {
  etapa2:"Referências da etapa 2", nova_com_rotulo_iogurte:"Novas com rótulo de iogurte",
  nova_sem_rotulo_iogurte:"Novas sem rótulo de iogurte",
  direto:"Referência láctea validada", adjacente:"Comparador", ambigua:"Ambígua",
  excluido:"Excluída", pendente_automatica:"Triagem automatizada pendente",
  alegacao_comercial:"Alegação comercial", alegacoes_comerciais:"Alegações comerciais",
  projecao_original:"Campo original", extracao_literal:"Extração literal",
  aceitacao:"Aceitação", beneficio_percebido:"Benefício percebido", consistencia:"Consistência",
  custo_beneficio:"Custo-benefício", docura:"Doçura", preco:"Preço", reclamacao:"Reclamação",
  recomendacao:"Recomendação", restricoes:"Restrições", creme_lacteo:"Creme lácteo",
  sobremesa_lactea:"Sobremesa láctea", sobremesa_lactea_congelada:"Sobremesa láctea congelada",
  panna_cotta:"Panna cotta", acucares:"Açúcares", adocantes:"Adoçantes", alergenicos:"Alergênicos",
  proteina:"Proteína", porcao:"Porção", peso_volume:"Peso ou volume", prebioticos:"Prebióticos",
  probioticos:"Probióticos", composicao:"Composição", restricao:"Restrição alimentar",
  problemas_identificados:"Problemas identificados", sugestao_melhoria:"Sugestão de melhoria",
  motivo_aceitacao:"Motivo de aceitação", motivo_rejeicao:"Motivo de rejeição",
  motivo_nao_recompra:"Motivo de não recomprar", nao_avaliada:"Não avaliada",
  sem_deteccao:"Sem detecção", contextual_e5:"Regras contextuais da etapa 5",
  title:"Título", description:"Descrição", features:"Destaques do anúncio", details:"Detalhes do anúncio",
  store:"Loja", price:"Preço anunciado",
};
const amazonLabel = value => Object.hasOwn(amazonLabels,value) ? amazonLabels[value] :
  readable(value).replace(/^./u, c => c.toLocaleUpperCase("pt-BR"));
const amazonHeaders = {
  parent_asin:"ASIN da família", titulo:"Título do anúncio", categoria:"Categoria", loja:"Loja",
  base:"Base alimentícia", estado:"Estado de curadoria", confianca:"Confiança da classificação",
  alegacao:"Estado da alegação", tipo:"Tipo de informação", natureza:"Método de obtenção",
  grupo:"Grupo", campo_origem:"Campo de origem", valor_json:"Valor registrado", trecho:"Trecho do anúncio",
  familias_n:"Famílias", avaliacoes_n:"Avaliações", elegiveis_n:"Elegíveis", duplicadas_n:"Duplicadas exatas",
  denominador_n:"Base da contagem", atributo:"Atributo", polaridade:"Polaridade automatizada",
  tipo_relato:"Resultado da adjudicação", validade_clinica:"Eficácia clínica", resultado:"Resultado da auditoria",
  metodo:"Método", versao_teste:"Versão do teste", tema:"Tema", arquivo:"Arquivo de origem",
  decisoes_n:"Decisões", positivos_referencia:"Positivos de referência", positivos_previstos:"Positivos previstos",
  vp:"Verdadeiros positivos", fp:"Falsos positivos", fn:"Falsos negativos", vn:"Verdadeiros negativos",
  precisao_pct:"Precisão (%)", revocacao_pct:"Revocação (%)", f1_pct:"F1 (%)",
  linha:"Linha de origem", versao:"Versão", indicador:"Indicador", dados_json:"Detalhes da cobertura",
  antes_n:"Preenchidos antes", antes_pct:"Cobertura anterior (%)", depois_mesmo_recorte_n:"Preenchidos no mesmo recorte",
  depois_mesmo_recorte_pct:"Cobertura no mesmo recorte (%)", catalogo_ampliado_n:"Preenchidos no catálogo ampliado",
  catalogo_ampliado_pct:"Cobertura no catálogo ampliado (%)", estruturado_ampliado:"Estruturados no catálogo ampliado",
  literal_etapa3_ampliado:"Literais da etapa 3 no catálogo ampliado",
};
const amazonScope = {
  produtos:"Famílias de anúncios da curadoria",
  caracteristicas:"Informações comerciais extraídas dos anúncios",
  avaliacoes:"Avaliações recuperadas no recorte vinculado às famílias lácteas validadas",
  percepcoes:"Avaliações elegíveis para a análise de texto no recorte lácteo",
  experiencias:"Avaliações elegíveis para a análise de texto no recorte lácteo",
  beneficios:"Avaliações com candidatos a benefícios adjudicados no recorte lácteo",
  qualidade:"Registros da etapa e da amostra indicadas na consulta",
};
const amazonFilters = {
  area:"Área", consulta:"Consulta", categoria:"Categoria", estado:"Estado da curadoria",
  coorte:"Coorte", revisao:"Revisão individual", atributo:"Atributo", polaridade:"Polaridade",
};

function amazonValue(value) {
  if (Array.isArray(value)) return value.map(amazonValue).join(" · ");
  if (value && typeof value === "object") {
    return Object.entries(value).map(([key, item]) =>
      (amazonHeaders[key] ?? amazonLabel(key)) + " — " + amazonValue(item)).join(" · ");
  }
  if (typeof value === "number") return n(value);
  if (typeof value === "boolean") return value ? "Sim" : "Não";
  return value ?? "—";
}

function amazonCell(key, value, rota) {
  if (value == null) return null;
  if (key === "valor_json" || key === "dados_json") {
    try { return amazonValue(JSON.parse(value)); }
    catch { return value; }
  }
  if (typeof value === "number") return [value,n(value)];
  if ((key === "grupo" && rota === "avaliacoes") ||
      ["titulo","trecho","arquivo","loja","parent_asin"].includes(key)) return value;
  return value.split(" | ").map(amazonLabel).join(" · ");
}

async function amazonDistribution(rota, query, pagina) {
  if (!pagina.offset && pagina.total === pagina.dados.length) return pagina.dados;
  const parametros = new URLSearchParams(query);
  parametros.set("limite","100");
  const distribuicao = [];
  for (let offset = 0; offset < pagina.total; offset += 100) {
    parametros.set("offset",String(offset));
    const parte = await api("/amazon/" + rota + "?" + parametros);
    distribuicao.push(...parte.dados);
  }
  return distribuicao;
}

function amazonPage() {
  const alvo = $("amazon-corpo");
  load(alvo, async () => {
    const {indicadores} = await cached("/amazon/resumo");
    const cartoes = grupo => '<div class="metrics">' +
      Object.entries(grupo).map(([k,v]) => card(v,n(indicadores[k]),"")).join("") + '</div>';
    const selects = Object.entries(amazonFilters).map(([k,v]) =>
      '<label>' + escape(v) + '<select name="' + k + '"></select></label>').join("");
    return surface("Panorama da curadoria", cartoes(amazonMetrics)) +
      '<section class="surface"><form id="amazon-filtros" class="filter-grid" aria-label="Filtros da Amazon">' +
      selects + '</form><div id="amazon-resultados" class="supplemental" aria-live="polite"></div></section>' +
      disclosure("Processamento e revisão", cartoes(amazonTechnicalMetrics));
  }, amazonExplorer);
}

async function amazonExplorer() {
  const {opcoes} = await cached("/amazon/resumo");
  const form = $("amazon-filtros");
  const painel = $("amazon-resultados");
  const f = form.elements;
  const op = (select, values) => optionList(select, values.map(v => [v, amazonLabel(v)]));
  for (const [nome, campo] of Object.entries({estado:"estados",coorte:"coortes",atributo:"atributos",polaridade:"polaridades"})) {
    op(f[nome], opcoes[campo]);
  }
  optionList(f.revisao, [["revisada","Revisada individualmente"],["nao_revisada","Sem revisão individual"]]);
  const campos = ["categoria","estado","coorte","revisao","atributo","polaridade"];
  let offset = 0;
  const areas = {"Comportamento e experiências de consumo":"Experiências de consumo",
    "Qualidade dos dados e metodologia":"Qualidade e metodologia"};
  f.area.replaceChildren(...Object.keys(amazonAreas).map(v => new Option(areas[v] ?? v,v)));
  const escolha = () => amazonAreas[f.area.value][f.consulta.value];
  function areaMudou() {
    const consultas = {"Candidatos a benefícios adjudicados":"Benefícios adjudicados"};
    f.consulta.replaceChildren(...Object.keys(amazonAreas[f.area.value]).map(v => new Option(consultas[v] ?? v,v)));
    const rota = escolha()[0];
    const produto = ["produtos","caracteristicas"].includes(rota);
    op(f.categoria, opcoes[produto ? "categorias_produtos" : "categorias_avaliacoes"]);
    if (f.area.value === "Percepções sensoriais") f.atributo.value = "sabor";
  }
  function render() {
    const [rota, fixos, grafico] = escolha();
    const produto = ["produtos","caracteristicas"].includes(rota);
    const revisao = ["avaliacoes","percepcoes","experiencias","beneficios"].includes(rota);
    const visiveis = {categoria:produto || revisao, estado:produto, coorte:revisao, revisao,
      atributo:rota === "percepcoes" && !fixos.atributo, polaridade:rota === "percepcoes"};
    const query = new URLSearchParams({limite:"12",offset:String(offset),...fixos});
    const selecao = [];
    for (const nome of campos) {
      f[nome].closest("label").hidden = !visiveis[nome];
      if (visiveis[nome] && f[nome].value) {
        query.set(nome,f[nome].value);
        selecao.push(amazonFilters[nome] + " — " + f[nome].selectedOptions[0].text);
      }
    }
    const consulta = f.consulta.value;
    load(painel, async () => {
      if (rota === "metodologia") {
        const m = await cached("/amazon/metodologia");
        const periodo = m.periodo_inicio && m.periodo_fim ? m.periodo_inicio + " a " + m.periodo_fim : null;
        return fields([["Origem","Amazon Reviews 2023 · Grocery & Gourmet Food"],["Período das avaliações",periodo]]) +
          "<ul>" + m.limitacoes.map(x => "<li>" + escape(x) + "</li>").join("") +
          '</ul><p><a href="/amazon/dicionario">Consultar dicionário local</a></p>';
      }
      const r = await api("/amazon/" + rota + "?" + query);
      const contexto = '<h3>' + escape(consulta) + '</h3><p class="note">' +
        escape(amazonScope[rota] + ". " + r.denominador) + "</p>" +
        (selecao.length ? '<p class="muted">' + escape(selecao.join(" · ")) + "</p>" : "");
      if (!r.dados.length) return contexto + empty();
      const colunas = Object.keys(r.dados[0]);
      const cabecalhos = colunas.map(k => {
        if (k === "grupo" && rota === "avaliacoes") return {nota:"Nota em estrelas",familia:"ASIN da família",variante:"ASIN da variante",ano:"Ano"}[fixos.agrupar ?? "nota"];
        if (k === "avaliacoes_n" && rota === "beneficios") return "Avaliações com candidatos";
        return amazonHeaders[k] ?? amazonLabel(k);
      });
      const htmlTabela = table(cabecalhos,r.dados.map(row => colunas.map(k => amazonCell(k,row[k],rota))),true);
      let htmlGrafico = "";
      if (grafico) {
        const distribuicao = await amazonDistribution(rota,query,r);
        const titulo = "Distribuição completa da seleção";
        htmlGrafico = '<details class="disclosure supplemental"' + (distribuicao.length <= r.limite ? " open" : "") +
          '><summary>' + titulo + '</summary>' + bars(distribuicao.map(row => ({
            label:["categoria","atributo","polaridade","estado","grupo","tipo","tipo_relato"]
              .filter(k => row[k] != null).map(k => amazonLabel(row[k])).join(" · "),
            value:row[grafico],display:n(row[grafico]) + (row.denominador_n ? " / " + n(row.denominador_n) : ""),
          })),titulo) + '</details>';
      }
      const fim = r.offset + r.dados.length;
      const anterior = '<button type="button" data-amazon-offset="' + Math.max(0,r.offset-r.limite) + '"' +
        (r.offset ? "" : " disabled") + ">Anterior</button>";
      const proximo = '<button type="button" data-amazon-offset="' + fim + '"' +
        (fim >= r.total ? " disabled" : "") + ">Próxima</button>";
      const paginas = r.total > r.limite ? '<div class="pager">' + anterior + "<span>" +
        n(r.offset + 1) + "–" + n(fim) + " de " + n(r.total) + " linhas</span>" + proximo + "</div>" : "";
      const quantidade = '<p class="muted">' + n(r.total) + " linhas na tabela para a seleção</p>";
      return contexto + htmlGrafico + quantidade + htmlTabela + paginas;
    });
  }
  form.addEventListener("submit", event => event.preventDefault());
  form.addEventListener("change", event => {
    offset = 0;
    if (event.target === f.area) areaMudou();
    render();
  });
  painel.addEventListener("click", event => {
    const alvo = event.target.closest("[data-amazon-offset]");
    if (alvo) {offset = Number(alvo.dataset.amazonOffset);render();}
  });
  areaMudou();
  render();
}

const dictionary = {data: null, page:0};
const priorityLabels = {
  analitico_prioritario:"Analítico prioritário", complementar:"Complementar", metodologico:"Metodológico", tecnico:"Técnico",
};
const sourceLabels = {pof: "POF/IBGE", freire: "Freire et al.", kowalska: "Kowalska et al.", fcq: "FCQ Brazil", amazon: "Amazon Reviews 2023"};

function dictionaryView(data) {
  dictionary.data = data;
  dictionary.page = 0;
  const counts = data.resumo.por_prioridade;
  const bases = Object.entries(data.resumo.por_base).map(([base, count]) => {
    const tables = new Map(data.variaveis.filter(row => row.base === base).map(row => [row.tabela, row.total]));
    let records;
    if (base === "pof") records = `${n(tables.get("aquisicoes"))} registros no recorte conservador e ${n(tables.get("classificacao_incerta"))} de classificação incerta`;
    else if (base === "kowalska") records = `${n(tables.get("variavel"))} variáveis analíticas`;
    else if (base === "fcq") {
      const views = [...tables.keys()].filter(name => name.startsWith("v_fcq_")).length;
      records = `${n(tables.size - views)} tabelas físicas · ${n(views)} visões · ${n(tables.get("fcq_variavel"))} campos lógicos`;
    } else if (base === "amazon") {
      const views = [...tables.keys()].filter(name => name.startsWith("v_")).length;
      records = n(tables.size - views) + " tabelas físicas · " + n(views) + " visões";
    } else records = `${n([...tables.values()].reduce((sum, value) => sum + value, 0))} registros agregados ou documentais`;
    return card(sourceLabels[base], `${n(count)} campos`, records);
  });
  const relacoes = data.resumo.visoes == null ? `${n(data.resumo.tabelas)} tabelas` :
    `${n(data.resumo.tabelas_fisicas)} tabelas físicas e ${n(data.resumo.visoes)} visões analíticas`;
  return surface("Dicionário de variáveis", `<p class="muted">${n(data.resumo.campos)} campos em ${relacoes}. Um campo em duas relações conta duas vezes.</p>
    <div id="inventario-fontes" class="metrics">${bases.join("")}</div>
    <div class="actions" role="group" aria-label="Filtrar pela prioridade do campo">${Object.entries(priorityLabels).map(([key, label]) =>
      `<button type="button" data-prioridade="${key}" aria-pressed="false">${n(counts[key] ?? 0)} · ${label}</button>`).join("")}</div>
    <form id="catalogo-filtros" class="filter-grid supplemental">
      <label>Busca por nome<input name="busca" type="search" placeholder="Ex.: valor de aquisição"></label>
      <label>Base<select name="base"><option value="">Todas</option>${Object.keys(data.resumo.por_base).map(base => `<option value="${escape(base)}">${escape(sourceLabels[base] ?? base)}</option>`).join("")}</select></label>
      <label>Tabela<select name="tabela"></select></label>
      <label>Dimensão<select name="dimensao"></select></label>
      <label>Prioridade<select name="prioridade"></select></label>
    </form><div id="catalogo-resultados" class="supplemental" aria-live="polite"></div>
    ${Object.hasOwn(data.resumo.por_base, "fcq") ? `<details id="fcq-campos-logicos" class="disclosure supplemental">
      <summary>Campos lógicos e variáveis analíticas do FCQ</summary><div aria-live="polite"></div>
    </details>` : ""}`);
}
function dictionaryInit() {
  const form = $("catalogo-filtros");
  if (!form) return;
  const inputs = form.elements;
  optionList(inputs.dimensao, Object.keys(dictionary.data.resumo.por_dimensao).sort().map(key => [key, readable(key)]));
  optionList(inputs.prioridade, Object.entries(priorityLabels));
  dictionaryTables();
  dictionaryRender();
  $("fcq-campos-logicos")?.addEventListener("toggle", event => {
    const details = event.currentTarget;
    if (!details.open || details.dataset.carregado) return;
    load(details.querySelector("div"), async () => {
      const {variaveis_logicas} = await cached("/fcq/dicionario?limite=1");
      const classes = {perfil: "Perfil", item_bruto: "Resposta bruta", escore_depositado: "Escore analítico"};
      return '<p class="note">Campos lógicos descrevem o perfil, as respostas e os escores. Campos técnicos do catálogo documentam o armazenamento e a procedência.</p>' +
        table(["Campo original", "Variável", "Papel", "Unidade"], variaveis_logicas.map(row => [
          row.nome_original, row.nome_pt, classes[row.classe], row.unidade,
        ]), true);
    }, () => { details.dataset.carregado = "sim"; });
  });
}
function dictionaryTables() {
  const form = $("catalogo-filtros").elements;
  const tables = [...new Set(dictionary.data.variaveis.filter(row => !form.base.value || row.base === form.base.value).map(row => row.tabela))].sort();
  optionList(form.tabela, tables.map(name => [name, name]));
}
function dictionaryRender() {
  const form = $("catalogo-filtros").elements;
  const term = normalize(form.busca.value.trim());
  document.querySelectorAll("[data-prioridade]").forEach(button => {
    button.setAttribute("aria-pressed", button.dataset.prioridade === form.prioridade.value);
  });
  const rows = dictionary.data.variaveis.filter(row =>
    (!form.base.value || row.base === form.base.value) && (!form.tabela.value || row.tabela === form.tabela.value) &&
    (!form.dimensao.value || row.dimensao === form.dimensao.value) && (!form.prioridade.value || row.prioridade === form.prioridade.value) &&
    normalize(row.nome_tecnico + " " + row.nome_amigavel).includes(term));
  const size = 12;
  const page = dictionary.page;
  $("catalogo-resultados").innerHTML = !rows.length ? empty("Nenhum campo corresponde à busca.") :
    `<p class="muted">${n(rows.length)} campos encontrados. Abra uma ficha para consultar as métricas.</p>` +
    rows.slice(page * size, (page + 1) * size).map(row => `<details class="evidence"><summary>${escape(row.nome_amigavel)} ·
      <code>${escape(row.nome_tecnico)}</code> ${badge(priorityLabels[row.prioridade] || readable(row.prioridade))}</summary>${fields([
        ["Descrição", row.descricao], ["Origem", `${row.base} · ${row.tabela} · ${row.campo_original}`],
        ["Unidade", row.unidade], ["Finalidade", row.finalidade_analitica], ["Total de registros", n(row.total)],
        ["Preenchidos", n(row.preenchidos)], ["Ausentes", n(row.ausentes)],
        ["Preenchimento", row.percentual_preenchimento == null ? null : n(row.percentual_preenchimento) + "%"],
        ["Valores distintos", n(row.distintos)], ["Limitações", row.limitacoes], ["Motivo de ausência", row.motivo_ausencia],
      ])}</details>`).join("") + `<div class="pager"><button data-catalogo-pagina="${page - 1}" ${page === 0 ? "disabled" : ""}>Anterior</button>
      <span>Página ${page + 1} de ${Math.ceil(rows.length / size)}</span><button data-catalogo-pagina="${page + 1}" ${(page + 1) * size >= rows.length ? "disabled" : ""}>Próxima</button></div>`;
}

function dataTab(tab) {
  document.querySelectorAll("#dados-abas button").forEach(btn => btn.setAttribute("aria-pressed", btn.dataset.tab === tab));
  const root = $("dados-corpo");
  if (tab === "dicionario") {
    load(root, async () => dictionaryView(await cached("/dicionario")), dictionaryInit);
    return;
  }
  if (tab === "fontes" || tab === "limites") {
    load(root, async () => {
      const data = await cached("/fontes");
      return data.bases.map(base => surface(base.nome, fields(tab === "fontes" ?
        [["Método",base.metodo],["Contribuição",base.contribuicao]] : [["Limitação",base.limite]]) +
        `<p class="supplemental"><a href="${escape(base.referencia)}">Consultar fonte original</a></p>`)).join("") +
        (mode === "local" ? surface("Kowalska et al.", '<div id="kow-fonte-dados" aria-live="polite"></div>') : "") +
        (tab === "limites" ? surface("Como interpretar", '<p>As unidades de consumo da POF e os participantes dos estudos científicos pertencem a fontes distintas. Menções, aquisições e hipóteses de desenvolvimento têm interpretações próprias.</p>') : "");
    }, () => {
      const conteudo = $("kow-fonte-dados");
      if (conteudo) load(conteudo, async () => kowReference(await api("/kowalska/resumo")) +
        '<p><a href="#preferencias-kowalska">Consultar resultados de Kowalska</a></p>');
    });
    return;
  }
  if (tab === "derivados" && mode === "local") {
    mountSections(root, [
      ["Indicadores derivados da POF", async () => {
        const {indicadores_derivados} = await cached("/pof/analitica/indicadores");
        return indicadores_derivados.map(row => `<details class="evidence"><summary>${escape(row.nome_amigavel)}</summary>
          ${fields([["Definição",row.definicao],["Fórmula",row.formula],["Unidade",row.unidade],
          ["Denominador",row.denominador],["Finalidade",row.finalidade_frente_c],["Limitações",row.limitacoes]])}</details>`).join("");
      }],
      ["Indicadores derivados de Freire", async () => {
        const {indicadores_derivados} = await cached("/freire/indicadores");
        return indicadores_derivados.map(row => `<details class="evidence"><summary>${escape(readable(row.id))}</summary>
          ${fields([["Descrição",row.descricao],["Método",row.metodo]])}</details>`).join("");
      }],
    ]);
    return;
  }
  if (tab === "qualidade") {
    const sections = mode === "local" ? [
      ["Qualidade da POF", async () => {
        const data = await cached("/pof/analitica/qualidade");
        const {renda_no_dominio:renda} = data;
        return table(["Recorte", "Registros", "Valor informado", "Ausente", "Ignorado", "Imputados", "Deflacionados preenchidos"],
          data.recortes.map(row => [row.recorte, n(row.registros), n(row.valores_correntes_informados), n(row.valores_correntes_ausentes),
            n(row.valores_correntes_ignorados), n(row.valores_imputados), n(row.valores_deflacionados_preenchidos)])) +
          fields([["Renda zero no domínio", n(renda.ucs_com_renda_zero)], ["Renda ausente", n(renda.ucs_com_renda_ausente)]]);
      }],
      ["Precisão estatística", async () => {
        const data = await cached("/pof/analitica/precisao");
        return fields([["Estado", readable(data.status)], ["Justificativa", data.justificativa]]);
      }],
    ] : [];
    sections.push(["Qualidade de Freire", async () => {
      if (mode === "publico") return evidenceSet(await evidenceList("limitacoes"));
      const data = await cached("/freire/qualidade");
      return table(["Estado", "Registros"], Object.entries(data.por_estado).map(([key,value]) => [key,n(value)])) +
        data.conflitos.map(item => `<p class="note">${escape(item.limitacao)}</p>`).join("");
    }]);
    mountSections(root, sections);
    return;
  }
  const example = mode === "local" ? "/frente-c/visao-geral" : "/pof/publico";
  loads.delete(root);
  root.removeAttribute("aria-busy");
  root.innerHTML = surface("Documentação da API", `<p><a href="/docs">Abrir Swagger</a> · <a href="/redoc">Abrir ReDoc</a> · <a href="#guia-api" id="guia-link">Guia de uso da API</a></p>
    <details class="disclosure" id="guia-api"><summary>Consultar o guia de uso</summary><p>No Swagger, escolha a consulta, selecione <strong>Try it out</strong> e depois <strong>Execute</strong>. Consultas GET também podem ser abertas no navegador.</p>
    <p>Experimente <a href="${example}"><code>${example}</code></a>. O estado 200 pode trazer uma seleção vazia, 422 indica filtro inválido e 503 indica indisponibilidade da fonte.</p>
    <p>${mode === "local" ? "Na POF, região, UF, situação e renda definem o domínio. Em Freire, dimensão, tipo de medida e validação filtram as fichas do estudo." :
      "A publicação nacional da POF é fixa. Freire e os metadados usam somente o escopo público vigente."}</p></details>`);
}

marketForm.elements.regiao.addEventListener("change", regions);
marketForm.addEventListener("invalid", event => {
  const details = event.target.closest("details");
  if (details) details.open = true;
}, true);
marketForm.addEventListener("submit", event => {
  event.preventDefault();
  state.selection = new URLSearchParams([...new FormData(marketForm)].filter(([,value]) => value));
  refreshMarket();
});
marketForm.addEventListener("reset", () => setTimeout(() => {
  regions();
  state.selection = new URLSearchParams();
  refreshMarket();
}, 0));
for (const id of ["dimensao-mercado", "medida-mercado"]) $(id).addEventListener("change", compare);
for (const kind of ["conservador", "incerto"]) {
  const detail = $("detalhe-" + kind);
  detail.addEventListener("toggle", () => { if (detail.open && mode === "local") records(kind); });
}

$("reviews").addEventListener("submit", event => {
  event.preventDefault();
  if (mode !== "local") return;
  const form = new FormData(event.currentTarget);
  const button = event.currentTarget.querySelector("button");
  const textos = String(form.get("textos")).split(/\r?\n/).map(s => s.trim()).filter(Boolean);
  button.disabled = true;
  load($("resultado"), async () => {
    const result = await api("/avaliacoes", {method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({autorizacao:form.has("autorizacao"), natureza:"autorizado", textos})});
    return table(["Aspecto","Avaliações com menção","Ocorrências lexicais","Total do lote"],
      result.dados.map(row => [readable(row.aspecto), n(row.avaliacoes_com_mencao),
        n(row.ocorrencias_lexicais), n(row.denominador)])) +
      (result.limitacoes ?? []).map(text => `<p class="note supplemental">${escape(text)}</p>`).join("");
  }).finally(() => { button.disabled = false; });
});
$("comportamento-fontes").addEventListener("click", event => {
  if (mode !== "local") return;
  const source = event.target.closest("[data-comportamento-fonte]")?.dataset.comportamentoFonte;
  if (source) location.hash = source === "fcq" ? "comportamento-fcq" : "comportamento";
});
$("preferencias-fontes").addEventListener("click", event => {
  if (mode !== "local") return;
  const source = event.target.closest("[data-fonte]")?.dataset.fonte;
  if (source) location.hash = source === "kowalska" ? "preferencias-kowalska" : "preferencias";
});
$("dados-abas").addEventListener("click", event => {
  const tab = event.target.closest("[data-tab]")?.dataset.tab;
  if (tab && (tab !== "derivados" || mode === "local")) dataTab(tab);
});
$("dados-corpo").addEventListener("submit", event => {
  if (event.target.id === "catalogo-filtros") event.preventDefault();
});
$("dados-corpo").addEventListener("input", event => {
  if (event.target.form?.id !== "catalogo-filtros") return;
  if (event.target.name === "base") dictionaryTables();
  dictionary.page = 0;
  dictionaryRender();
});

function sortTable(button) {
  const header = button.closest("th");
  const table = header.closest("table");
  const index = Number(button.dataset.sort);
  const direction = header.getAttribute("aria-sort") === "ascending" ? "descending" : "ascending";
  table.querySelectorAll("th").forEach(cell => cell.removeAttribute("aria-sort"));
  header.setAttribute("aria-sort", direction);
  const body = table.tBodies[0];
  const rows = [...body.rows].sort((a, b) => {
    const x = a.cells[index].dataset.value;
    const y = b.cells[index].dataset.value;
    if (!x || !y) return Number(!x) - Number(!y);
    const result = Number.isFinite(Number(x)) && Number.isFinite(Number(y)) ?
      Number(x) - Number(y) : x.localeCompare(y, "pt-BR", {numeric:true});
    return direction === "ascending" ? result : -result;
  });
  body.append(...rows);
}
document.addEventListener("click", event => {
  const target = event.target.closest("button, #guia-link");
  if (!target) return;
  if (target.dataset.sort != null) sortTable(target);
  if (target.dataset.registros) {
    const kind = target.dataset.registros;
    state.offsets[kind] = Number(target.dataset.offset);
    records(kind);
  }
  if (target.dataset.prioridade) {
    $("catalogo-filtros").elements.prioridade.value = target.dataset.prioridade;
    dictionary.page = 0;
    dictionaryRender();
  }
  if (target.dataset.catalogoPagina != null) {
    dictionary.page = Number(target.dataset.catalogoPagina);
    dictionaryRender();
  }
  if (target.id === "guia-link") {
    event.preventDefault();
    $("guia-api").open = true;
    $("guia-api").querySelector("summary").focus();
  }
});

async function start() {
  try {
    ({modo: mode} = await cached("/pof/metadados"));
    $("modo").textContent = mode === "local" ? "Modo local" : "Modo público";
  } catch {
    $("modo").textContent = "Acesso não confirmado";
  }
  document.querySelectorAll("[data-local]").forEach(node => { node.hidden = mode !== "local"; });
  if (mode === "local") {
    $("navegacao").insertAdjacentHTML("beforeend", '<a href="#amazon">Amazon Reviews 2023</a>');
    $("conteudo").insertAdjacentHTML("beforeend", '<section class="page" id="amazon" hidden>' +
      '<header class="page-heading"><h1>Amazon Reviews 2023</h1>' +
      '<p>Anúncios e avaliações históricas do marketplace. Preços em USD e polaridade predominantemente automatizada.</p></header>' +
      '<div id="amazon-corpo" class="page-flow" aria-live="polite"></div></section>');
  }
  window.addEventListener("hashchange", navigate);
  navigate();
}
start();

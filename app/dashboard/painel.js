"use strict";

const porId = (id) => document.getElementById(id);
const numero = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 3 });
const mediaNutricional = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 6 });
const limite = 15;
const formulario = porId("filtros");
const grafico = porId("selecao-grafico");
const dialogo = porId("detalhe");
const nutrientes = {
  energia_kcal_100g: "Energia", proteinas_100g: "Proteínas",
  acucares_100g: "Açúcares totais", acucares_adicionados_100g: "Açúcares adicionados",
  gorduras_100g: "Gorduras", fibras_100g: "Fibras", calcio_100g: "Cálcio", sodio_100g: "Sódio",
};

let painel;
let recorte = new URLSearchParams();
let offset = 0;
let consulta;
let pedidoDetalhe;

async function api(caminho, sinal) {
  const resposta = await fetch(caminho, { signal: sinal });
  if (!resposta.ok) throw new Error(`Falha na consulta (HTTP ${resposta.status}).`);
  return resposta.json();
}

function elemento(tipo, texto) {
  const item = document.createElement(tipo);
  if (texto !== undefined) item.textContent = texto;
  return item;
}

function quantidade(valor) {
  return valor == null ? "—" : numero.format(valor);
}

function barras(destino, dados, maximoItens) {
  destino.replaceChildren(elemento("p", `${dados.validos} produtos com informação · ${dados.ausentes} sem informação`));
  destino.firstChild.className = "metadados";
  const lista = elemento("ul");
  lista.className = "barras";
  for (const { valor, quantidade: total } of dados.itens.slice(0, maximoItens)) {
    const item = elemento("li");
    const legenda = elemento("div");
    legenda.className = "barra-legenda";
    legenda.append(elemento("span", valor), elemento("strong", quantidade(total)));
    const barra = elemento("meter");
    barra.max = dados.validos;
    barra.value = total;
    barra.setAttribute("aria-label", valor);
    item.append(legenda, barra);
    lista.append(item);
  }
  destino.append(dados.itens.length ? lista : elemento("p", "Sem dados neste recorte."));
}

function mostrarPainel() {
  porId("total").textContent = quantidade(painel.total_produtos);
  porId("marcas").textContent = quantidade(painel["ranking-marcas"].itens.length);
  const media = painel["completude-detalhada"].registros.media;
  porId("completude").textContent = media == null ? "—" : `${quantidade(media)}%`;
  porId("alertas").textContent = quantidade(painel.inconsistencias.produtos_sinalizados);
  barras(porId("categorias"), painel.categorias, Infinity);
  barras(porId("frequencias"), painel[grafico.value], 12);
  porId("nutricao").replaceChildren(...Object.entries(nutrientes).map(([campo, nome]) => {
    const { media, unidade, validos, ausentes } = painel.nutricao[campo];
    const linha = elemento("tr");
    const rotulo = elemento("th", nome);
    rotulo.scope = "row";
    linha.append(rotulo, ...[
      media == null ? "—" : `${mediaNutricional.format(media)} ${unidade}`, quantidade(validos), quantidade(ausentes),
    ].map((valor) => elemento("td", valor)));
    return linha;
  }));
}

async function consultar(analisar = false) {
  consulta?.abort();
  consulta = new AbortController();
  const { signal } = consulta;
  const solicitados = new URLSearchParams(recorte);
  solicitados.set("limite", limite);
  solicitados.set("offset", offset);
  porId("anterior").disabled = true;
  porId("proxima").disabled = true;
  porId("estado").textContent = "Carregando dados…";
  try {
    const [produtos, estatisticas] = await Promise.all([
      api(`/produtos/?${solicitados}`, signal),
      analisar ? api(`/analises/estatisticas?${recorte}`, signal) : painel,
    ]);
    if (signal.aborted) return;
    painel = estatisticas;
    if (analisar) mostrarPainel();
    porId("produtos").replaceChildren(...produtos.map((produto) => {
      const linha = elemento("tr");
      const nome = elemento("td");
      const botao = elemento("button", produto.nome || produto.codigo_barras);
      botao.type = "button";
      botao.addEventListener("click", () => detalhar(produto.id));
      nome.append(botao);
      linha.append(nome, ...[
        produto.marca_padronizada, produto.categoria_final,
        quantidade(produto.proteinas_100g), quantidade(produto.acucares_100g),
      ].map((valor) => elemento("td", valor ?? "—")));
      return linha;
    }));
    porId("anterior").disabled = offset === 0;
    porId("proxima").disabled = offset + limite >= painel.total_produtos;
    porId("pagina").textContent = produtos.length
      ? `${offset + 1}–${offset + produtos.length} de ${painel.total_produtos}` : "0 produtos";
    porId("estado").textContent = produtos.length ? "" : "Nenhum produto encontrado neste recorte.";
  } catch (erro) {
    if (!signal.aborted) porId("estado").textContent = erro.message;
  }
}

async function detalhar(id) {
  pedidoDetalhe?.abort();
  pedidoDetalhe = new AbortController();
  const { signal } = pedidoDetalhe;
  porId("detalhe-titulo").textContent = "Carregando produto…";
  const campos = porId("detalhe-campos");
  campos.replaceChildren();
  if (!dialogo.open) dialogo.showModal();
  try {
    const produto = await api(`/produtos/${id}`, signal);
    if (signal.aborted) return;
    porId("detalhe-titulo").textContent = produto.nome || produto.codigo_barras;
    for (const [rotulo, valor] of Object.entries({
      "Código de barras": produto.codigo_barras, Marca: produto.marca,
      Categoria: produto.categoria_final, Sabores: produto.sabores_padronizados,
      Ingredientes: produto.ingredientes, Alergênicos: produto.alergenicos_tags || produto.alergenicos,
      "Proteínas (g/100 g)": quantidade(produto.proteinas_100g),
      "Açúcares (g/100 g)": quantidade(produto.acucares_100g),
      "Cálcio (g/100 g)": quantidade(produto.calcio_100g),
      "Sódio (g/100 g)": quantidade(produto.sodio_100g),
      "Status da triagem": produto.status_validacao_nutricional,
    })) {
      campos.append(elemento("dt", rotulo), elemento("dd", valor ?? "Sem informação"));
    }
  } catch (erro) {
    if (!signal.aborted) porId("detalhe-titulo").textContent = erro.message;
  }
}

formulario.addEventListener("submit", (evento) => {
  evento.preventDefault();
  recorte = new URLSearchParams([...new FormData(formulario)].filter(([, valor]) => valor));
  offset = 0;
  consultar(true);
});
grafico.addEventListener("change", () => {
  if (painel) barras(porId("frequencias"), painel[grafico.value], 12);
});
dialogo.addEventListener("close", () => pedidoDetalhe?.abort());
porId("anterior").addEventListener("click", () => { offset -= limite; consultar(); });
porId("proxima").addEventListener("click", () => { offset += limite; consultar(); });

async function iniciar() {
  try {
    const [dados, metadados] = await Promise.all([api("/analises/estatisticas"), api("/")]);
    const versoes = metadados.versoes_dados.map((versao) => `v${versao}`).join(", ");
    porId("versao-dados").textContent = versoes
      ? `· Dados ${versoes}`
      : "· Versão dos dados indisponível";
    for (const [nome, secao] of [["relevancia", "relevancia"], ["categoria_final", "categorias"]]) {
      for (const { valor } of dados[secao].itens) {
        const opcao = elemento("option", valor);
        opcao.value = valor;
        formulario.elements[nome].append(opcao);
      }
    }
    painel = dados;
    mostrarPainel();
    await consultar();
  } catch (erro) {
    porId("estado").textContent = erro.message;
  }
}

iniciar();

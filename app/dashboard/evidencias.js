"use strict";

async function mostrarEvidencias() {
  const destino = porId("evidencias");
  const estado = porId("estado-evidencias");
  const estilos = {
    "Conferido no PDF": "conferido",
    "Aproximado": "aproximado",
    "Conflitante": "conflitante",
    "Indisponível": "indisponivel",
  };

  function status(item, linha) {
    if (!linha.status_validacao) return;
    const selo = elemento("span", linha.status_validacao);
    selo.className = `estado-cientifico ${estilos[linha.status_validacao] || ""}`;
    item.append(selo);
  }

  function notas(item, linha) {
    const origem = [linha.pagina && `p. ${linha.pagina}`, linha.tabela_figura].filter(Boolean).join(" · ");
    const texto = [linha.descricao, linha.observacoes, origem].filter(Boolean).join(" · ");
    if (texto) item.append(elemento("p", texto));
  }

  function lista(titulo, linhas, descrever, completar) {
    destino.append(elemento("h3", titulo));
    const itens = elemento("ul");
    itens.className = "barras";
    for (const linha of linhas) {
      const item = elemento("li", descrever(linha));
      status(item, linha);
      if (completar) completar(item, linha);
      itens.append(item);
    }
    destino.append(itens);
  }

  function grafico(titulo, linhas, rotulo, campo, unidade, mostrarNotas = false) {
    const valorDe = (l) => l[campo] ?? (campo === "frequencia_absoluta" ? l.frequencia_aproximada : null);
    const maximo = Math.max(1, ...linhas.map((linha) => valorDe(linha) ?? 0));
    lista(titulo, linhas, (linha) => {
      const valor = valorDe(linha);
      const prefixo = linha.frequencia_aproximada != null && linha[campo] == null ? "≈ " : "";
      const margem = prefixo && linha.incerteza_aproximada != null ? ` ± ${linha.incerteza_aproximada}` : "";
      const medida = valor == null ? "Sem valor numérico" : `${prefixo}${quantidade(valor)}${margem} ${unidade}`;
      const percentual = campo === "frequencia_absoluta" && linha.percentual != null ? ` · ${quantidade(linha.percentual)}%` : "";
      return `${rotulo(linha)} · ${medida}${percentual}`;
    }, (item, linha) => {
      const valor = valorDe(linha);
      if (valor != null) {
        const barra = elemento("meter");
        barra.max = maximo;
        barra.value = valor;
        barra.setAttribute("aria-label", rotulo(linha));
        item.append(barra);
      }
      if (mostrarNotas) notas(item, linha);
    });
  }

  try {
    const [dados, sabores, ingredientes] = await Promise.all([
      api("/evidencias/resumo"), api("/analises/comparacao-sabores"),
      api("/analises/comparacao-ingredientes"),
    ]);
    const estudo = dados.estudos[0];
    if (!estudo) {
      estado.textContent = "Sem estudos cadastrados nesta distribuição.";
      return;
    }
    const fonte = elemento("a", estudo.doi);
    fonte.href = estudo.fonte;
    destino.append(elemento("h3", estudo.titulo), elemento("p", estudo.referencia), fonte);
    destino.append(elemento("p", `${estudo.amostra} respostas válidas · ${estudo.respostas_iniciais} iniciais · ${estudo.excluidas} excluídas`));
    destino.append(elemento("p", estudo.observacoes));
    estado.textContent = "Resultados agregados conferidos no PDF";

    grafico("Sabores mencionados no estudo", sabores.itens, (l) => l.variavel, "frequencia_absoluta", "menções");
    grafico("Sabores identificados no escopo principal do catálogo", sabores.catalogo,
      (l) => l.valor, "quantidade", "produtos");
    lista("Comparação por sabor", sabores.itens,
      (l) => `${l.variavel}: ${l.frequencia_absoluta} menções · ${l.produtos_com_sabor_identificado} produtos`);
    destino.append(elemento("p", `${sabores.produtos_com_sabor} de ${sabores.total_produtos} produtos com sabor identificado. ${sabores.nota}`));

    for (const [titulo, linhas] of [
      ["Ingredientes funcionais mencionados", ingredientes.preferencias],
      ["Motivações", dados.secoes.motivacoes],
      ["Barreiras", dados.secoes.barreiras],
    ]) {
      grafico(titulo, linhas, (l) => l.variavel, "frequencia_absoluta", "menções", true);
    }
    for (const [campo, titulo] of Object.entries({
      microrganismos_identificados: "Microrganismos identificados",
      potenciais_prebioticos: "Ingredientes com potencial prebiótico",
      alegacoes_probioticas: "Status das alegações probióticas",
    })) {
      const dadosCatalogo = ingredientes.catalogo[campo];
      lista(titulo, dadosCatalogo.itens, (l) => `${l.valor}: ${l.quantidade} produtos`);
      destino.append(elemento("p", `${dadosCatalogo.ausentes} produtos sem informação no campo.`));
    }
    destino.append(elemento("p", ingredientes.nota));
    grafico("Classes do corpus textual", dados.secoes["classes-tematicas"], (l) => l.variavel, "percentual", "% do corpus");
    lista("Perfis das classes", dados.secoes["classes-tematicas"], (l) => `${l.categoria} · ${l.variavel}`, (item, linha) => {
      const detalhe = elemento("details");
      detalhe.append(elemento("summary", "Termos, perfil e implicações"));
      for (const [campo, titulo] of Object.entries({
        descricao: "Características", termos_associados: "Termos", necessidades: "Necessidades",
        preferencias: "Preferências", motivacoes: "Motivações", implicacoes_produto: "Implicações",
      })) {
        detalhe.append(elemento("p", `${titulo} · ${linha[campo]}`));
      }
      item.append(detalhe);
    });

    destino.append(elemento("h3", "Perfil demográfico"));
    for (const categoria of new Set(dados.secoes.demografia.map((l) => l.categoria))) {
      const linhas = dados.secoes.demografia.filter((l) => l.categoria === categoria);
      const texto = linhas.filter((l) => l.frequencia_absoluta != null);
      grafico(categoria, texto, (l) => l.variavel, "frequencia_absoluta", "participantes");
      const figura = linhas.filter((l) => l.frequencia_aproximada != null);
      if (figura.length) {
        grafico(`${categoria} · Figura 6E`, figura, (l) => l.variavel, "frequencia_absoluta", "participantes", true);
      }
    }
    for (const pagina of new Set(dados.secoes.habitos.map((l) => l.pagina))) {
      grafico(`Frequência de consumo · página ${pagina}`,
        dados.secoes.habitos.filter((l) => l.pagina === pagina), (l) => l.variavel,
        "frequencia_absoluta", "participantes", true);
    }
    lista("Limitações e inconsistências científicas", dados.secoes.limitacoes, (l) => l.variavel, notas);
  } catch (erro) {
    estado.textContent = `Evidências indisponíveis. ${erro.message}`;
  }
}

mostrarEvidencias();

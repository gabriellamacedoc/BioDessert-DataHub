(() => {
  const seletor = document.querySelector("#base-consolidada");
  const estado = document.querySelector("#estado-consolidado");
  const registros = document.querySelector("#registros-consolidados");
  const anterior = document.querySelector("#consolidado-anterior");
  const proximo = document.querySelector("#consolidado-proximo");
  const limite = 10;
  let offset = 0;
  let consulta = 0;
  let versao;
  const formatar = {
    ciencia: (r) => `${r.variavel}: ${r.valor} ${r.unidade} · ${r.autores} · ${r.localizador}${r.denominador == null ? " · denominador não informado" : ` · n = ${r.denominador}`}`,
    consumo: (r) => `${r.descricao}: ${r.registros} registros · ${r.pessoas} pessoas neste código`,
    catalogo: (r) => `${r.produto} · ${r.marca} · ${r.gtin || r.identificacao}`,
    mercado: (r) => `${r.produto} · R$ ${Number(r.preco).toFixed(2).replace(".", ",")} · ${r.disponibilidade}`,
    avaliacoes: (r) => `${r.categoria}: ${r.avaliacoes} avaliações · sabor ${r.sabor}, textura ${r.textura}, preço ${r.preco}, aceitação ${r.aceitacao}`,
  };

  async function dados(url) {
    const resposta = await fetch(url);
    if (!resposta.ok) throw new Error(`HTTP ${resposta.status}`);
    return resposta.json();
  }

  async function mostrar() {
    const atual = ++consulta;
    anterior.disabled = proximo.disabled = true;
    registros.replaceChildren();
    try {
      versao ??= await dados("/bases/resumo");
      const base = seletor.value;
      const pagina = await dados(`/bases/${base}?limite=${limite}&offset=${offset}`);
      if (atual !== consulta) return;
      estado.textContent = `${versao.versao} · ${pagina.total} registros disponíveis. ${versao.notas[base] || ""}`;
      for (const linha of pagina.itens) {
        const item = document.createElement("li");
        item.textContent = formatar[base](linha);
        const fonte = linha.fonte;
        if (fonte && /^https:\/\//.test(fonte)) {
          const link = document.createElement("a");
          link.href = fonte;
          link.textContent = "Fonte";
          item.append(" · ", link);
        }
        registros.append(item);
      }
      anterior.disabled = offset === 0;
      proximo.disabled = offset + limite >= pagina.total;
    } catch (erro) {
      if (atual === consulta) estado.textContent = `Bases consolidadas indisponíveis. ${erro.message}`;
    }
  }

  seletor.addEventListener("change", () => { offset = 0; mostrar(); });
  anterior.addEventListener("click", () => { offset -= limite; mostrar(); });
  proximo.addEventListener("click", () => { offset += limite; mostrar(); });
  mostrar();
})();

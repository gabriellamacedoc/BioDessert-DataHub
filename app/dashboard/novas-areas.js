import {frequencia,perfil,ordenar,percentual,medidasFreire,mapaCategorias,temas,normalizar} from "./analitica.js";

export function areas(h){
 const {api,base,ciencia,stats,release,real,msgDemo,link,fonte,cabe,box,tabela,detalhe,nota,kv,e,texto,num,externo,campo,seletor,form,saida,filtros,pager,dic,memo,contextoEstudo}=h;
 const interpretar=t=>`<div class="interpretacao"><strong>O que esse resultado nos mostra?</strong><p>${t}</p></div>`;
 const freire=()=>memo("freire-dados",()=>api("/evidencias/resumo"));
 const produtos=()=>memo("catalogo-completo",()=>api("/produtos/?limite=1000"));
 const tituloTema=(id,t)=>link("descobertas/"+id,t.nome);
 const definicoes=()=>`<dl class="definicoes">
 <div><dt>Mais encontrado</dt><dd>Frequência dentro do conjunto coletado, como um sabor em rótulos.</dd></div>
 <div><dt>Mais estudado</dt><dd>Quantidade de publicações ligadas a uma categoria registrada.</dd></div>
 <div><dt>Mais mencionado</dt><dd>Contagem de menções. Uma pessoa ou avaliação pode mencionar vários temas.</dd></div>
 <div><dt>Mais preferido</dt><dd>Escolha ou preferência medida em uma pesquisa, com a medida e a amostra daquela pesquisa.</dd></div>
 <div><dt>Consumo no recorte</dt><dd>Relatos de alimentos no primeiro recordatório analisado. A frequência é de linhas, não de preferência.</dd></div></dl>`;
 function ranking(titulo,items,{unidade,fonteId,recorte,explica,basePct=null,completo=null}){
  const linhas=ordenar(items), max=Math.max(1,...linhas.map(x=>x.quantidade));
  return box(titulo,`<p class="meta">${e(recorte)} · Fonte: ${fonte(fonteId)}</p>${linhas.length?pager(linhas,rs=>`<ol start="${linhas.indexOf(rs[0])+1}" class="ranking-lista">${rs.map(x=>{
   const pct=percentual(x.quantidade,basePct);
   return `<li><div><span>${e(x.valor)}</span><strong>${x.aprox?"≈ ":""}${num(x.quantidade)} ${e(unidade)}${pct==null?"":" · "+num(pct)+"%"}</strong></div>
   <meter aria-label="${e(x.valor)}" min="0" max="${max}" value="${x.quantidade}"></meter>${x.extra?`<small>${e(x.extra)}</small>`:""}</li>`;
  }).join("")}</ol>`,10):"<p>Nenhuma medida numérica comparável neste recorte.</p>"}${interpretar(explica)}${completo?`<p>${link(...completo)}</p>`:""}`);
 }
 async function inicio(){
  if(!await real())return cabe("Início")+msgDemo();
  const [s,fr,m]=await Promise.all([stats(),freire(),release()]);
  const sabores=medidasFreire(fr.secoes.sabores);
  const barreiras=medidasFreire(fr.secoes.barreiras,true);
  const encontrado=s.sabores.itens[0];
  const cards=[
   [`<strong>${texto(sabores[0]?.valor)} · ${num(sabores[0]?.quantidade)} menções</strong>`,"Em Freire et al., liderou as menções de sabor registradas. A medida descreve menções, sem denominador informado.","freire","preferencias"],
   [`<strong>${texto(barreiras[0]?.valor)} · ≈ ${num(barreiras[0]?.quantidade)} menções</strong>`,"Foi a barreira com maior contagem aproximada na figura de Freire et al. É uma pista para investigar preço, com base de cálculo não informada.","freire","barreiras"],
   [`<strong>${texto(encontrado?.valor)} · ${num(encontrado?.quantidade)} produtos</strong>`,`Sabor mais encontrado no catálogo, entre ${num(s.sabores.validos)} produtos com sabor identificado. A frequência descreve rótulos.`,"of","preferencias"]
  ];
  return `<section class="hero indicadores"><p class="eyebrow">Frente C · Consumo e Mercado</p><h1>BioDessert-DataHub</h1><p>O que os estudos, os rótulos e as ofertas revelam sobre produtos lácteos? Explore evidências para formular perguntas sobre sabor, ingredientes, aceitação e preço no desenvolvimento de alimentos funcionais.</p><div class="hero-acoes"><a class="action" href="#descobertas">Ver descobertas</a>${link("dados","Explorar o banco de dados")}</div></section>
  <section class="explorar"><h2>Principais descobertas</h2><div class="biblioteca">${cards.map(([t,d,f,p])=>`<article><h3>${t}</h3><p>${e(d)}</p><small>Fonte: ${fonte(f)} · ${f==="of"?link("produtos?indicador=sabores","Ver ranking dos rótulos"):tituloTema(p,temas[p])}</small></article>`).join("")}</div></section>
  <section class="explorar"><h2>Escopo das bases</h2><div class="dados-chave"><span>${num(s.total_produtos)} produtos · ${fonte("of")}</span><span>${num(m.contagens.ciencia.conferidos)} resultados · ${fonte("ciencia")}</span><span>${num(m.contagens.consumo.agregados_expostos)} agregados · ${fonte("nhanes")}</span></div></section>`;
 }
 async function descobertas(id){
  if(!await real())return cabe("Descobertas da pesquisa")+msgDemo();
  if(id==="mapa"){
   const a=await ciencia(), mapa=mapaCategorias(a);
   return cabe("Quais temas aparecem em mais publicações?","Mapa de evidências dos estudos com resultados na distribuição estável.","ciencia")+
    ranking("Publicações por tema registrado",mapa.map(x=>({...x,extra:`${x.resultados} resultados na categoria`})),{unidade:"publicações",fonteId:"ciencia",recorte:`${new Set(a.map(x=>x.estudo)).size} IDs de estudo e ${num(a.length)} resultados`,explica:"Cada estudo conta uma vez em cada categoria registrada. Pode contribuir para várias categorias. Frequência de estudo indica cobertura da evidência, sem medir aceitação.",completo:["pesquisas/explorar","Consultar os resultados científicos"]});
  }
  if(!id)return cabe("Descobertas da pesquisa","Comece por uma pergunta. Consulte a origem, o que foi medido e as lacunas antes de comparar resultados.")+
   `<div class="biblioteca">${Object.entries(temas).map(([k,t])=>`<article><p class="meta">${e(t.nome)}</p><h3>${link("descobertas/"+k,t.titulo)}</h3></article>`).join("")}</div>`+
   box("Como ler os rankings",definicoes())+link("descobertas/mapa","Ver mapa de evidências")+ " · "+link("pesquisas","Consultar biblioteca científica");
  if(!Object.hasOwn(temas,id))throw Error("Tema não encontrado.");
  const t=temas[id], [fr,cs]=await Promise.all([freire(),ciencia()]);
  const rs=cs.filter(r=>t.categoria.includes(r.categoria));
  const grupos=Map.groupBy(rs,r=>r.estudo);
  const f=fr.estudos[0], secoes=t.freire.map(k=>{
   const linhas=fr.secoes[k]||[];
   const total=linhas.length;
   const charts=[false,true].map(a=>{
    const itens=medidasFreire(linhas,a);
    if(!itens.length)return "";
    const maior=itens[0];
    return ranking(a?"Menções aproximadas":"Menções registradas",itens.map(x=>({...x,aprox:a,extra:[x.pagina!=null?"p. "+x.pagina:null,x.localizador,x.incerteza!=null?"incerteza ±"+x.incerteza:null].filter(Boolean).join(" · ")})),
     {unidade:"menções",fonteId:"freire",recorte:`${f.amostra} participantes no estudo · ${itens.length} de ${total} respostas temáticas com contagem neste conjunto · denominador de menções não informado`,
     explica:`${e(maior.valor)} apareceu com ${a?"cerca de ":""}${num(maior.quantidade)} menções. A frequência ajuda a selecionar temas para investigação, sem medir a proporção de consumidores ou a escolha de um produto.`,
     completo:["pesquisas/freire","Abrir estudo, temas e localizadores"]});
   }).join("");
   if(charts)return charts;
   return box("Freire et al. · "+e(k==="demografia"?"Perfil da amostra":k==="habitos"?"Frequência relatada":"Classes temáticas"),
    pager(linhas,xs=>tabela(["Categoria","Medida","Base da medida","Validação e origem"],xs.map(x=>[
    texto(x.variavel),x.percentual!=null?num(x.percentual)+"%"+(k==="classes-tematicas"?" do corpus":""):(x.frequencia_absoluta!=null?num(x.frequencia_absoluta)+" "+texto(x.unidade):"Sem medida publicada"),
    num(x.denominador),texto(x.status_validacao)+" · "+texto(x.tabela_figura)
   ])),10)+interpretar("Os registros descrevem a amostra ou o corpus do estudo de Freire et al. Os grupos de resultados têm bases distintas. A ficha apresenta as divergências e a origem de cada medida.")+link("pesquisas/freire","Consultar a publicação e seus limites"));
  }).join("");
  const rankingsEstudo=[
   id==="preferencias"&&{estudo:10,categoria:"preferência de textura",grupo:"positivo",etapa:"lista",estatistica:"percentual",unidade:"%",n:66,titulo:"Texturas associadas a preferência no estudo uruguaio",uso:"A lista livre do estudo descreve atributos lembrados por 66 participantes. O percentual vem da publicação e não foi convertido em contagem."},
   id==="barreiras"&&{estudo:31,categoria:"barreira",grupo:null,etapa:"principal",estatistica:"contagem",unidade:"pessoas",n:222,titulo:"Barreiras relatadas no estudo Lac Lélo",uso:"O estudo registra respostas da sua própria amostra. O ranking diferencia pessoas neste levantamento das menções aproximadas de Freire."}
  ].filter(Boolean).map(q=>{
   const grupo=rs.filter(r=>r.estudo===q.estudo&&r.categoria===q.categoria&&r.grupo===q.grupo&&r.etapa===q.etapa&&r.estatistica===q.estatistica&&r.unidade===q.unidade&&r.denominador===q.n);
   if(!grupo.length)return "";
   const maior=ordenar(grupo.map(r=>({valor:r.variavel,quantidade:r.valor})))[0];
   return ranking(q.titulo,grupo.map(r=>({valor:r.variavel,quantidade:r.valor,extra:r.localizador})),{
    unidade:q.unidade,fonteId:"ciencia",recorte:`${grupo[0].titulo} · n = ${q.n}`,basePct:q.unidade==="pessoas"?q.n:null,
    explica:`${e(maior.valor)} teve o maior valor registrado (${num(maior.quantidade)} ${e(q.unidade)}). ${e(q.uso)}`,
    completo:["pesquisas/"+q.estudo,"Abrir publicação e referência original"]
   });
  }).join("");
  const leituras=[...grupos].map(([id,rows])=>{
   const r=rows[0], opts=[...new Set(rows.map(x=>x.categoria))];
   return detalhe(e(r.titulo||"Estudo "+id),kv([
    ...contextoEstudo(id).filter(([k])=>["País","Ano","Amostra","Limitações"].includes(k)),
    ["Recorte do tema",`${num(rows.length)} resultados · ${e(opts.join(", "))}`],
    ["Medidas",[...new Set(rows.map(x=>x.estatistica+" · "+x.unidade))].map(e).join("; ")],
    ["Fonte",externo(r.fonte,r.doi||"Publicação original")]
   ])+pager(rows,xs=>tabela(["Pergunta, categoria ou variável","Grupo e etapa","Medida","Base e localizador"],xs.map(x=>[
    texto(x.variavel)+" · "+texto(x.categoria),texto(x.grupo)+" · "+texto(x.etapa),
    num(x.valor)+" "+texto(x.unidade)+" · "+texto(x.estatistica),
    "n: "+num(x.denominador)+" · escala: "+texto(x.escala)+" · "+texto(x.localizador)
   ])),8)+interpretar("Os valores acima correspondem a medidas deste estudo. A comparação exige mesma pergunta, instrumento, amostra e unidade. A consulta permite identificar a direção da medida e sua base sem combinar amostras.")+
    link("pesquisas/"+id,"Abrir ficha do estudo"));
  }).join("");
  const acoes={
   preferencias:link("produtos","Comparar sabores encontrados nos rótulos"),
   ingredientes:link("produtos","Ver ingredientes, microrganismos e alegações do catálogo"),
   habitos:link("consumo","Consultar o ranking NHANES e a situação da POF"),
   compra:link("mercado","Ver preços observados no varejo"),
   desenvolvimento:link("oportunidades","Consultar próximos passos de pesquisa")
  };
  return `<p class="trilha">${link("descobertas","Todas as perguntas")}</p>`+cabe(t.titulo,t.nome)+secoes+rankingsEstudo+
   (leituras?box("Resultados separados por publicação",`<p>${num(grupos.size)} publicações · ${num(rs.length)} resultados nas categorias do tema. Cada publicação mantém sua amostra. A proximidade na tela permite consultar métodos e medidas, sem declarar convergência sem evidência.</p><div class="comparar">${leituras}</div>`):"")+
   box("O que falta saber",`<p>${e(t.lacuna)}</p>${acoes[id]||""}`);
 }
 const rotulosTags={"en:dairy":"Lácteos (en:dairy)","en:milk":"Leite (en:milk)","en:added-sugar":"Açúcar adicionado (en:added-sugar)","en:plastic":"Plástico (en:plastic)","en:metal":"Metal (en:metal)"};
 const rankings={
  categorias:["Categorias comerciais",s=>s.categorias],
  marcas:["Marcas padronizadas",s=>s["ranking-marcas"]],
  sabores:["Sabores identificados",s=>s.sabores],
  ingredientes:["Ingredientes identificados nas tags",s=>s["ingredientes-identificados"]],
  alegacoes:["Alegação probiótica",s=>s.alegacoes.alegacao_probiotica],
  lactose:["Alegação sem lactose",s=>s.alegacoes.sem_lactose],
  microrganismos:["Microrganismos identificados",s=>s.microrganismos],
  prebioticos:["Ingredientes com potencial prebiótico",s=>s.prebioticos],
  embalagem:["Tipos de embalagem",(_,ps)=>frequencia(ps,"tipos_embalagem",true)],
  adocantes:["Adoçantes identificados",s=>s.adocantes],
  alergenicos:["Alergênicos",s=>s.alergenicos],
  qualidade:["Qualidade dos registros",s=>s.qualidade]
 };
 async function produtosMercado(){
  if(!await real())return cabe("Produtos e mercado")+msgDemo();
  return cabe("O que aparece nos rótulos e nas ofertas?","Conheça a frequência de características do catálogo e consulte os preços coletados no varejo.","of")+
   `<div class="atalho-editorial"><p>${link("catalogo","Catálogo e fichas")}</p><p>${link("nutricao","Composição nutricional")}</p><p>${link("mercado","Mercado e preços")}</p><p>${link("avaliacoes","Avaliações de consumidores")}</p></div>
   <section id="ranking-produtos"><h2>Mais encontrado no catálogo</h2>${form(seletor("escopo","Recorte",[["principal","Escopo principal"]])+seletor("indicador","Variável",Object.entries(rankings).map(([k,v])=>[k,v[0]])))}${saida}</section>`;
 }
 function ligarProdutos(){
  const el=document.querySelector("#ranking-produtos");if(!el)return;
  const indicadorUrl=new URLSearchParams(location.hash.split("?")[1]||"").get("indicador");
  if(indicadorUrl&&Object.hasOwn(rankings,indicadorUrl))el.querySelector("[name=indicador]").value=indicadorUrl;
  filtros(el,async({escopo,indicador})=>{
   const qs=escopo==="principal"?"?relevancia="+encodeURIComponent("Escopo principal"):"";
   const [s,ps]=await Promise.all([qs?api("/analises/estatisticas"+qs):stats(),produtos()]);
   const [titulo,calc]=rankings[indicador||"categorias"];
   const r=calc(s,qs?ps.filter(x=>x.relevancia_pesquisa==="Escopo principal"):ps);
   const itens=r.itens.map(x=>({...x,valor:Object.hasOwn(rotulosTags,x.valor)?rotulosTags[x.valor]:x.valor}));
   const maior=ordenar(itens)[0];
   return ranking(titulo,itens,{unidade:"produtos",fonteId:"of",basePct:r.validos,
    recorte:`${escopo?"Escopo principal":"Catálogo completo"} · ${num(s.total_produtos)} produtos · ${num(r.validos)} com informação · ${num(r.ausentes)} sem informação`,
    explica:maior?`${e(maior.valor)} é a categoria mais frequente neste campo, com ${num(maior.quantidade)} produtos. A porcentagem usa somente produtos com informação. Um produto pode contar em mais de uma categoria, dependendo do campo. As frequências descrevem o cadastro.`:"O conjunto selecionado não contém informação registrada para esta variável.",
    completo:["catalogo","Explorar produtos e fichas"]});
  });
 }
 async function rankingConsumo(){
  const linhas=await base("consumo");
  const total=linhas.reduce((n,x)=>n+x.registros,0);
  return ranking("Alimentos mais relatados no recorte",linhas.map(x=>({valor:x.descricao,quantidade:x.registros,extra:`${x.pessoas} pessoas neste código · ${num(x.gramas_media_amostral)} g por linha em média`})),{
   unidade:"linhas",fonteId:"nhanes",recorte:`${num(total)} linhas alimentares no recorte · ${linhas.length} códigos · EUA, 2017–2018`,basePct:total,
   explica:`O ranking conta linhas de alimentos no primeiro recordatório do recorte. A porcentagem usa ${num(total)} linhas, sem ponderação. Pessoas podem aparecer em mais de um código. O ranking não estima preferência ou consumo populacional.`,
   completo:["dados/consumo","Consultar todos os códigos e suas variáveis"]});
 }
 const bases={
  produtos:{nome:"Catálogo de produtos",fonte:"of",objeto:"produtos",grupo:"of",periodo:"26/11/2026 (UTC)",versao:"v2.1",unidade:"Produto único por código de barras"},
  ciencia:{nome:"Resultados científicos",fonte:"ciencia",objeto:"ciencia",grupo:"estavel",periodo:"Conforme a publicação",versao:"2026.11.27",unidade:"Resultado por estudo, etapa e medida"},
  consumo:{nome:"Consumo alimentar agregado",fonte:"nhanes",objeto:"consumo",grupo:"estavel",periodo:"2017–2018",versao:"2026.11.27",unidade:"Código alimentar USDA"},
  catalogo:{nome:"Catálogo complementar",fonte:"fabricantes",objeto:"catalogo",grupo:"estavel",periodo:"Novembro de 2026",versao:"2026.11.27",unidade:"Item por chave de origem"},
  mercado:{nome:"Ofertas comerciais",fonte:"varejo",objeto:"mercado",grupo:"estavel",periodo:"27/11/2026",versao:"2026.11.27",unidade:"Oferta por SKU e captura"},
  avaliacoes:{nome:"Avaliações agregadas",fonte:"amazon",objeto:"avaliacoes",grupo:"estavel",periodo:"Coleção Amazon Reviews 2023",versao:"2026.11.27",unidade:"Categoria de produto avaliado"}
 };
 const freireObjetos={estudos_cientificos:"estudos",perfil_demografico:"demografia",preferencias_sabores:"sabores",ingredientes_funcionais_preferidos:"ingredientes-funcionais",motivacoes_consumo:"motivacoes",barreiras_consumo:"barreiras",classes_tematicas:"classes-tematicas",habitos_consumo:"habitos",limitacoes_estudos:"limitacoes",evidencias_qualitativas:"qualitativas"};
 const freireNomes={estudos_cientificos:"Cadastro do estudo",perfil_demografico:"Perfil demográfico",preferencias_sabores:"Sabores mencionados",ingredientes_funcionais_preferidos:"Ingredientes funcionais",motivacoes_consumo:"Motivações",barreiras_consumo:"Barreiras",classes_tematicas:"Classes temáticas",habitos_consumo:"Hábitos de consumo",limitacoes_estudos:"Limitações",evidencias_qualitativas:"Achados qualitativos"};
 const basesFreire=Object.fromEntries(Object.keys(freireObjetos).map(obj=>["freire-"+obj,{nome:"Freire · "+freireNomes[obj],fonte:"freire",objeto:obj,grupo:"freire",periodo:"Publicação de 2026",versao:"Estudo histórico",unidade:"Registro da extração de Freire"}]));
 Object.assign(bases,basesFreire);
 const carregar=key=>memo("dados-"+key,async()=>{
  const b=bases[key];
  if(key==="produtos")return produtos();
  if(key==="ciencia")return ciencia();
  if(b.grupo!=="freire")return base(key);
  const f=await freire(),obj=freireObjetos[b.objeto];
  return obj==="estudos"?f.estudos:f.secoes[obj];
 });
 const porVariavel=(grupo,objeto)=>Object.keys(bases).find(k=>bases[k].grupo===grupo&&bases[k].objeto===objeto);
 const exibirValor=(v,k)=>{
  if(v==null||v==="")return "Não informado";
  if(k==="fonte"||k.startsWith("url_"))return typeof v==="string"&&v.startsWith("https://")?externo(v,v):texto(v);
  if(typeof v==="boolean")return v?"Sim":"Não";
  return typeof v==="number"?num(v):texto(v);
 };
 const chavesResumo={
  produtos:["nome","marca_padronizada","categoria_final"],
  ciencia:["titulo","variavel","valor","unidade"],
  consumo:["codigo_usda","descricao","registros","pessoas","gramas_media_amostral"],
  catalogo:["produto","marca","categoria","massa_g"],
  mercado:["produto","marca","preco","brl_100g","data_hora"],
  avaliacoes:["categoria","avaliacoes","produtos","sabor","textura","preco","aceitacao"]
 };
 const rotulos={id:"Identificador",titulo:"Publicação",variavel:"Variável",preco:"Preço",brl_100g:"R$ por 100 g",gramas_media_amostral:"Média em g/linha",codigo_usda:"Código USDA",pessoas:"Pessoas no código",massa_g:"Massa (g)",status_validacao:"Validação",localizador:"Localizador",marca_padronizada:"Marca",ano:"Ano",nome:"Nome",avaliacoes:"Avaliações"};
 const rotulo=k=>Object.hasOwn(rotulos,k)?rotulos[k]:k.replaceAll("_"," ").replace(/^./,x=>x.toUpperCase());
 const cabecalho=(id,k)=>id==="avaliacoes"&&["sabor","textura","preco","aceitacao"].includes(k)?"Menções · "+({sabor:"sabor",textura:"textura",preco:"preço",aceitacao:"aceitação"}[k]):rotulo(k);
 async function dados(id,item){
  if(!await real())return cabe("Banco de dados")+msgDemo();
  const [dd,m,s,f]=await Promise.all([dic(),release(),stats(),freire()]);
  const total=(key,b)=>{
   if(key==="produtos")return s.total_produtos;
   if(b.grupo==="freire"){const n=freireObjetos[b.objeto];return (n==="estudos"?f.estudos:f.secoes[n]).length;}
   const c=m.contagens[key];
   return c.registros??c.agregados_expostos??c.conferidos;
  };
  if(!id){
   const apresentar=rows=>tabela(["Base e finalidade","Registros","Campos","Unidade, período e versão","Fonte e situação"],rows.map(([k,b])=>[
    link("dados/"+k,b.nome)+"<br>"+e(b.grupo==="freire"?"Consultar a extração do estudo.":fontesCurta(k)),num(total(k,b)),
    num(dd.filter(x=>x.base===b.grupo&&x.tabela===b.objeto).length),e(b.unidade)+"<br>"+e(b.periodo)+" · "+e(b.versao),
    fonte(b.fonte)+"<br>"+e(b.grupo==="freire"?"Estados de revisão por linha":k==="produtos"?"Ativo · curadoria por produto":"Seleção estável")
   ]));
   return cabe("Banco de dados","Explore todas as linhas e campos que a API já disponibiliza. Cada conjunto tem sua própria unidade de observação.")+
    box("Catálogo e distribuição estável",apresentar(Object.entries(bases).filter(([,b])=>b.grupo!=="freire"))+
     interpretar("O total de 1.380 linhas da distribuição reúne cinco conjuntos. Ele não é um total de produtos ou de participantes. O catálogo v2.1 é uma base separada."))+
    box("Composição nutricional",`<p>${num(s.total_produtos)} produtos, com nutrientes e cobertura no catálogo v2.1. É uma visão do catálogo, sem duplicar seus registros.</p>${link("nutricao","Consultar a análise e as distribuições")}`)+
    detalhe("Tabelas do estudo histórico de Freire",apresentar(Object.entries(basesFreire)))+
    nota("Microdados, registros individuais de avaliações, arquivos de curadoria, hipóteses e estimativas da candidata POF permanecem locais.");
  }
  const b=Object.hasOwn(bases,id)?bases[id]:null;if(!b)throw Error("Base não encontrada.");
  const campos=dd.filter(x=>x.base===b.grupo&&x.tabela===b.objeto);
  const rows=await carregar(id);
  const nomes=campos.map(x=>x.nome);
  if(item!==undefined){
   const r=/^\d+$/.test(item)?rows[Number(item)-1]:null;
   if(!r)throw Error("Registro não encontrado nesta base.");
   return `<p class="trilha">${link("dados/"+id,b.nome)}</p>`+cabe("Registro "+item,b.unidade,b.fonte)+
    box("Campos autorizados",kv(campos.map(c=>[cabecalho(id,c.nome),exibirValor(r[c.nome],c.nome)])))+
    interpretar(`A ficha mostra uma linha de ${e(b.nome)}, com a unidade, a revisão e as limitações do conjunto. Campos ausentes foram preservados.`)+link("fontes/dicionario","Consultar definições das variáveis");
  }
  const op=chavesResumo[id]||["variavel","categoria","status_validacao"];
  const filtravel=op.find(k=>rows.some(x=>typeof x[k]==="string"));
  return `<p class="trilha">${link("dados","Banco de dados")}</p>`+cabe(b.nome,b.unidade+" · "+b.periodo+" · "+b.versao,b.fonte)+
   box("Cobertura do conjunto",`<p>${num(rows.length)} registros · ${num(campos.length)} campos. ${e(b.grupo==="freire"?"Estados de validação preservados por linha.":"Dados servidos na configuração estável.")}</p>`)+
   `<section id="dados-filtros" data-base="${id}">${form(campo("busca","Buscar nos campos disponíveis")+ (filtravel?seletor("recorte","Filtrar por "+rotulo(filtravel),[...new Set(rows.map(x=>x[filtravel]).filter(Boolean))].sort((a,b)=>a.localeCompare(b,"pt-BR"))):""))}${saida}</section>`+
   `<section id="perfil-filtros" data-base="${id}"><h2>O que há em cada variável?</h2>${form(seletor("campo","Variável",nomes.map(n=>[n,rotulo(n)])))}${saida}</section>`;
 }
 function fontesCurta(k){
  return {produtos:"Buscar rótulos e características.",ciencia:"Consultar medidas e fontes primárias.",consumo:"Explorar os alimentos relatados.",catalogo:"Identificar produtos e apresentações.",mercado:"Consultar preços e condições de captura.",avaliacoes:"Consultar temas mencionados por categoria."}[k];
 }
 const tipoCampo=(rows,n)=>rows.some(r=>typeof r[n]==="number")?"REAL":"TEXT";
 async function quadroPerfil(key,nome){
  const [rows,dd]=await Promise.all([carregar(key),dic()]);
  const b=bases[key], x=dd.find(o=>o.base===b.grupo&&o.tabela===b.objeto&&o.nome===nome);
  if(!x)return "<p>Selecione uma variável para calcular os indicadores.</p>";
  const a=key==="produtos"?(await stats()).inconsistencias.itens:[];
  const r=perfil(rows,nome,x.tipo||tipoCampo(rows,nome),a);
  return box(rotulo(nome),kv([
    ["Campo técnico",e(nome)],["O que significa",e(x.descricao)],["Tipo e unidade",texto(x.tipo)+" · "+texto(x.unidade)],
    ["Origem",fonte(b.fonte)],["Registros",num(r.total)],["Preenchidos",num(r.preenchidos)],["Válidos para o perfil",num(r.validos)],["Ausentes",num(r.ausentes)],
    ["Pendências sinalizadas",key==="produtos"?num(r.pendentes):"Sem classificação de pendência por variável"],
    ["Valores distintos",num(r.distintos)],["Cobertura válida",r.cobertura==null?"Não aplicável":num(r.cobertura)+"%"],
    ["Aplicação",e(key==="produtos"?"Avaliar disponibilidade do atributo no catálogo e selecionar recortes para comparação.":"Avaliar se o campo dá suporte a agrupamentos sem perder o contexto da fonte.")],
    ["Limitação","A validade do perfil mede presença, tipo quando numérico e pendências nutricionais conhecidas. Ela não substitui a validação científica ou bibliográfica."]
   ])+interpretar(`${num(r.validos)} de ${num(r.total)} registros atendem ao critério deste perfil. A frequência abaixo usa valores preenchidos, preserva zeros e mostra valores exatos, sem agrupar categorias por significado.`)+
   detalhe("Valores encontrados e suas frequências",pager(r.itens,rs=>tabela(["Valor encontrado","Registros","% dos preenchidos"],rs.map(y=>[
    exibirValor(y.valor,nome),num(y.quantidade),num(percentual(y.quantidade,r.preenchidos))+"%"
   ])),12)));
 }
 function ligarDados(){
  const el=document.querySelector("#dados-filtros"), p=document.querySelector("#perfil-filtros");
  if(!el)return;
  filtros(el,async({busca,recorte})=>{
   const id=el.dataset.base, rows=await carregar(id);
   const cols=chavesResumo[id]||["variavel","categoria","status_validacao"];
   const filtravel=cols.find(k=>rows.some(x=>typeof x[k]==="string"));
   const rs=rows.map((r,i)=>({r,i})).filter(({r})=>(!recorte||r[filtravel]===recorte)&&(!busca||Object.values(r).some(v=>normalizar(v).includes(normalizar(busca)))));
   return `<p role="status">${num(rs.length)} de ${num(rows.length)} registros</p>`+
    pager(rs,xs=>tabela([...cols.map(k=>cabecalho(id,k)),"Ficha"],xs.map(({r,i})=>[...cols.map(k=>exibirValor(r[k],k)),link("dados/"+id+"/"+(i+1),"Registro "+(i+1))])))+
    interpretar("A busca corresponde aos campos disponíveis e mantém o registro no conjunto de origem. A ficha permite consultar as unidades, fontes e valores ausentes.");
  });
  const campoUrl=new URLSearchParams(location.hash.split("?")[1]||"").get("campo");
  if(campoUrl)p.querySelector("[name=campo]").value=campoUrl;
  filtros(p,({campo})=>campo?quadroPerfil(p.dataset.base,campo):"<p>Selecione uma variável para ver cobertura, valores distintos e frequências.</p>");
 }
 return {inicio,descobertas,produtosMercado,ligarProdutos,dados,ligarDados,rankingConsumo,porVariavel,quadroPerfil};
}

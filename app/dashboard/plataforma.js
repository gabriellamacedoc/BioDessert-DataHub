import {areas as novasAreas} from "./novas-areas.js";
import {fontes, alertas, estudos as fichas} from "./fontes.js";

const grupos = {
  Início:{visao:"Início"},
  "Descobertas da pesquisa":{descobertas:"Perguntas da pesquisa",pesquisas:"Biblioteca científica",oportunidades:"Oportunidades e lacunas"},
  "Produtos e mercado":{produtos:"O que aparece no mercado",catalogo:"Catálogo de produtos",nutricao:"Composição nutricional",mercado:"Preços e ofertas",avaliacoes:"Avaliações dos consumidores"},
  "Banco de dados":{dados:"Inventário e consulta",consumo:"Consumo alimentar"},
  "Fontes e metodologia":{fontes:"Fontes de dados","fontes/dicionario":"Dicionário de variáveis",qualidade:"Qualidade e validação",historico:"Versões e histórico"}
};
const titulos=Object.assign({},...Object.values(grupos));
const $=(s,r=document)=>r.querySelector(s);
const main=$("#conteudo");
const fmt=new Intl.NumberFormat("pt-BR",{maximumFractionDigits:3});
const moeda=new Intl.NumberFormat("pt-BR",{style:"currency",currency:"BRL"});
const e=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]));
const texto=v=>v===null||v===undefined||v===""?"Não informado":e(v);
const num=v=>v===null||v===undefined?"Não informado":fmt.format(v);
const norma=v=>String(v??"").normalize("NFD").replace(/\p{Diacritic}/gu,"").trim().toLowerCase();
const link=(p,t)=>`<a href="#${e(p)}">${e(t)}</a>`;
const trilha=(p,t)=>`<p class="trilha">${link(p,t)} <span aria-hidden="true">/</span> Detalhes</p>`;
const paineis=(id,items)=>`<div class="abas" data-abas="${e(id)}"><div class="aba-controles" aria-label="Exibição">${items.map(([t],i)=>`<button type="button" data-aba="${i}" aria-pressed="${i===0}">${e(t)}</button>`).join("")}</div>${items.map(([,html],i)=>`<section data-aba-conteudo="${i}" ${i===0?"":"hidden"}>${html}</section>`).join("")}</div>`;
function ligarAbas(root){
 root.querySelectorAll("[data-abas]").forEach(el=>el.addEventListener("click",ev=>{
  const b=ev.target.closest("button[data-aba]");
  if(!b||b.closest("[data-abas]")!==el)return;
  for(const btn of el.querySelector(":scope > .aba-controles").children)btn.setAttribute("aria-pressed",String(btn===b));
  for(const painel of el.querySelectorAll(":scope > [data-aba-conteudo]"))painel.hidden=painel.dataset.abaConteudo!==b.dataset.aba;
 }));
}
const fonte=k=>link("fontes/"+k,fontes[k].titulo);
function externo(url,rotulo="Fonte original"){
  if(typeof url!=="string"||!/^https:\/\//i.test(url))return "Link original não informado";
  return `<a href="${e(url)}" target="_blank" rel="noopener noreferrer">${e(rotulo)}</a>`;
}
const badge=(t,alerta=false)=>`<span class="badge${alerta?" warning":""}">${e(t)}</span>`;
const cabe=(t,desc="",k)=>`<header><h1>${e(t)}</h1><p class="lead">${e(desc)}${k?` · ${fonte(k)}`:""}</p></header>`;
const nota=t=>`<p class="note">${e(t)}</p>`;
const box=(t,html)=>`<section class="box"><h2>${e(t)}</h2>${html}</section>`;
const kv=itens=>`<dl class="kv">${itens.map(([k,v])=>`<dt>${e(k)}</dt><dd>${v}</dd>`).join("")}</dl>`;
const tabela=(tit,linhas)=>linhas.length?`<p class="hint tablehint">Em telas estreitas, deslize a tabela para consultar todas as colunas.</p><div class="scroll" tabindex="0" role="region" aria-label="${e(tit.join(", "))}"><table><thead><tr>${tit.map(x=>`<th scope="col">${e(x)}</th>`).join("")}</tr></thead><tbody>${linhas.map(l=>`<tr>${l.map(x=>`<td>${x}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`:"<p role='status'>Nenhum resultado para este recorte.</p>";
const detalhe=(t,h)=>`<details class="record"><summary>${t}</summary>${h}</details>`;
const interpretar=t=>`<p class="interpretacao"><strong>O que esse resultado nos mostra?</strong><br>${e(t)}</p>`;
const campo=(n,l,t="search")=>`<label>${e(l)}<input type="${t}" name="${e(n)}"></label>`;
const seletor=(n,l,op)=>`<label>${e(l)}<select name="${e(n)}"><option value="">Todos</option>${op.map(x=>{const [v,t]=Array.isArray(x)?x:[x,x];return `<option value="${e(v)}">${e(t)}</option>`;}).join("")}</select></label>`;
const form=(h)=>`<form class="filters">${h}<button type="submit">Aplicar filtros</button><button type="reset">Limpar</button></form>`;
const saida="<div data-result role='region' aria-label='Resultados'></div>";
const params=obj=>new URLSearchParams(Object.entries(obj).filter(([,v])=>v!==""&&v!=null)).toString();
const dadosForm=f=>Object.fromEntries(new FormData(f));
function filtros(escopo,acao){
 const f=$("form",escopo);
 let atual=0;
 const run=()=>{
   const numero=++atual, r=$("[data-result]",escopo);
   r.innerHTML="<p role='status'>Carregando resultados…</p>";
   Promise.resolve().then(()=>acao(dadosForm(f))).then(html=>{
      if(numero===atual&&escopo.isConnected){r.innerHTML=html;bindPager(r);}
   }).catch(erro=>{if(numero===atual&&escopo.isConnected)r.innerHTML=`<p role="alert" class="error">${e(erro.message)}</p>`;});
 };
 f.addEventListener("submit",ev=>{ev.preventDefault();run();});
 f.addEventListener("reset",()=>setTimeout(run));
 run();
}
function pager(itens,render,n=15){
 const id="p"+(++pagerId);
 pagers.set(id,{itens,render,n});
 return `<div data-pager="${id}">${pagina(itens,render,n,0)}</div>`;
}
let pagerId=0;
const pagers=new Map();
function pagina(itens,render,n,p){
 const paginas=Math.ceil(itens.length/n),i=p*n;
 return render(itens.slice(i,i+n))+(paginas>1?`<nav class="pager" aria-label="Paginação"><button data-page="${p-1}" ${p===0?"disabled":""}>Anterior</button><span role="status">Página ${p+1} de ${paginas} · ${num(i+1)}–${num(Math.min(i+n,itens.length))} de ${num(itens.length)}</span><button data-page="${p+1}" ${p+1===paginas?"disabled":""}>Próxima</button></nav>`:`<p class="hint" role="status">${itens.length} registros exibidos</p>`);
}
function bindPager(raiz){
 raiz.querySelectorAll("[data-pager]").forEach(div=>{
   if(div.dataset.bound)return;
   div.dataset.bound="true";
   div.addEventListener("click",ev=>{
     const botao=ev.target.closest("[data-page]");
     if(!botao)return;
     const {itens,render,n}=pagers.get(div.dataset.pager);
     div.innerHTML=pagina(itens,render,n,Number(botao.dataset.page));
     div.querySelector(".pager button:not(:disabled)")?.focus();
   });
 });
}
async function api(url){
 const r=await fetch(url);
 if(!r.ok)throw Error(r.status===404?"Registro não encontrado.":`Consulta indisponível (HTTP ${r.status}). Tente novamente.`);
 return r.json();
}
const cache=new Map();
function memo(chave,fn){
 if(!cache.has(chave)) cache.set(chave,fn().catch(err=>{cache.delete(chave);throw err;}));
 return cache.get(chave);
}
async function base(nome,f={}){
 const consultar=(offset)=>api(`/bases/${nome}?${params({...f,limite:100,offset})}`);
 const primeira=await consultar(0);
 const seguintes=await Promise.all(Array.from({length:Math.max(0,Math.ceil(primeira.total/100)-1)},(_,i)=>consultar((i+1)*100)));
 return primeira.itens.concat(...seguintes.map(x=>x.itens));
}
const raiz=()=>memo("raiz",()=>api("/"));
const release=()=>memo("manifesto",()=>api("/bases/resumo"));
const ciencia=()=>memo("ciencia",()=>base("ciencia"));
const stats=()=>memo("stats",()=>api("/analises/estatisticas"));
const dic=()=>memo("dic",()=>api("./dicionario.json"));
const real=async()=>{const [r,m]=await Promise.all([raiz(),release()]);return r.versao_dados==="2.1"&&m.versao==="2026.11.27"&&m.estado==="estavel";};
const msgDemo=()=>nota("Ambiente sem a combinação estável homologada. Os totais de referência e os metadados históricos foram ocultados para evitar confusão com dados sintéticos ou de demonstração.");
const options=(rows,k)=>[...new Set(rows.map(r=>r[k]).filter(Boolean))].sort((a,b)=>String(a).localeCompare(String(b),"pt-BR"));
const retorno=(p,t)=>`<div class="navlinks">${link(p,t)}</div>`;
function barras(titulo,items,unidade,contexto){
 const max=Math.max(1,...items.map(x=>x[1]));
 return box(titulo,`<p class="meta">${contexto}</p><ul class="bars">${items.map(([k,v])=>`<li><label>${e(k)} <strong>${num(v)} ${e(unidade)}</strong></label><meter aria-label="${e(k)}" max="${max}" value="${v}"></meter></li>`).join("")}</ul>`);
}
const nutrientes={
 energia_kcal_100g:"Energia",proteinas_100g:"Proteínas",acucares_100g:"Açúcares totais",acucares_adicionados_100g:"Açúcares adicionados",gorduras_100g:"Gorduras totais",gorduras_saturadas_100g:"Gorduras saturadas",fibras_100g:"Fibras",calcio_100g:"Cálcio",sodio_100g:"Sódio",carboidratos_100g:"Carboidratos",sal_100g:"Sal",ferro_100g:"Ferro",potassio_100g:"Potássio",magnesio_100g:"Magnésio",vitamina_d_100g:"Vitamina D",vitamina_b12_100g:"Vitamina B12"
};
const referenciaN=k=>k==="energia_kcal_100g"?"kcal/100 g":"g/100 g";
const recortes=s=>seletor("relevancia","Relevância",s.relevancia.itens.map(r=>r.valor))+seletor("categoria_final","Categoria final",s.categorias.itens.map(r=>r.valor));
async function catalogo(id){
 if(!await real())return cabe("Catálogo de produtos")+msgDemo();
 if(id){
  if(!/^\d+$/.test(id))throw Error("Produto não encontrado.");
  const [p,dd]=await Promise.all([api("/produtos/"+id),dic()]);
  const gruposFicha={
   "Identificação":"id codigo_barras nome nome_generico marca marca_padronizada", "Classificação comercial":"categoria categoria_final categorias_tags categorias_coleta categoria_padronizada relevancia_pesquisa evidencia_classificacao",
   Ingredientes:"ingredientes ingredientes_estruturados ingredientes_tags origem_ingredientes alergenicos alergenicos_tags tracos_alergenicos aditivos", "Composição nutricional":Object.keys(nutrientes).join(" "),
   "Características funcionais":"alegacao_probiotica microrganismos_identificados culturas_bacterianas probioticos_mencionados prebioticos_mencionados ingredientes_potencial_prebiotico sem_lactose sem_gluten sem_adicao_acucar zero_acucar alto_teor_proteico organico sabores_declarados sabores_identificados sabores_padronizados textura_mencionada",
   Embalagem:"quantidade tamanho_porcao embalagem tipos_embalagem", "Fonte e rastreabilidade":"fonte url_produto data_extracao ultima_atualizacao licenca_base tipo_fonte metodo_enriquecimento versao_base",
   "Qualidade e validação":"completude qualidade_registro status_validacao_nutricional observacao_nutricional alerta_acucares_adicionados calcio_100g_original sodio_100g_original acucares_adicionados_100g_original"
  };
  const nome=k=>nutrientes[k]||k.replaceAll("_"," ");
  const formatar=(k,v)=>k.startsWith("url_")?externo(v):typeof v==="number"?num(v)+(nutrientes[k]?" "+referenciaN(k):""):texto(v);
  const usar=(ks)=>kv(ks.map(k=>[nome(k),formatar(k,p[k])]));
  const usados=Object.values(gruposFicha).join(" ").split(" ");
  const restantes=[...new Set([...dd.filter(x=>x.base==="of").map(x=>x.nome),...Object.keys(p)])].filter(k=>!usados.includes(k));
  return retorno("catalogo","Voltar ao catálogo")+cabe(p.nome||"Ficha de produto","Código de barras "+p.codigo_barras,"of")+
   nota("Campos de origem e valores analíticos são preservados. Classificação final, marca padronizada, relevância e validação são resultados da curadoria. Menção não identificada no rótulo não comprova ausência.")+
   paineis("produto",[
    ["Visão geral",usar((gruposFicha.Identificação+" "+gruposFicha["Classificação comercial"]).split(" "))],
    ...["Ingredientes","Composição nutricional","Características funcionais","Embalagem"].map(t=>[t,usar(gruposFicha[t].split(" "))]),
    ["Fonte e qualidade",usar((gruposFicha["Fonte e rastreabilidade"]+" "+gruposFicha["Qualidade e validação"]).split(" "))+detalhe("Demais variáveis",usar(restantes))]
   ]);
 }
 const s=await stats();
 const extras=[["nome","Nome"],["codigo","Código de barras exato"],["marca","Marca"],["categoria","Categoria de origem"],["sabor","Sabor"],["ingrediente","Ingrediente"],["microrganismo","Microrganismo"]];
 return cabe("Catálogo de produtos","Explore os 298 produtos do recorte brasileiro. O escopo principal reúne 269 itens priorizados para a pesquisa; a curadoria organiza os rótulos e sinaliza valores a conferir.","of")+
  `<section id="catalogo-filtros">${form(campo("busca","Buscar por nome, marca ou código de barras")+recortes(s)+campo("marca","Marca")+
 `<details class="avancados"><summary>Filtros avançados</summary><div class="filtros-internos">${extras.filter(x=>x[0]!=="marca").map(x=>campo(...x)).join("")+seletor("alegacao_probiotica","Alegação probiótica",[["true","Identificada"],["false","Não identificada"]])+seletor("validacao","Validação nutricional",["Sem alertas na triagem","Revisao necessaria","Validado por rotulo"])+seletor("ordem","Ordenar",["Nome","Marca","Categoria"])}</div></details>`)}${saida}</section>`+
  `<p class="meta">Base v2.1 · ${num(s["ranking-marcas"].itens.length)} marcas padronizadas no catálogo completo · ${fonte("of")}</p>`+
  nota("Os filtros desta página se aplicam apenas ao catálogo. A frequência das marcas descreve o cadastro. Alegação não identificada significa ausência de evidência no campo, sem confirmar ausência da propriedade.")+
  `<details class="record" id="ranking-catalogo"><summary>Explorar frequências no catálogo completo</summary><form class="filters">${seletor("metrica","Variável",["sabores","ranking-marcas","ingredientes-identificados","adocantes","microrganismos","prebioticos","alergenicos","qualidade"])}<button type="submit">Consultar</button></form>${saida}</details>`;
}
function ligarCatalogo(){
 const r=$("#catalogo-filtros");
 if(!r)return;
 filtros(r,async({codigo,ordem,busca,...f})=>{
  let itens;
  if(codigo){
   try{
    const produto=await api("/produtos/codigo/"+encodeURIComponent(codigo.trim()));
    const filtrados=await api("/produtos/?"+params({...f,limite:1000}));
    itens=filtrados.filter(x=>x.id===produto.id);
   }catch(err){if(err.message!=="Registro não encontrado.")throw err;itens=[];}
  }else itens=await api("/produtos/?"+params({...f,limite:1000}));
  if(busca){const q=norma(busca);itens=itens.filter(p=>[p.nome,p.marca,p.marca_padronizada,p.codigo_barras].some(v=>norma(v).includes(q)));}
  const k={Nome:"nome",Marca:"marca_padronizada",Categoria:"categoria_final"}[ordem];
  if(k)itens=[...itens].sort((a,b)=>String(a[k]??"").localeCompare(String(b[k]??""),"pt-BR"));
  return `<p class="resultado-total" role="status">${num(itens.length)} produtos encontrados</p>`+pager(itens,rows=>tabela(["Produto","Marca","Categoria","Embalagem","Curadoria"],rows.map(p=>[
    link("catalogo/"+p.id,p.nome||p.codigo_barras),texto(p.marca_padronizada),texto(p.categoria_final),texto(p.quantidade||p.embalagem),texto(p.status_validacao_nutricional)
  ])));
 });
 filtros($("#ranking-catalogo"),async({metrica})=>{
   const s=await stats(), a=s[metrica||"sabores"];
   return barras("Até 12 categorias mais frequentes",a.itens.slice(0,12).map(r=>[r.valor,r.quantidade]),"produtos",`Fonte: ${fonte("of")} · ${num(a.validos)} com informação · ${num(a.ausentes)} sem informação · Um produto pode ter mais de uma menção em campos multivalorados.`);
 });
}
async function nutricao(){
 if(!await real())return cabe("Composição nutricional")+msgDemo();
 const s=await stats();
 return cabe("Composição nutricional","Compare um nutriente de cada vez. Cobertura indica quantos produtos do recorte têm aquele valor. Um zero declarado é um valor; um campo ausente fica fora do cálculo.","of")+
  `<section id="nutricao-filtros">${form(recortes(s)+seletor("variavel","Nutriente para gráfico",Object.entries(nutrientes)))}${saida}</section>`+
  box("Qualidade nutricional",`<p>A média usa somente valores analíticos disponíveis. Valores brutos pendentes são preservados na ficha de produto e ficam de fora do cálculo.</p>${link("qualidade","Ver alertas de curadoria e critérios")}`);
}
function ligarNutricao(){
 const el=$("#nutricao-filtros");if(!el)return;
 filtros(el,async({variavel,...f})=>{
  const [s,produtos]=await Promise.all([
   api("/analises/estatisticas?"+params(f)),api("/produtos/?"+params({...f,limite:1000}))
  ]);
  const categoria=f.categoria_final||"todas as categorias",escopo=f.relevancia||"todas as relevâncias";
  const k=variavel||"proteinas_100g";
  const distrib=Map.groupBy(produtos.filter(x=>typeof x[k]==="number"),x=>x.categoria_final);
  const dist=[...distrib].filter(([,rs])=>rs.length>=5).map(([label,rs])=>[label,rs.map(x=>x[k]).sort((a,b)=>a-b)]);
  return `<p class="meta">Recorte: ${e(escopo)} · ${e(categoria)} · ${num(s.total_produtos)} produtos · Fonte: ${fonte("of")}</p>`+
   (dist.length?distribuicao(nutrientes[k],referenciaN(k),dist):"<p>Nenhuma categoria com pelo menos cinco valores para este gráfico.</p>")+detalhe("Consultar médias, unidades e cobertura de todos os nutrientes",tabela(["Indicador","Média","Unidade","Considerados","Válidos","Ausentes","Cobertura"],Object.entries(nutrientes).filter(([c])=>s.nutricao[c]).map(([c,n])=>{
    const a=s.nutricao[c];return [e(n),num(a.media),texto(a.unidade),num(s.total_produtos),num(a.validos),num(a.ausentes),s.total_produtos?num(a.validos*100/s.total_produtos)+"%":"Não aplicável"];
   })));
 });
}
function distribuicao(nome,unidade,dist){
 const q=(xs,p)=>{
  const i=(xs.length-1)*p,j=Math.floor(i);
  return xs[j]+(xs[Math.min(j+1,xs.length-1)]-xs[j])*(i-j);
 };
 const todos=dist.flatMap(([,xs])=>[xs[0],xs.at(-1)]);
 const min=Math.min(...todos),max=Math.max(...todos);
 const pos=v=>max===min?50:((v-min)/(max-min))*100;
 const linhas=dist.map(([label,xs])=>{
  const [a,b,c,d,f]=[0,.25,.5,.75,1].map(p=>q(xs,p));
  return `<li><strong>${texto(label)} · n = ${num(xs.length)}</strong>
   <div class="intervalo" aria-hidden="true"><span style="left:${pos(a)}%;width:${pos(f)-pos(a)}%"></span><b style="left:${pos(b)}%;width:${pos(d)-pos(b)}%"></b><i style="left:${pos(c)}%"></i></div>
   <small>Mín. ${num(a)} · Q1 ${num(b)} · Mediana ${num(c)} · Q3 ${num(d)} · Máx. ${num(f)} ${e(unidade)}</small></li>`;
 });
 return box("Distribuição de "+nome+" por categoria",
  `<p class="meta">Fonte: ${fonte("of")} · ${e(unidade)} · Pelo menos cinco produtos com valor disponível por categoria. Linha: mínimo a máximo. Caixa: primeiro a terceiro quartil. Marca: mediana. Quantis calculados por interpolação linear.</p><ul class="bars">${linhas.join("")}</ul>`+interpretar("A largura da faixa indica a dispersão dos valores analíticos na categoria. Os quartis ajudam a comparar grupos com a mesma unidade. A cobertura varia e as categorias não representam amostras de compra."));
}
function contextoEstudo(id){
 const f=Object.hasOwn(fichas,id)?fichas[id]:[];
 const campos=["Ano","País","Tipo","Objetivo","Método","Amostra","Limitações"];
 return campos.map((c,i)=>[c,texto(f[i])]);
}
function listaEstudos(cs){
 if(!cs.length)return "<p role='status'>Nenhuma publicação corresponde à busca.</p>";
 return `<div class="biblioteca">${cs.map(([id,rs])=>{
  const r=rs[0], f=fichas[id]||[];
  return `<article><p class="meta">${[f[0],f[1],f[2]].filter(Boolean).map(e).join(" · ")}</p>
  <h3>${link("pesquisas/"+id,r.titulo||"Estudo "+id)}</h3><p class="meta">${texto(r.autores)}</p>
  <p>${texto(f[3])}</p><p class="meta">Amostra: ${texto(f[5])} · ${num(rs.length)} resultados</p></article>`;
 }).join("")}</div>`;
}
function cienciaTabela(rows){
 return tabela(["Medida e estatística","Valor e unidade","Contexto da medida","Validação e referência"],rows.map(r=>[
  `<strong>${texto(r.variavel)}</strong><br>${texto(r.estatistica)}`,
  `${num(r.valor)} ${texto(r.unidade)}`,
  `Etapa: ${texto(r.etapa)}<br>Grupo: ${texto(r.grupo)}<br>Produto: ${texto(r.produto)}<br>Categoria: ${texto(r.categoria)}<br>Denominador: ${num(r.denominador)}<br>Escala: ${texto(r.escala)}`,
  `${badge("Conferido")}<br>${link("pesquisas/"+r.estudo,r.titulo||"Estudo "+r.estudo)}<br>${texto(r.localizador)}<br>${externo(r.fonte,r.doi||"Fonte original")}${r.nota?"<br>"+e(r.nota):""}`
 ]));
}
async function pesquisas(id){
 if(!await real())return cabe("Pesquisas científicas")+msgDemo();
 if(id==="freire")return freire();
 const cs=await ciencia();
 const estudos=Map.groupBy(cs,r=>r.estudo);
 if(!id){
  return cabe("Pesquisas científicas","Encontre publicações sobre consumo, aceitação e desenvolvimento de produtos lácteos. Cada ficha separa o que foi estudado, os dados extraídos e os limites da pesquisa.","ciencia")+
   `<div class="atalho-editorial"><div><h2>Freire et al. (2026)</h2><p>Percepções de consumidores brasileiros sobre iogurtes funcionais.</p></div>${link("pesquisas/freire","Abrir estudo em destaque")}</div>`+
   `<section id="biblioteca-filtros"><h2>Biblioteca de publicações</h2>${form(campo("busca","Buscar título, autor ou tema")+seletor("ano","Ano",options(Object.values(fichas).map(r=>({ano:r[0]})),"ano")))}${saida}</section>`+
   box("Exploração avançada",`<p>Pesquise na distribuição completa por medida ou unidade, preservando a origem de cada resultado.</p>${link("pesquisas/explorar","Explorar os "+num(cs.length)+" resultados")}`);
 }
 const avancada=id==="explorar";
 if(!avancada&&!estudos.has(Number(id)))throw Error("Estudo não encontrado na distribuição.");
 const rs=avancada?cs:estudos.get(Number(id)),r=rs[0];
 const explorador=`<section id="ciencia-filtros" data-estudo="${e(avancada?"":id)}">${form((avancada?seletor("estudo","Estudo",[...estudos].map(([i,x])=>[i,x[0].titulo])):"")+
 seletor("unidade","Unidade",options(rs,"unidade"))+campo("busca","Variável, produto ou grupo")+seletor("estatistica","Estatística",options(rs,"estatistica"))+seletor("categoria","Tema na fonte",options(rs,"categoria"))+
 (avancada?seletor("ano","Ano do estudo",options(Object.values(fichas).map(f=>({ano:f[0]})),"ano"))+seletor("pais","País ou recorte do estudo",options(Object.values(fichas).map(f=>({pais:f[1]})),"pais")):""))}${saida}</section>`;
 if(avancada)return trilha("pesquisas","Biblioteca")+cabe("Explorar resultados científicos","Consulte medidas individualmente. Amostras, métodos e escalas variam entre os estudos.","ciencia")+explorador+
  nota("A distribuição inclui resultados conferidos. A auditoria preserva 200 exclusões por comprovação insuficiente e 46 ressalvas fora desta lista.");
 const f=fichas[id]||[];
 const temas=options(rs,"categoria");
 const sintese=resumoCientifico(rs);
 return trilha("pesquisas","Biblioteca")+cabe(r.titulo||"Pesquisa científica",r.autores,"ciencia")+
  paineis("estudo",[
   ["Sobre o estudo",box("Ficha da pesquisa",kv([...contextoEstudo(id),["Produtos",texto(options(rs,"produto").join(", "))],["Etapas",texto(options(rs,"etapa").join(", "))]]))],
   ["Principais resultados",box("O que foi medido",`<p>${num(rs.length)} resultados conferidos. Temas disponíveis: ${texto(temas.join(", "))}.</p><p>${texto(f[3])} Os valores e denominadores de cada medida estão em Dados extraídos.</p>`+sintese+destaqueCientifico(rs))],
   ["Dados extraídos",explorador],
   ["Limitações e referências",box("Leitura e proveniência",kv([["Referência original",externo(r.fonte,r.doi||"Publicação original")],["Limitações",texto(f[6])],["Validação","Resultados conferidos na distribuição. Localizadores e ressalvas por linha ficam em Dados extraídos."]]))]
  ]);
}
function resumoCientifico(rows){
 const prioridades=["intenção de compra","disposição a pagar","barreira","preferência de textura","preferência","aceitação","sensorial","hábito","embalagem e rotulagem","demografia"];
 const categorias=[...new Set([...prioridades,...rows.map(x=>x.categoria)])];
 const medidas=categorias.map(c=>rows.find(r=>r.categoria===c&&r.denominador!=null)||rows.find(r=>r.categoria===c)).filter(Boolean).slice(0,3);
 return `<ul class="medidas-chave">${medidas.map(r=>`<li><strong>${texto(r.variavel)}</strong>: ${num(r.valor)} ${texto(r.unidade)} · ${texto(r.estatistica)}<br><small>Etapa: ${texto(r.etapa)} · Grupo: ${texto(r.grupo)} · Base: ${num(r.denominador)} · ${texto(r.localizador)} · ${externo(r.fonte,r.doi||"Fonte original")}</small></li>`).join("")}</ul>`+
  interpretar("São exemplos de até três temas deste estudo, selecionados pela relevância à Frente C e pela disponibilidade de denominador. Cada valor responde à pergunta da respectiva etapa. As diferenças de escala ou de população exigem consulta ao método antes de comparar.");
}
function destaqueCientifico(rs){
 const grupos=Map.groupBy(rs.filter(r=>r.unidade==="pessoas"&&r.estatistica==="contagem"&&r.denominador>0&&r.valor>=0&&r.valor<=r.denominador),
  r=>JSON.stringify([r.etapa,r.categoria,r.produto,r.grupo,r.estatistica,r.unidade,r.denominador,r.escala,r.fonte]));
 const grupo=[...grupos.values()].find(g=>g.length>=2&&g.length<=8&&new Set(g.map(r=>r.variavel)).size===g.length);
 if(!grupo)return "<p>As medidas disponíveis exigem o contexto individual da tabela. Consulte os resultados por etapa, unidade e escala.</p>";
 const r=grupo[0];
 return barras("Contagens na mesma etapa",grupo.map(x=>[x.variavel,x.valor]),"pessoas",`Etapa: ${texto(r.etapa)} · n = ${num(r.denominador)} · ${externo(r.fonte)} · ${grupo.map(x=>texto(x.localizador)).join(" · ")}`);
}
function ligarCiencia(){
 const biblioteca=$("#biblioteca-filtros");
 if(biblioteca)filtros(biblioteca,async({busca,ano})=>{
   const grupos=Map.groupBy(await ciencia(),r=>r.estudo);
   const rows=[...grupos].filter(([id,rs])=>{
    const r=rs[0], f=fichas[id]||[];
    return (!ano||String(f[0])===ano)&&norma([r.titulo,r.autores,f[0],f[2],f[3],...options(rs,"categoria")].join(" ")).includes(norma(busca));
   });
   return `<p class="meta" role="status">${num(rows.length)} publicações encontradas</p>`+pager(rows,listaEstudos,6);
 });
 const el=$("#ciencia-filtros");
 if(!el)return;
 filtros(el,async({estudo,unidade,busca,estatistica,categoria,ano,pais})=>{
  const id=el.dataset.estudo||estudo;
  const rows=id||unidade?await base("ciencia",{estudo:id,unidade}):await ciencia();
  return pager(rows.filter(r=>(!busca||norma([r.variavel,r.grupo,r.produto].join(" ")).includes(norma(busca)))&&(!estatistica||r.estatistica===estatistica)&&(!categoria||r.categoria===categoria)&&(!ano||String(fichas[r.estudo]?.[0])===ano)&&(!pais||fichas[r.estudo]?.[1]===pais)),cienciaTabela,12);
 });
}
const nomesFreire={demografia:"Perfil sociodemográfico",sabores:"Sabores mencionados","ingredientes-funcionais":"Ingredientes funcionais",motivacoes:"Motivações",barreiras:"Barreiras","classes-tematicas":"Classes temáticas",habitos:"Hábitos de consumo",limitacoes:"Limitações",qualitativas:"Achados qualitativos"};
async function freire(){
 const [f,sabores]=await Promise.all([api("/evidencias/resumo"),api("/analises/comparacao-sabores")]);
 const p=f.estudos[0];
 if(!p)return cabe("Freire et al. (2026)")+nota("Estudo indisponível nesta configuração.");
 const temas=Object.entries(nomesFreire).map(([k,t])=>{
  const rows=f.secoes[k]||[];
  return [t,tabela(["Resultado","Medida e unidade","Denominador","Validação e localizador"],rows.map(x=>[
    `${texto(x.variavel)}${x.descricao?"<br>"+e(x.descricao):""}${["termos_associados","necessidades","preferencias","motivacoes","implicacoes_produto"].filter(c=>x[c]).map(c=>"<br>"+e(c.replaceAll("_"," "))+": "+e(x[c])).join("")}`,
    [x.frequencia_absoluta==null?null:`${num(x.frequencia_absoluta)} ${texto(x.unidade)}`,x.frequencia_aproximada==null?null:`≈ ${num(x.frequencia_aproximada)} ${texto(x.unidade)}${x.incerteza_aproximada==null?"":" (± "+num(x.incerteza_aproximada)+")"}`,x.percentual==null?null:`${num(x.percentual)}%${k==="classes-tematicas"?" do corpus":""}`].filter(Boolean).join("<br>")||"Sem medida numérica",
    x.denominador==null?(x.percentual!=null?"Não informado":"Não registrado") :num(x.denominador),
    `${badge(x.status_validacao||"Não informado",x.status_validacao!=="Conferido no PDF")}<br>${x.pagina!=null?"p. "+e(x.pagina)+" · ":""}${texto(x.tabela_figura)}<br>${texto(x.observacoes)}<br>${externo(x.fonte||p.fonte)}`
  ]))];
 });
 const sobre=box("Quem participou e o que foi investigado",kv([
  ["Objetivo","Compreender percepções de consumidores para orientar o desenvolvimento de iogurtes funcionais."],
  ["Recrutamento","Levantamento online por bola de neve, no Brasil."],["Amostra",`${num(p.amostra)} participantes válidos de ${num(p.respostas_iniciais)} respostas iniciais`],
  ["Método",texto(p.metodologia)],["Unidades","8 classes temáticas do corpus; 84 registros extraídos, incluindo o cadastro do estudo e resultados agregados ou qualitativos"],
  ["Relação com a Frente C","Os temas ajudam a formular perguntas sobre sabor, ingredientes, motivações e barreiras de consumo."]
 ]));
 const conflito=nota("A amostra não representa o Brasil. Para frequência superior a três vezes por semana, foram registrados 107 participantes na p. 2 e 31 na p. 9. Texto e Figura 6E também divergem em escolaridade.");
 const exploracao=paineis("temas-freire",temas.map(([t,h])=>[
  t,(t==="Hábitos de consumo"||t==="Perfil sociodemográfico"?conflito:"")+
  (t==="Sabores mencionados"?barras("Sabores mencionados",sabores.itens.map(x=>[x.variavel,x.frequencia_absoluta]),"menções",`Fonte: ${fonte("freire")} · Denominador de menções não informado.`)+
   detalhe("Comparação descritiva com produtos cadastrados",barras("Sabores de produtos no catálogo",sabores.catalogo.slice(0,12).map(x=>[x.valor,x.quantidade]),"produtos",`Fonte: ${fonte("of")} · Até 12 itens. ${num(sabores.produtos_com_sabor)} de ${num(sabores.total_produtos)} produtos com sabor identificado.`)+nota(sabores.nota)):"")+h
 ]));
 return trilha("pesquisas","Biblioteca")+cabe(p.titulo,p.referencia,"freire")+paineis("freire",[
  ["Sobre o estudo",sobre],["Resultados por tema",exploracao],["Limitações e referência",conflito+box("Referência original",externo(p.fonte,p.doi)+`<p>${texto(p.observacoes)}</p>`)]
 ]);
}
async function consumo(){
 if(!await real())return cabe("Consumo alimentar")+msgDemo();
 const [rs,m]=await Promise.all([base("consumo"),release()]),c=m.contagens.consumo;
 const pof=`<p>Pesquisa do IBGE sobre consumo e orçamento das famílias brasileiras. A edição de 2017–2018 pode apoiar estudos de consumo e aquisição por domínio.</p><p>${badge("Candidata local")} · ${fonte("pof")}</p>`+
  detalhe("Método e situação",`<p>${e(fontes.pof.metodo)} ${e(fontes.pof.unidade)}. ${e(fontes.pof.limite)} ${e(fontes.pof.acesso)}</p>`);
 const nhanes=`<p>Um recordatório é o relato dos alimentos consumidos nas 24 horas anteriores. Neste recorte, ${num(c.pessoas)} pessoas geraram ${num(c.registros_individuais_validados)} linhas de alimentos. Elas foram agrupadas em ${num(rs.length)} códigos USDA.</p><p>${fonte("nhanes")} · ciclo 2017–2018</p>`+
   detalhe("Consultar alimentos agregados",nota(fontes.nhanes.limite)+`<section id="consumo-filtros">${form(campo("busca","Código USDA ou alimento")+seletor("ordem","Ordenar",["Alimento","Registros","Média em gramas"]))}${saida}</section>`);
 return cabe("Consumo alimentar","Conheça duas pesquisas de países diferentes. A plataforma oferece os agregados do NHANES e apresenta a POF como fonte candidata.")+
  `<div class="dois-paineis">${box("Brasil · POF / IBGE",pof)}${box("Estados Unidos · NHANES",nhanes)}</div>`+await novas.rankingConsumo();
}
function ligarConsumo(){
 const el=$("#consumo-filtros");if(!el)return;
 filtros(el,async({busca,ordem})=>{
  const rs=(await memo("consumo",()=>base("consumo"))).filter(x=>norma(x.codigo_usda+" "+x.descricao).includes(norma(busca)));
  if(ordem==="Alimento")rs.sort((a,b)=>a.descricao.localeCompare(b.descricao,"pt-BR"));
  if(ordem==="Registros")rs.sort((a,b)=>b.registros-a.registros);
  if(ordem==="Média em gramas")rs.sort((a,b)=>b.gramas_media_amostral-a.gramas_media_amostral);
  return pager(rs,rows=>tabela(["USDA","Alimento","Registros","Pessoas no código","Média por linha","Fonte e ciclo"],rows.map(x=>[
   texto(x.codigo_usda),texto(x.descricao),num(x.registros),num(x.pessoas),num(x.gramas_media_amostral)+" g/linha",fonte("nhanes")+" · 2017–2018"+(x.fonte?" · "+externo(x.fonte):"")
  ])),12);
 });
}
async function mercado(){
 if(!await real())return cabe("Mercado e preços")+msgDemo();
 const [cat,p]=await Promise.all([base("catalogo"),base("mercado")]);
 const massa=p.filter(x=>x.brl_100g!=null&&x.massa_g>0);
 return cabe("Mercado e preços","Recife, 27/11/2026 · uma rede de varejo online · distribuição 2026.11.27.","varejo")+
  nota(fontes.varejo.limite)+
  paineis("mercado",[["Ofertas estáveis",box("Ofertas estáveis",tabela(["Produto e marca","Preço da oferta","Apresentação","Preço normalizado","Captura e validação"],p.map(x=>{
   const y=cat.find(c=>x.gtin&&c.gtin===x.gtin)||cat.find(c=>c.produto===x.produto&&norma(c.marca)===norma(x.marca)&&c.massa_g===x.massa_g);
   return [`<strong>${texto(x.produto)}</strong><br>${texto(x.marca)} · Categoria: ${texto(y?.categoria)}`,x.preco==null?"Não informado":moeda.format(x.preco)+" · "+texto(x.tipo_preco),
    num(x.massa_g)+" g",x.brl_100g==null?"Não aplicável":moeda.format(x.brl_100g)+"/100 g",
    `${texto(x.estabelecimento)} · ${texto(x.localizacao)}<br>${data(x.data_hora)}<br>${texto(x.disponibilidade)}<br>${badge("Incluída na distribuição estável")} · ${externo(x.fonte)}`];
  })))+
  detalhe("Comparar preços por 100 g",barras("Preços por 100 g na captura",massa.map(x=>[x.produto,x.brl_100g]),"BRL/100 g",`Fonte: ${fonte("varejo")} · ${massa.length} ofertas com massa. Comparação descritiva por massa, em uma rede e data.`)+interpretar("O preço por 100 g coloca ofertas de embalagens com massas distintas na mesma unidade. O intervalo observado vale para a rede e a data da captura; não representa o preço médio nacional."))],
  ["Catálogo complementar",box("Catálogo complementar",tabela(["Produto","Marca","Categoria","Massa","Identificação e fonte"],cat.map(x=>[
   texto(x.produto),texto(x.marca),texto(x.categoria),num(x.massa_g)+" g",texto(x.gtin||x.identificacao)+" · "+externo(x.fonte)
  ])))],
  ["Histórico local",box("Outros contextos de mercado",`<p>O ${link("catalogo","catálogo Open Food Facts")} reúne rótulos e cadastros de produtos em outra base. A candidata local tem 30 observações históricas, incluindo 23 ofertas do piloto. As linhas locais deste piloto permanecem reservadas.</p>${fonte("local")}`)]]);
}
function data(v){
 if(!v)return "Data não informada";
 const dia=String(v).match(/^(\d{4})-(\d{2})-(\d{2})/);
 if(!dia)return texto(v);
 return `${dia[3]}/${dia[2]}/${dia[1]}`;
}
async function avaliacoes(){
 if(!await real())return cabe("Avaliações de consumidores")+msgDemo();
 const [rs,m]=await Promise.all([base("avaliacoes"),release()]);
 const c=m.contagens.avaliacoes;
 return cabe("Avaliações de consumidores",`A amostra de origem reúne ${num(c.registros_validados)} avaliações de ${num(c.produtos)} produtos. A consulta reúne contagens em ${num(rs.length)} categorias.`,"amazon")+
  nota("Uma menção indica que um tema apareceu no texto. Uma avaliação pode mencionar vários temas; os dados disponíveis não indicam se o comentário foi favorável ou desfavorável.")+
  paineis("avaliacoes",rs.map(x=>[x.categoria,barras("Temas mencionados · "+x.categoria,
    [["Sabor",x.sabor],["Textura",x.textura],["Preço",x.preco],["Aceitação",x.aceitacao]],"menções",
    `${num(x.avaliacoes)} avaliações no denominador · ${num(x.produtos)} produtos · Fonte: ${fonte("amazon")}`)+interpretar("As barras mostram quantas avaliações da categoria mencionaram cada tema. Uma avaliação pode entrar em mais de uma barra; o resultado ajuda a identificar assuntos para investigar, sem medir satisfação.")]))+
  detalhe("Como os temas foram identificados",`<p>${e(fontes.amazon.metodo)} ${e(fontes.amazon.limite)} ${e(fontes.amazon.acesso)}</p>`);
}
async function oportunidades(){
 if(!await real())return cabe("Oportunidades de desenvolvimento")+msgDemo();
 const [dados,fr]=await Promise.all([ciencia(),api("/evidencias/resumo")]);
 const grupos=[
  ["Sabores, textura e aceitação",dados.filter(r=>["sensorial","descritor sensorial","preferência de textura","aceitação"].includes(r.categoria)).length,fr.secoes.sabores.length,"preferencias","Testar formulações com a mesma escala sensorial e registrar amostra e contexto."],
  ["Ingredientes e funcionalidade",0,fr.secoes["ingredientes-funcionais"].length,"ingredientes","Investigar conhecimento do consumidor e separar alegação de efeito comprovado."],
  ["Preço, embalagem e compra",dados.filter(r=>["preço","disposição a pagar","embalagem e rotulagem","intenção de compra"].includes(r.categoria)).length,0,"compra","Planejar um recorte comparável de lojas e uma medida própria de intenção ou disposição a pagar."]
 ];
 return cabe("Oportunidades de desenvolvimento","As evidências ajudam a escolher perguntas para testes futuros. Cada linha aponta ao material disponível e ao próximo passo proposto.","local")+
  grupos.map(([t,c,f,tema,passo])=>box(t,`<p>${num(c)} resultados no recorte de categorias consolidadas · ${num(f)} registros temáticos de Freire neste recorte. ${link("descobertas/"+tema,"Ver evidências e fontes")}</p><p>${e(passo)}</p>`)).join("")+
  `<div class="biblioteca"><article><h2>Experiência sensorial</h2><p>Explore ${link("pesquisas","estudos de sabores, textura e aceitação")} para entender os métodos usados e formular novas perguntas.</p></article>
  <article><h2>Composição e ingredientes</h2><p>Consulte ${link("nutricao","os dados de composição")} e investigue redução de açúcar, ingredientes funcionais e alegações.</p></article>
  <article><h2>Compra e apresentação</h2><p>Use ${link("mercado","preços e apresentações do varejo")} para contextualizar investigações sobre embalagem, preço e intenção de compra.</p></article></div>`+
  box("Hipóteses em revisão",`<p>Há 9 hipóteses, 8 protocolos e 16 fundamentos registrados localmente. A divulgação do conteúdo depende de revisão editorial.</p>`+
   detalhe("O que uma ficha de hipótese deve conter","<p>Pergunta, população-alvo, evidências, contrapontos, limites, protocolo e situação da validação.</p>"));
}
async function central(id){
 if(!await real())return cabe("Fontes de dados")+msgDemo();
 if(id==="dicionario"){
  const dd=await dic();
  return retorno("fontes","Voltar às fontes")+cabe("Dicionário de dados","Variáveis das bases autorizadas. Cobertura medida no snapshot de referência de 29/11/2026.")+
   `<section id="dicionario-filtros">${form(campo("busca","Nome ou descrição")+seletor("base","Base",[["of","Catálogo v2.1"],["freire","Freire"],["estavel","Distribuição estável"]])+seletor("tabela","Categoria ou tabela",options(dd,"tabela")))}${saida}</section>`;
 }
 if(id){
  const x=Object.hasOwn(fontes,id)?fontes[id]:null;if(!x)throw Error("Fonte não encontrada.");
  return retorno("fontes","Voltar às fontes")+cabe(x.titulo,x.grupo)+box("Ficha da fonte",kv([
   ["Situação",badge(x.estado)],["País ou região",e(x.regiao)],["Período",e(x.periodo)],["Unidade e cobertura",e(x.unidade)],
   ["Método e inclusão",e(x.metodo)],["Variáveis",e(x.campos)],["Limitações",e(x.limite)],["Acesso e redistribuição",e(x.acesso)],
   ["Origem",x.url?externo(x.url):"Referências específicas nas fichas de estudos, produtos ou ofertas."],
   ["Usada em",x.paginas.map(p=>link(p,titulos[p])).join(" · ")]
  ]));
 }
 const grupos=Map.groupBy(Object.entries(fontes),([k,f])=>["fabricantes","varejo"].includes(k)?"Fabricantes e varejistas":f.grupo);
 return cabe("Fontes de dados","Consulte a origem, a unidade de observação, o período e as condições de uso dos dados.")+
  retorno("fontes/dicionario","Pesquisar no dicionário de dados")+
  [...grupos].map(([g,rs])=>`<section class="grupo-fonte"><h2>${e(g)}</h2><div class="biblioteca">${rs.map(([k,x])=>`<article><h3>${fonte(k)}</h3><p class="meta">${e(x.regiao)} · ${e(x.periodo)}</p><p>${e(x.unidade)}</p><p class="meta">Usada em: ${x.paginas.map(p=>link(p,titulos[p])).join(" · ")}</p></article>`).join("")}</div></section>`).join("");
}
function ligarDicionario(){
 const el=$("#dicionario-filtros");
 if(!el)return;
 filtros(el,async({busca,base,tabela:objeto})=>{
  const rs=(await dic()).filter(x=>(!base||x.base===base)&&(!objeto||x.tabela===objeto)&&norma(x.nome+" "+x.descricao+" "+x.tabela).includes(norma(busca)));
  const origem=x=>x.base!=="estavel"?x.base:({ciencia:"ciencia",mercado:"varejo",catalogo:"fabricantes",consumo:"nhanes",avaliacoes:"amazon"}[x.tabela]||"ciencia");
  return pager(rs,rows=>rows.length?`<div class="biblioteca">${rows.map(x=>`<article><h3>${e(x.nome.replaceAll("_"," "))}</h3><p>${e(x.descricao)}</p><p class="meta">${e(x.unidade)} · ${fonte(origem(x))}</p>${
    detalhe("Detalhes da variável",kv([["Campo original",e(x.nome)],["Tabela",e(x.tabela)],["Tipo",e(x.tipo)],["Cobertura",num(x.cobertura)+"% · "+num(x.validos)+" válidos · "+num(x.ausentes)+" ausentes"],["Limitações",e(fontes[origem(x)].limite)]]))+(novas.porVariavel(x.base,x.tabela)?`<p>${link("dados/"+novas.porVariavel(x.base,x.tabela)+"?campo="+encodeURIComponent(x.nome),"Calcular valores distintos e frequências")}</p>`:"")
  }</article>`).join("")}</div>`:"<p role='status'>Nenhuma variável encontrada.</p>",12);
 });
}
async function qualidade(){
 if(!await real())return cabe("Qualidade e validação")+msgDemo();
 const [s,cs,dd,prods]=await Promise.all([stats(),ciencia(),dic(),api("/produtos/?limite=1000")]);
 const percentuais=cs.filter(x=>x.unidade==="%");
 const nulos=percentuais.filter(x=>x.denominador==null).length;
 const porCodigo=new Map(prods.map(x=>[x.codigo_barras,x]));
 const corrigidos=[["7898571520552","Yorgus Grego Coco","calcio_100g"],["7891000244265","Nestlé Morango","sodio_100g"]];
 const linhas=(itens)=>itens.map(([cod,n,k,motivo])=>{
  const p=porCodigo.get(cod);
  return [p?link("catalogo/"+p.id,n):e(n),e(nutrientes[k]),p?.[k+"_original"]==null?"Não informado":num(p[k+"_original"])+" · unidade original a conferir",p?.[k]==null?"Ausente / pendente":num(p[k])+" "+referenciaN(k),texto(motivo)];
 });
 return cabe("Qualidade e validação","Cobertura e decisões de curadoria do snapshot ativo.")+
  paineis("qualidade",[["Qualidade geral",box("Catálogo comercial",kv([
    ["Integridade SQLite","Verificada na auditoria de 29/11/2026. Verificações de integridade e chaves estrangeiras aprovadas."],
    ["Identificação",`${num(prods.length)} produtos · ${num(new Set(prods.map(p=>p.codigo_barras)).size)} códigos de barras distintos`],
    ["Completude média",num(s["completude-detalhada"].registros.media)+"% no snapshot"],
    ["Campos essenciais","Nome, marca, categoria, ingredientes, quantidade, energia, proteínas, açúcares totais e gorduras totais."],
    ["Fonte e método",fonte("of")+" · Preserva o original e usa valores analíticos para as médias."]
  ]))+nota("Os resultados científicos da distribuição foram conferidos. A pesquisa de Freire tem conflitos preservados sobre frequência e escolaridade.")],
  ["Pontos que exigem atenção",box("Alertas nutricionais pendentes",tabela(["Produto","Campo","Valor no bruto","Valor analítico","Motivo"],linhas(alertas)))+
  box("Correções concluídas",tabela(["Produto","Campo","Valor no bruto","Valor analítico","Situação"],linhas(corrigidos.map(xs=>[...xs,"Conferido no rótulo; correção da unidade ou do valor."]))))+
  box("Qualidade científica",`<p>${num(percentuais.length)} resultados percentuais, dos quais ${num(nulos)} sem base de cálculo registrada para o percentual. Confira o localizador e a escala antes de comparar. Algumas medidas não requerem denominador.</p>${fonte("ciencia")} · ${link("pesquisas/freire","Ler as divergências de Freire")}`)],
  ["Detalhes técnicos",box("Cobertura das variáveis",pager(dd.filter(x=>x.base==="of"),rows=>tabela(["Variável","Preenchidos","Ausentes","Cobertura"],rows.map(x=>[
   e(x.nome),num(x.validos),num(x.ausentes),num(x.cobertura)+"%"
  ])))+retorno("fontes/dicionario","Abrir dicionário de dados"))]]);
}
async function historico(){
 const [r,m]=await Promise.all([raiz(),release()]);
 if(!await real())return cabe("Versões e histórico")+msgDemo();
 return cabe("Versões e histórico","Evolução do serviço, do catálogo e das bases de pesquisa.")+
 box("Componentes ativos",tabela(["Componente","Versão","Situação"],[
  ["API",e(r.versao),badge("Ativa")],["Catálogo comercial","v"+e(r.versao_dados),badge("Ativo")],
  ["Distribuição",e(m.versao),badge("Estável")],
  ["Evidências de Freire","Publicação de 2026",badge("Histórica · consultável")]
 ]))+
 box("Evolução do projeto",`<ol class="linha-tempo">${[
 ["Catálogo v2.0","Histórico","Consolidado anterior à curadoria nutricional."],
 ["Catálogo v2.1","Ativo","Preserva os rótulos originais e identifica correções e alertas de unidade."],
 ["Catálogo v3.0","Candidata local","Etapa de expansão e validação do cadastro."],
 ["Ciência v2–v4","Históricas","Sucessivas ampliações das extrações, agregados candidatos de consumo e trilhas de mercado e hipóteses."],
 ["Ciência v5","Candidata local","Camadas adicionais de verificação. As versões cumulativas compartilham resultados."],
 ["27/11/2026","Distribuição estável","Seleção conferida usada no painel com agregados e recortes autorizados."]
 ].map(([t,s,d])=>`<li><h3>${e(t)}</h3><p class="meta">${e(s)}</p><p>${e(d)}</p></li>`).join("")}</ol>`)+
 box("Preservação",`<p>Versões cumulativas compartilham registros. Bancos históricos, backups, capturas e microdados permanecem fora da interface.</p>${fonte("local")}`);
}
const novas=novasAreas({api,base,ciencia,stats,release,real,msgDemo,link,fonte,cabe,box,tabela,detalhe,nota,kv,e,texto,num,externo,campo,seletor,form,saida,filtros,pager,dic,memo,contextoEstudo});
const views={visao:novas.inicio,descobertas:novas.descobertas,produtos:novas.produtosMercado,dados:novas.dados,catalogo,nutricao,pesquisas,consumo,mercado,avaliacoes,oportunidades,fontes:central,qualidade,historico};
const bind={produtos:novas.ligarProdutos,dados:novas.ligarDados,catalogo:ligarCatalogo,nutricao:ligarNutricao,pesquisas:ligarCiencia,consumo:ligarConsumo,fontes:ligarDicionario};
$("#navegacao").innerHTML=Object.entries(grupos).map(([g,ps])=>{
 const entries=Object.entries(ps);
 if(entries.length===1){const [id]=entries[0];return `<div class="grupo-menu">${link(id,g)}</div>`;}
 return `<details data-menu-grupo><summary>${e(g)}</summary>${entries.map(([k,t])=>link(k,t)).join("")}</details>`;
}).join("");
const menus=[...document.querySelectorAll("[data-menu-grupo]")];
for(const el of menus)el.addEventListener("toggle",()=>{
 if(el.open)for(const outro of menus)if(outro!==el)outro.open=false;
});
const menu=$("#menu"),lateral=$("#lateral");
const fecharMenu=()=>{lateral.classList.remove("open");menu.setAttribute("aria-expanded","false");};
menu.addEventListener("click",()=>menu.setAttribute("aria-expanded",String(lateral.classList.toggle("open"))));
lateral.addEventListener("click",ev=>{if(ev.target.closest("a"))fecharMenu();});
document.addEventListener("keydown",ev=>{if(ev.key==="Escape"&&lateral.classList.contains("open")){fecharMenu();menu.focus();}});
let renderId=0;
async function render(){
 const [fragment]=location.hash.slice(1).split("?");
 if(fragment==="conteudo")return;
 const n=++renderId;
 const [p,id,item]=fragment.split("/");
 const sec=Object.hasOwn(views,p)?p:"visao";
 pagers.clear();
 $("#navegacao").querySelectorAll("a").forEach(a=>{
  const atual=sec==="fontes"&&id==="dicionario"?"fontes/dicionario":sec;
  if(a.getAttribute("href")==="#"+atual)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");
 });
 for(const el of document.querySelectorAll("[data-menu-grupo]"))el.open=Boolean(el.querySelector("[aria-current]"));
 document.title=titulos[sec]+" · BioDessert-DataHub";
 fecharMenu();
 main.innerHTML="<p role='status'>Carregando seção…</p>";
 try{
  const html=await views[sec](id,item);
  if(n!==renderId)return;
  main.innerHTML=html;
  ligarAbas(main);
  bindPager(main);
  bind[sec]?.();
 }catch(err){
  if(n===renderId){
   main.innerHTML=cabe(titulos[sec])+`<p class="error" role="alert">${e(err.message)}</p><button id="tentar">Tentar novamente</button>`;
   $("#tentar").addEventListener("click",render);
  }
 }
 if(n===renderId){window.scrollTo(0,0);main.focus({preventScroll:true});}
}
raiz().then(r=>{$("#versao-dados").textContent=r.versao_dados?" · v"+r.versao_dados:"";}).catch(()=>{});
window.addEventListener("hashchange",render);
render();

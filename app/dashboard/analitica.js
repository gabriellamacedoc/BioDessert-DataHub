const pt=new Intl.Collator("pt-BR");
export const normalizar=v=>String(v??"").normalize("NFD").replace(/\p{Diacritic}/gu,"").trim().toLowerCase();
export const presente=v=>v!==null&&v!==undefined&&(typeof v!=="string"||v.trim()!=="");
export const ordenar=itens=>[...itens].sort((a,b)=>b.quantidade-a.quantidade||pt.compare(a.valor,b.valor));
export const percentual=(parte,base)=>Number.isFinite(base)&&base>0?100*parte/base:null;

export function frequencia(rows,campo,lista=false){
 const map=new Map();
 let validos=0;
 for(const row of rows){
  const valor=row[campo];
  if(!presente(valor))continue;
  const valores=lista?String(valor).split(",").map(x=>x.trim()).filter(Boolean):[valor];
  if(!valores.length)continue;
  validos++;
  for(const item of new Set(valores))map.set(item,(map.get(item)||0)+1);
 }
 return {
  total:rows.length,validos,ausentes:rows.length-validos,
  itens:ordenar([...map].map(([valor,quantidade])=>({valor,quantidade})))
 };
}

export function perfil(rows,campo,tipo,alertas=[]){
 const freq=frequencia(rows,campo);
 const numerico=/REAL|INTEGER|FLOAT|NUMERIC|DOUBLE/i.test(tipo);
 const pendentes=new Set(alertas.filter(x=>x.campo===campo).map(x=>x.id));
 const validos=rows.filter(r=>presente(r[campo])&&(!numerico||typeof r[campo]==="number"&&Number.isFinite(r[campo]))&&!pendentes.has(r.id)).length;
 return {...freq,preenchidos:freq.validos,validos,distintos:freq.itens.length,pendentes:pendentes.size,cobertura:percentual(validos,rows.length)};
}

export function medidasFreire(rows,aproximadas=false){
 return ordenar(rows.flatMap(r=>{
  const v=aproximadas?r.frequencia_aproximada:r.frequencia_absoluta;
  const estado=aproximadas?"Aproximado":"Conferido no PDF";
  return r.status_validacao===estado&&r.unidade==="menções"&&Number.isFinite(v)?[{valor:r.variavel,quantidade:v,incerteza:r.incerteza_aproximada,denominador:r.denominador,pagina:r.pagina,localizador:r.tabela_figura}]:[];
 }));
}

// Categorias registradas no consolidado, não inferências sobre o texto dos artigos.
export const temas={
 perfil:{titulo:"Quem participou das pesquisas?",nome:"Perfil dos consumidores",categoria:["demografia","perfil","segmentação"],freire:["demografia"],lacuna:"Não há renda comparável para o mesmo perfil de participantes. As divergências de escolaridade em Freire permanecem sinalizadas."},
 habitos:{titulo:"O que apareceu nos relatos de consumo?",nome:"Hábitos de consumo",categoria:["hábito","frequência de consumo da marca","frequência de consumo de derivados"],freire:["habitos"],lacuna:"Os códigos do NHANES descrevem um recordatório dos EUA. Não permitem concluir a frequência habitual dos brasileiros. Freire tem frequências conflitantes."},
 preferencias:{titulo:"Quais sabores, texturas e produtos foram avaliados?",nome:"Preferências dos consumidores",categoria:["preferência","preferência de textura","sensorial","sensório","descritor sensorial","aceitação","doçura"],freire:["sabores"],lacuna:"As menções de Freire não medem escolha. Use as respostas e escalas de cada estudo; não há um ranking geral de preferência."},
 motivacoes:{titulo:"Por que os participantes mencionam produtos funcionais?",nome:"Motivações",categoria:[],freire:["motivacoes"],lacuna:"As contagens aproximadas da figura indicam temas mencionados. O material não oferece denominador que permita estimar a proporção do público."},
 barreiras:{titulo:"O que pode dificultar o consumo?",nome:"Barreiras",categoria:["barreira"],freire:["barreiras"],lacuna:"Preço e acesso são pistas para novas perguntas. Os estudos disponíveis não demonstram prevalência das barreiras no Brasil."},
 ingredientes:{titulo:"Quais ingredientes e características funcionais aparecem?",nome:"Ingredientes e funcionalidade",categoria:[],freire:["ingredientes-funcionais"],lacuna:"Menção a um ingrediente, presença no rótulo e benefício à saúde são medidas diferentes. As alegações do catálogo não comprovam efeito funcional."},
 compra:{titulo:"O que foi medido sobre intenção, preço e compra?",nome:"Comportamento de compra",categoria:["intenção de compra","intenção de experimentar","intenção combinada","intenção de consumo","disposição a pagar","preço","atratividade da marca","produto hipotético","embalagem e rotulagem"],freire:[],lacuna:"Disposição a pagar depende do desenho, mercado, moeda e unidade. Preço de uma oferta e intenção declarada não comprovam compra efetiva."},
 desenvolvimento:{titulo:"Que perguntas podem orientar novos produtos?",nome:"Desenvolvimento de produtos",categoria:["instrumental","embalagem e rotulagem","produto hipotético","doçura","aceitação"],freire:["classes-tematicas"],lacuna:"Faltam medições locais comparáveis de recompra, preço aceitável e aceitação de formulações controladas. As hipóteses locais precisam de autorização e validação."}
};

export function mapaCategorias(rows){
 const grupos=Map.groupBy(rows.filter(x=>presente(x.categoria)),x=>x.categoria);
 return ordenar([...grupos].map(([valor,rs])=>({valor,quantidade:new Set(rs.map(x=>x.estudo)).size,resultados:rs.length})));
}

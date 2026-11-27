from pydantic import AliasChoices, BaseModel, ConfigDict, Field
from typing import Optional


class ProdutoResponse(BaseModel):

    id: int
    codigo_barras: str
    nome: Optional[str] = None
    marca: Optional[str] = None
    categoria: Optional[str] = None
    ingredientes: Optional[str] = None
    alergenicos: Optional[str] = None
    quantidade: Optional[str] = None
    energia_kcal_100g: Optional[float] = None
    proteinas_100g: Optional[float] = None
    acucares_100g: Optional[float] = None
    gorduras_100g: Optional[float] = None
    carboidratos_100g: Optional[float] = None
    sodio_100g: Optional[float] = None
    selos: Optional[str] = None
    paises: Optional[str] = None
    fonte: Optional[str] = None
    nome_generico: Optional[str] = None
    categorias_coleta: Optional[str] = None
    sabores_declarados: Optional[str] = None
    sabores_identificados: Optional[str] = None
    tamanho_porcao: Optional[str] = None
    embalagem: Optional[str] = None
    tipos_embalagem: Optional[str] = None
    ingredientes_estruturados: Optional[str] = None
    ingredientes_tags: Optional[str] = None
    aditivos: Optional[str] = None
    origem_ingredientes: Optional[str] = None
    probioticos_mencionados: Optional[str] = None
    culturas_bacterianas: Optional[str] = None
    prebioticos_mencionados: Optional[str] = None
    fibras_mencionadas: Optional[str] = None
    adocantes_mencionados: Optional[str] = None
    fontes_proteicas: Optional[str] = None
    tracos_alergenicos: Optional[str] = None
    sem_lactose: Optional[str] = None
    sem_adicao_acucar: Optional[str] = None
    zero_acucar: Optional[str] = None
    alto_teor_proteico: Optional[str] = None
    organico: Optional[str] = None
    classificacao_ingredientes: Optional[str] = None
    gorduras_saturadas_100g: Optional[float] = None
    fibras_100g: Optional[float] = None
    calcio_100g: Optional[float] = None
    sal_100g: Optional[float] = None
    ferro_100g: Optional[float] = None
    potassio_100g: Optional[float] = None
    magnesio_100g: Optional[float] = None
    vitamina_d_100g: Optional[float] = None
    vitamina_b12_100g: Optional[float] = None
    selos_tags: Optional[str] = None
    nutriscore: Optional[str] = None
    nova_group: Optional[str] = None
    lojas: Optional[str] = None
    locais_venda: Optional[str] = None
    imagem_produto: Optional[str] = None
    imagem_rotulo_nutricional: Optional[str] = None
    imagem_ingredientes: Optional[str] = None
    idioma: Optional[str] = None
    ultima_atualizacao: Optional[str] = None
    data_extracao: Optional[str] = None
    url_produto: Optional[str] = None
    licenca_base: Optional[str] = None
    completude: Optional[float] = None
    qualidade_registro: Optional[str] = None
    status_validacao_nutricional: Optional[str] = Field(
        None, validation_alias=AliasChoices("status_nutricional_efetivo", "status_validacao_nutricional")
    )
    observacao_nutricional: Optional[str] = None
    calcio_100g_original: Optional[float] = None
    sodio_100g_original: Optional[float] = None
    marca_padronizada: Optional[str] = None
    categoria_padronizada: Optional[str] = None
    sabores_padronizados: Optional[str] = None
    ingredientes_associados_a_sabores: Optional[str] = None
    textura_mencionada: Optional[str] = None
    ingredientes_acucarados_e_derivados: Optional[str] = None
    tipos_adocantes: Optional[str] = None
    microrganismos_identificados: Optional[str] = None
    alegacao_probiotica: Optional[str] = None
    ingredientes_potencial_prebiotico: Optional[str] = None
    sem_gluten: Optional[str] = None
    acucares_adicionados_100g: Optional[float] = None
    alergenicos_tags: Optional[str] = None
    categorias_tags: Optional[str] = None
    metodo_enriquecimento: Optional[str] = None
    tipo_fonte: Optional[str] = None
    acucares_adicionados_100g_original: Optional[float] = None
    alerta_acucares_adicionados: Optional[bool] = None
    categoria_final: Optional[str] = None
    relevancia_pesquisa: Optional[str] = None
    evidencia_classificacao: Optional[str] = None
    versao_base: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


"""Exemplos da instalação local, calculados com os mesmos contratos das rotas."""
from fastapi import HTTPException

from app.kowalska import servico
from app.kowalska.modelos import (
    FiltrosAuditoria, FiltrosDicionario, FiltrosResultados, FiltrosTestes, Observacao,
    Pagina, TesteAssociacao,
)
from app.kowalska.rotas import RESULTADOS


def exemplos():
    try:
        acervo = servico.carregar()
    except HTTPException:
        return {}
    exemplos_locais = {
        rota: servico.listar_resultados(
            acervo, FiltrosResultados(limite=1, **opcoes), variaveis, componente,
        ).model_dump(mode="json")
        for rota, (_, variaveis, componente) in RESULTADOS.items()
        for opcoes in ({"estado_validacao": "conflitante"} if rota == "interesse-inovacao" else {},)
    }
    exemplos_locais["resumo"] = servico.resumo(acervo).model_dump(mode="json")
    exemplos_locais["metodologia"] = servico.metodologia(acervo).model_dump(mode="json")
    exemplos_locais["testes-associacao"] = Pagina[TesteAssociacao](**servico.listar_testes(
        acervo, FiltrosTestes(limite=1),
    )).model_dump(mode="json")
    exemplos_locais["auditoria"] = Pagina[Observacao](**servico.listar_auditoria(
        acervo, FiltrosAuditoria(limite=1),
    )).model_dump(mode="json")
    try:
        exemplos_locais["dicionario"] = servico.dicionario(
            acervo, FiltrosDicionario(tabela="resultado_agregado", limite=1),
        ).model_dump(mode="json")
    except HTTPException:
        pass
    return {f"/kowalska/{rota}": resposta for rota, resposta in exemplos_locais.items()}

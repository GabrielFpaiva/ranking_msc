"""
Estimativa da CAPAG (Capacidade de Pagamento) a partir da MSC de dezembro (F7-19).

Método da Portaria MF 1.583/2023, reproduzido no spike F7-04 (design da fase 7, §7.6):
três indicadores tirados das MSCs de dezembro do ano e dos dois anteriores (saldo final,
``ending_balance``), cada um com nota A/B/C, combinados na nota final; o ICF do Ranking
acrescenta "+" (ICF A) ou torna o ente não elegível (ICF E).

Isto é uma ESTIMATIVA: a nota oficial é do Tesouro. Conferência com João Pessoa, ano-base
2025 (oficial: I 0,260358 A; II 0,891227 B; III 0,030504 B; CAPAG B, B+ com ICF A):
I e II batem exato; III sai 0,030523 — caixa bruta, restos a pagar e insuficiência das
vinculadas batem com o RGF Anexo 5; as "demais obrigações financeiras" ficam R$ 81 mil abaixo.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

import pandas as pd

# shortcut: contas e NR conferidas só para João Pessoa (spike F7-04); outros entes podem ter
# precatórios/parcelamentos e deduções da RCL que não estão aqui — conferir no MDF antes.
_DESPESA_CORRENTE = ("6221304", "6221305", "6221307")
_RECEITA_REALIZADA, _DEDUCOES_RECEITA = "6212", "6213"
_NR_DEDUCOES_RCL = ("1215", "19990301", "19990302", "13210401")
_DIVIDA_CONSOLIDADA = (
    "2121", "2122", "2123", "2221", "2222", "2223", "211110503", "213110103", "223110103",
)
_CAIXA, _CONTA_UNICA = "1111", "11112"
_FR_NAO_VINCULADAS = frozenset({"500", "501", "502"})
_PO_EXECUTIVO_RPPS = frozenset({"10131", "10132"})
_RESTOS_A_PAGAR = ("6321", "6313", "6327", "6311")
_DEMAIS_OBRIGACOES = ("2188", "2189", "214")
# Espelho da conta única e subvenções a pagar: fora das demais obrigações do RGF Anexo 5.
_FORA_DAS_DEMAIS = ("218920106", "218911200")
_FR_RPPS = frozenset({"800", "801", "802", "803"})

_COMBINACOES_A = {("A", "A", "A"), ("A", "A", "B"), ("A", "B", "A")}
_COMBINACOES_B = {
    ("A", "B", "B"), ("B", "A", "A"), ("B", "A", "B"), ("B", "B", "A"), ("B", "B", "B"),
    ("C", "A", "A"), ("C", "B", "A"), ("C", "B", "B"),
}


@dataclass(frozen=True)
class ApuracaoAno:
    """Valores de um dezembro usados pela CAPAG (R$)."""

    despesa_corrente: float
    receita_corrente_ajustada: float
    rcl: float
    divida_consolidada: float
    caixa_bruta: float
    obrigacoes_financeiras: float
    insuficiencia_vinculadas: float


@dataclass(frozen=True)
class Indicador:
    """Um indicador da CAPAG com a nota parcial."""

    nome: str
    valor: float
    nota: str


@dataclass(frozen=True)
class CapagEstimada:
    """Resultado da estimativa: três indicadores, nota final e nota com o ICF."""

    ano: int
    endividamento: Indicador
    poupanca_corrente: Indicador
    liquidez: Indicador
    nota: str
    nota_com_icf: str | None
    apuracoes: dict[int, ApuracaoAno]


def saldos_finais(itens: Iterable[Mapping[str, object]]) -> pd.DataFrame:
    """Itens da API do Siconfi → saldo final (devedor − credor) com conta e ICs como texto."""
    df = pd.DataFrame(list(itens))
    if df.empty:
        return pd.DataFrame(columns=["conta_contabil", "nr", "nd", "fr", "po", "sf"])
    df = df[df["tipo_valor"] == "ending_balance"]
    valor = pd.to_numeric(df["valor"], errors="coerce").fillna(0.0)

    def texto(col: str) -> pd.Series:
        if col not in df.columns:
            return pd.Series("", index=df.index)
        return df[col].astype("string").fillna("").str.replace(r"\.0$", "", regex=True)

    return pd.DataFrame({
        "conta_contabil": texto("conta_contabil"), "nr": texto("natureza_receita"),
        "nd": texto("natureza_despesa"), "fr": texto("fonte_recursos"),
        "po": texto("poder_orgao"), "sf": valor.where(df["natureza_conta"] == "D", -valor),
    })


def apurar_ano(saldos: pd.DataFrame) -> ApuracaoAno:
    """Calcula as variáveis da CAPAG num dezembro (``saldos`` de :func:`saldos_finais`)."""
    conta, nr = saldos["conta_contabil"], saldos["nr"]

    def credor(mascara: pd.Series) -> float:
        return float(-saldos.loc[mascara, "sf"].sum())

    receita = conta.str.startswith(_RECEITA_REALIZADA)
    deducao = conta.str.startswith(_DEDUCOES_RECEITA) & nr.str.startswith("1")
    rca_sem_intra = credor((receita & nr.str.startswith("1")) | deducao)
    deducoes_rcl = credor(
        conta.str.startswith((_RECEITA_REALIZADA, _DEDUCOES_RECEITA))
        & nr.str.startswith(_NR_DEDUCOES_RCL)
    )
    fonte = saldos["fr"].str[1:4]
    executivo = saldos["po"].isin(_PO_EXECUTIVO_RPPS)
    nao_vinculado = fonte.isin(_FR_NAO_VINCULADAS) & executivo
    caixa = conta.str.startswith(_CAIXA) & ~conta.str.startswith(_CONTA_UNICA)
    obrigacao = conta.str.startswith(_RESTOS_A_PAGAR) | (
        conta.str.startswith(_DEMAIS_OBRIGACOES) & ~conta.str.startswith(_FORA_DAS_DEMAIS)
    )
    # Insuficiência: fontes vinculadas (sem RPPS) cuja caixa não cobre as obrigações.
    vinculada = executivo & (fonte != "") & ~fonte.isin(_FR_NAO_VINCULADAS | _FR_RPPS)
    liquida = saldos[vinculada & (caixa | obrigacao)].groupby(fonte[vinculada])["sf"].sum()
    return ApuracaoAno(
        despesa_corrente=credor(
            conta.str.startswith(_DESPESA_CORRENTE) & saldos["nd"].str.startswith("3")
        ),
        receita_corrente_ajustada=rca_sem_intra + credor(receita & nr.str.startswith("7")),
        rcl=rca_sem_intra - deducoes_rcl,
        divida_consolidada=credor(conta.str.startswith(_DIVIDA_CONSOLIDADA)),
        caixa_bruta=-credor(caixa & nao_vinculado),
        obrigacoes_financeiras=credor(obrigacao & nao_vinculado),
        insuficiencia_vinculadas=float(-liquida[liquida < 0].sum()),
    )


def _nota_endividamento(valor: float) -> str:
    """I: A < 60%, B < 100%, C ≥ 100%."""
    return "A" if valor < 0.60 else "B" if valor < 1.0 else "C"


def _nota_poupanca(valor: float) -> str:
    """II: A < 85%, B < 95%, C ≥ 95%."""
    return "A" if valor < 0.85 else "B" if valor < 0.95 else "C"


def _nota_liquidez(valor: float) -> str:
    """III: A ≥ 5%, B > 0, C ≤ 0."""
    return "A" if valor >= 0.05 else "B" if valor > 0 else "C"


def combinar(notas: tuple[str, str, str]) -> str:
    """Nota final pela combinação das três notas parciais (tabela oficial)."""
    if notas in _COMBINACOES_A:
        return "A"
    if notas in _COMBINACOES_B:
        return "B"
    return "D" if notas == ("C", "C", "C") else "C"


def aplicar_icf(nota: str, icf: str | None) -> str | None:
    """ICF A sobe A→A+ e B→B+; ICF E torna não elegível ("n.e."); sem ICF → None."""
    if icf is None:
        return None
    if icf == "E":
        return "n.e."
    return f"{nota}+" if icf == "A" and nota in {"A", "B"} else nota


def estimar_capag(
    ano: int, apuracoes: Mapping[int, ApuracaoAno], *, icf: str | None = None
) -> CapagEstimada:
    """Combina os dezembros de ``ano``, ``ano-1`` e ``ano-2`` na CAPAG estimada.

    Raises:
        KeyError: se faltar algum dos três anos.
    """
    atual = apuracoes[ano]
    poupanca = sum(
        peso * apuracoes[a].despesa_corrente / apuracoes[a].receita_corrente_ajustada
        for a, peso in ((ano, 0.5), (ano - 1, 0.3), (ano - 2, 0.2))
    )
    endividamento = atual.divida_consolidada / atual.rcl
    liquidez = (
        atual.caixa_bruta - atual.obrigacoes_financeiras - atual.insuficiencia_vinculadas
    ) / atual.rcl
    indicadores = (
        Indicador("Endividamento", endividamento, _nota_endividamento(endividamento)),
        Indicador("Poupança corrente", poupanca, _nota_poupanca(poupanca)),
        Indicador("Liquidez relativa", liquidez, _nota_liquidez(liquidez)),
    )
    nota = combinar((indicadores[0].nota, indicadores[1].nota, indicadores[2].nota))
    return CapagEstimada(
        ano, *indicadores, nota=nota, nota_com_icf=aplicar_icf(nota, icf),
        apuracoes={a: apuracoes[a] for a in (ano - 2, ano - 1, ano)},
    )

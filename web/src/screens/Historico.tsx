// Histórico do nosso score mês a mês (F7-17): prévia e homologada lado a lado, com a diferença.
// Não é a posição oficial do Ranking do Tesouro. O mês fica mesmo se a prévia foi apagada.

import { useEffect, useState } from 'react';

import { ApiError, api } from '../api/client';
import { mesAno, quando } from '../format';
import { useMCRA } from '../store/useMCRA';
import type { HistoricoMes, ScoreMes } from '../types';
import { CardIcon } from '../components/NavIcon';

function Celula({ s }: { s: ScoreMes | null }) {
  if (!s) return <td className="samid-muted">—</td>;
  return (
    <td title={`Calculado em ${quando(s.calculado_em)}`}>
      <strong className="mono">{s.pontuacao.toFixed(1)}</strong> <span className="samid-muted">({s.banda})</span>
    </td>
  );
}

function diferenca(m: HistoricoMes): string {
  if (!m.previa || !m.homologada) return '—';
  const d = m.homologada.pontuacao - m.previa.pontuacao;
  return `${d > 0 ? '+' : ''}${d.toFixed(1)}`;
}

export function Historico() {
  const { siconfi } = useMCRA();
  const [meses, setMeses] = useState<HistoricoMes[] | null>(null);
  const [erro, setErro] = useState<string | null>(null);

  useEffect(() => {
    if (!siconfi) return;
    let cancelled = false;
    api
      .historicoScore(siconfi)
      .then((data) => !cancelled && setMeses(data))
      .catch((err: unknown) => {
        if (!cancelled) setErro(err instanceof ApiError ? err.userMessage : 'Erro ao carregar o histórico.');
      });
    return () => {
      cancelled = true;
    };
  }, [siconfi]);

  return (
    <section className="samid-card">
      <div className="samid-card-head">
        <div>
          <CardIcon name="executivo" />
          <div className="samid-eyebrow">Nosso score, não a posição oficial do Ranking</div>
          <h2 className="samid-card-title">Histórico do score</h2>
        </div>
      </div>
      {erro && (
        <p className="samid-pill samid-pill-erro" role="alert">
          {erro}
        </p>
      )}
      {meses && meses.length > 0 ? (
        <table className="samid-table samid-table-dense">
          <thead>
            <tr>
              <th>Mês</th>
              <th>Prévia</th>
              <th>Homologada</th>
              <th>Diferença</th>
            </tr>
          </thead>
          <tbody>
            {meses.map((m) => (
              <tr key={m.competencia}>
                <td className="mono">{mesAno(m.competencia)}</td>
                <Celula s={m.previa} />
                <Celula s={m.homologada} />
                <td className="mono">{diferenca(m)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : meses ? (
        <p className="samid-muted">Nenhum score ainda. Envie uma prévia ou busque a homologada.</p>
      ) : null}
    </section>
  );
}

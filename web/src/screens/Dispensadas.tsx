// Lista de pendências dispensadas (F7-14): regra + conta, motivo, quem e quando, com desfazer.
// Serve também de insumo para calibrar as regras.

import { useEffect, useState } from 'react';

import { ApiError, api } from '../api/client';
import type { Dispensada } from '../types';
import { CardIcon } from '../components/NavIcon';

function quando(iso: string): string {
  return new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' });
}

export function Dispensadas() {
  const [itens, setItens] = useState<Dispensada[] | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [versao, setVersao] = useState(0);

  useEffect(() => {
    let cancelled = false;
    api
      .dispensadas()
      .then((data) => {
        if (!cancelled) setItens(data);
      })
      .catch((err: unknown) => {
        if (!cancelled) setErro(err instanceof ApiError ? err.userMessage : 'Erro ao carregar.');
      });
    return () => {
      cancelled = true;
    };
  }, [versao]);

  async function desfazer(d: Dispensada): Promise<void> {
    if (!window.confirm(`Voltar a contar ${d.regra_id}${d.conta_contabil ? ` na conta ${d.conta_contabil}` : ''}?`)) return;
    try {
      await api.desfazerDispensa(d.regra_id, d.conta_contabil);
      setVersao((v) => v + 1);
    } catch (err) {
      setErro(err instanceof ApiError ? err.userMessage : 'Não foi possível desfazer.');
    }
  }

  return (
    <section className="samid-card">
      <div className="samid-card-head">
        <div>
          <CardIcon name="pendencias" />
          <div className="samid-eyebrow">Valem para todos os meses, prévia e homologada</div>
          <h2 className="samid-card-title">Pendências dispensadas</h2>
        </div>
      </div>
      {erro && (
        <p className="samid-pill samid-pill-erro" role="alert">
          {erro}
        </p>
      )}
      {itens && itens.length > 0 ? (
        <table className="samid-table samid-table-dense">
          <thead>
            <tr>
              <th>Regra</th>
              <th>Conta</th>
              <th>Motivo</th>
              <th>Quem</th>
              <th>Quando</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {itens.map((d) => (
              <tr key={`${d.regra_id}-${d.conta_contabil}`}>
                <td className="mono">{d.regra_id}</td>
                <td className="mono">{d.conta_contabil || '— (toda a matriz)'}</td>
                <td>{d.motivo}</td>
                <td>{d.usuario}</td>
                <td className="mono">{quando(d.dispensada_em)}</td>
                <td>
                  <button type="button" className="samid-btn samid-btn-ghost" onClick={() => void desfazer(d)}>
                    Desfazer
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : itens ? (
        <p className="samid-muted">Nenhuma pendência dispensada. Use "Dispensar" na tela de Pendências.</p>
      ) : null}
    </section>
  );
}

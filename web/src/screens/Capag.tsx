// CAPAG estimada (F7-19): os três indicadores tirados das MSCs de dezembro do Siconfi.
// É estimativa — a nota oficial é do Tesouro. Conferida com João Pessoa 2025 (B, B+ com ICF A).

import { useEffect, useState } from 'react';

import { ApiError, api } from '../api/client';
import { useMCRA } from '../store/useMCRA';
import type { CapagEstimada } from '../types';
import { CardIcon } from '../components/NavIcon';

const FAIXAS: Record<string, string> = {
  Endividamento: 'A < 60% · B < 100% · C ≥ 100%',
  'Poupança corrente': 'A < 85% · B < 95% · C ≥ 95%',
  'Liquidez relativa': 'A ≥ 5% · B > 0 · C ≤ 0',
};

const pct = (v: number) => `${(v * 100).toLocaleString('pt-BR', { maximumFractionDigits: 2 })}%`;

export function Capag() {
  const { siconfi } = useMCRA();
  const anos = [0, 1, 2].map((i) => new Date().getFullYear() - 1 - i);
  const [ano, setAno] = useState(anos[0]);
  const [capag, setCapag] = useState<CapagEstimada | null>(null);
  const [erro, setErro] = useState<string | null>(null);

  useEffect(() => {
    if (!siconfi) return;
    let cancelled = false;
    setCapag(null);
    setErro(null);
    api
      .capag(siconfi, ano)
      .then((data) => !cancelled && setCapag(data))
      .catch((err: unknown) => {
        if (!cancelled) setErro(err instanceof ApiError ? err.userMessage : 'Erro ao estimar a CAPAG.');
      });
    return () => {
      cancelled = true;
    };
  }, [siconfi, ano]);

  return (
    <section className="samid-card">
      <div className="samid-card-head">
        <div>
          <CardIcon name="executivo" />
          <div className="samid-eyebrow">Estimativa pela MSC — a nota oficial é do Tesouro</div>
          <h2 className="samid-card-title">CAPAG estimada</h2>
        </div>
        <label>
          Ano-base{' '}
          <select value={ano} onChange={(e) => setAno(Number(e.target.value))}>
            {anos.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </label>
      </div>
      {erro && (
        <p className="samid-pill samid-pill-erro" role="alert">
          {erro}
        </p>
      )}
      {!capag && !erro && <p className="samid-muted">Buscando os dezembros no Siconfi…</p>}
      {capag && (
        <>
          <p>
            Nota estimada <strong className="mono">{capag.nota}</strong>
            {capag.nota_se_icf_a !== capag.nota && (
              <span className="samid-muted"> · {capag.nota_se_icf_a} se o ICF do Ranking for A</span>
            )}
          </p>
          <table className="samid-table samid-table-dense">
            <thead>
              <tr>
                <th>Indicador</th>
                <th>Valor</th>
                <th>Nota</th>
                <th>Faixas</th>
              </tr>
            </thead>
            <tbody>
              {capag.indicadores.map((i) => (
                <tr key={i.nome}>
                  <td>{i.nome}</td>
                  <td className="mono">{pct(i.valor)}</td>
                  <td className="mono">{i.nota}</td>
                  <td className="samid-muted">{FAIXAS[i.nome]}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="samid-muted">
            Dezembros de {capag.ano - 2}, {capag.ano - 1} e {capag.ano} (MSC consolidada do Siconfi), método da
            Portaria MF 1.583/2023.
          </p>
        </>
      )}
    </section>
  );
}

// Balancete da matriz (F7-16): uma linha por conta, com título do PCASP, saldos, débito,
// crédito e pendências; totais por classe e grupo. Busca por conta ou título.

import { useEffect, useMemo, useState } from 'react';

import { ApiError, api } from '../api/client';
import { fmtBRL } from '../format';
import { useDrawer } from '../store/useDrawer';
import { useMCRA } from '../store/useMCRA';
import type { Balancete, LinhaBalancete } from '../types';
import { CardIcon } from '../components/NavIcon';

type Origem = 'previa' | 'homologada';

function Valores({ l }: { l: LinhaBalancete }) {
  return (
    <>
      <td className="mono" style={{ textAlign: 'right' }}>{fmtBRL(l.saldo_inicial)}</td>
      <td className="mono" style={{ textAlign: 'right' }}>{fmtBRL(l.debito)}</td>
      <td className="mono" style={{ textAlign: 'right' }}>{fmtBRL(l.credito)}</td>
      <td className="mono" style={{ textAlign: 'right' }}>{fmtBRL(l.saldo_final)}</td>
      <td className="mono" style={{ textAlign: 'right' }}>{l.pendencias || '—'}</td>
    </>
  );
}

const CABECALHO = (
  <>
    <th style={{ textAlign: 'right' }}>Saldo inicial</th>
    <th style={{ textAlign: 'right' }}>Débito</th>
    <th style={{ textAlign: 'right' }}>Crédito</th>
    <th style={{ textAlign: 'right' }}>Saldo final</th>
    <th style={{ textAlign: 'right' }}>Pendências</th>
  </>
);

export function BalanceteScreen() {
  const { siconfi, competencia } = useMCRA();
  const { openConta } = useDrawer();
  const [origem, setOrigem] = useState<Origem>('previa');
  const [dados, setDados] = useState<Balancete | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [busca, setBusca] = useState('');
  const [soPendencia, setSoPendencia] = useState(false);

  useEffect(() => {
    if (!siconfi || !competencia) return;
    let cancelled = false;
    setDados(null);
    setErro(null);
    api
      .balancete(siconfi, competencia, origem)
      .then((b) => !cancelled && setDados(b))
      .catch((err: unknown) => {
        if (cancelled) return;
        setErro(
          err instanceof ApiError && err.status === 404
            ? origem === 'previa'
              ? 'Sem prévia neste mês.'
              : 'Homologada ainda não buscada neste mês.'
            : err instanceof ApiError
              ? err.userMessage
              : 'Erro ao carregar o balancete.',
        );
      });
    return () => {
      cancelled = true;
    };
  }, [siconfi, competencia, origem]);

  const contas = useMemo(() => {
    if (!dados) return [];
    const termo = busca.trim().toLowerCase();
    const digitos = termo.replace(/\D/g, '');
    return dados.contas.filter(
      (c) =>
        (!soPendencia || c.pendencias > 0) &&
        (!termo ||
          (digitos && c.conta_contabil.startsWith(digitos)) ||
          c.titulo.toLowerCase().includes(termo)),
    );
  }, [dados, busca, soPendencia]);

  return (
    <div style={{ display: 'grid', gap: 16 }}>
      <section className="samid-card">
        <div className="samid-card-head">
          <div>
            <CardIcon name="executivo" />
            <div className="samid-eyebrow">Saldos devedor − credor; negativo = credor</div>
            <h2 className="samid-card-title">Balancete</h2>
          </div>
          <div role="radiogroup" aria-label="Origem" style={{ display: 'flex', gap: 8 }}>
            {(['previa', 'homologada'] as const).map((o) => (
              <label key={o} className="samid-check">
                <input
                  type="radio"
                  name="origem"
                  checked={origem === o}
                  onChange={() => setOrigem(o)}
                />
                {o === 'previa' ? 'Prévia' : 'Homologada'}
              </label>
            ))}
          </div>
        </div>
        {erro && (
          <p className="samid-pill samid-pill-erro" role="alert">
            {erro}
          </p>
        )}
        {dados && (
          <table className="samid-table samid-table-dense">
            <thead>
              <tr>
                <th>Classe / grupo</th>
                {CABECALHO}
              </tr>
            </thead>
            <tbody>
              {dados.totais.map((t) => (
                <tr key={`${t.nivel}-${t.conta_contabil}`}>
                  <td style={{ fontWeight: t.nivel === 'classe' ? 700 : 400, paddingLeft: t.nivel === 'grupo' ? 20 : undefined }}>
                    <span className="mono">{t.conta_contabil.slice(0, t.nivel === 'classe' ? 1 : 2)}</span>{' '}
                    {t.titulo}
                  </td>
                  <Valores l={t} />
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      {dados && (
        <section className="samid-card">
          <div className="samid-card-head" style={{ gap: 12, flexWrap: 'wrap' }}>
            <input
              className="samid-input"
              type="search"
              placeholder="Buscar por conta ou título"
              aria-label="Buscar conta"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              style={{ flex: '1 1 240px' }}
            />
            <label className="samid-check">
              <input type="checkbox" checked={soPendencia} onChange={(e) => setSoPendencia(e.target.checked)} />
              Só contas com pendência
            </label>
            <span className="samid-muted">{contas.length.toLocaleString('pt-BR')} conta(s)</span>
          </div>
          <table className="samid-table samid-table-dense">
            <thead>
              <tr>
                <th>Conta</th>
                <th>Título</th>
                {CABECALHO}
              </tr>
            </thead>
            <tbody>
              {contas.map((c) => (
                <tr key={c.conta_contabil} onClick={() => openConta(c.conta_contabil)} title="Abrir detalhe da conta">
                  <td className="mono" style={{ fontWeight: 600 }}>{c.conta_contabil}</td>
                  <td>{c.titulo || '—'}</td>
                  <Valores l={c} />
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}

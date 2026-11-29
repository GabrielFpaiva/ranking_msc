// Tela do mês (F7-13): prévia (upload) e homologada (SICONFI) lado a lado, com o score de cada.
// Mesmo dado para todos os usuários: tudo vem do armazenamento central.

import { useEffect, useState } from 'react';
import type { ReactNode } from 'react';

import { ApiError, api } from '../api/client';
import { ScoreBadge } from '../components/ScoreBadge';
import { useMCRA } from '../store/useMCRA';
import type { Previa, Summary } from '../types';

type Origem = 'previa' | 'homologada';

interface Lado {
  resumo: Summary | null;
  envio: Previa | null;
}

const VAZIO: Lado = { resumo: null, envio: null };

/** "2025-11" → "11/2025". */
function mesAno(competencia: string): string {
  const [ano, mes] = competencia.split('-');
  return `${mes}/${ano}`;
}

function quando(iso: string | null): string {
  return iso ? new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' }) : 'data desconhecida';
}

async function carregar(siconfi: string, competencia: string, origem: Origem): Promise<Lado> {
  const envio = origem === 'previa' ? api.previa(siconfi, competencia) : api.homologada(siconfi, competencia);
  const resumo = api.summary(siconfi, competencia, origem).catch(() => null);
  return { envio: await envio.catch(() => null), resumo: await resumo };
}

function Coluna({ titulo, origem, lado, acao }: { titulo: string; origem: Origem; lado: Lado; acao?: ReactNode }) {
  const { resumo, envio } = lado;
  return (
    <section className="samid-card" aria-label={titulo}>
      <div className="samid-card-head">
        <div>
          <div className="samid-eyebrow">{origem === 'previa' ? 'Upload da equipe' : 'API do SICONFI'}</div>
          <h2 className="samid-card-title">{titulo}</h2>
        </div>
      </div>
      <p className="samid-muted">
        {envio
          ? `${origem === 'previa' ? 'Enviada' : 'Buscada'} por ${envio.enviado_por ?? '—'} em ${quando(envio.enviado_em)}.`
          : origem === 'previa'
            ? 'Nenhuma prévia enviada para este mês.'
            : 'Homologada ainda não buscada.'}
      </p>
      {acao}
      {resumo ? (
        <>
          <ScoreBadge pontuacao={resumo.score.pontuacao} banda={resumo.score.banda} size="lg" />
          <p className="mono">{resumo.total_pendencias.toLocaleString('pt-BR')} pendência(s)</p>
          <div className="samid-score-breakdown">
            {Object.entries(resumo.score.dimensions).map(([key, dim]) => (
              <div key={key} className="samid-score-row">
                <div className="samid-score-dim">{dim.dimension}</div>
                <div className="samid-score-bar">
                  <div style={{ width: `${(dim.score * 100).toFixed(1)}%` }} />
                </div>
                <div className="samid-score-pct">{(dim.score * 100).toFixed(0)}%</div>
              </div>
            ))}
          </div>
        </>
      ) : null}
    </section>
  );
}

export function Mes() {
  const { siconfi, competencia } = useMCRA();
  const [previa, setPrevia] = useState<Lado>(VAZIO);
  const [homologada, setHomologada] = useState<Lado>(VAZIO);
  const [buscando, setBuscando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  useEffect(() => {
    setPrevia(VAZIO);
    setHomologada(VAZIO);
    setErro(null);
    if (!siconfi || !competencia) return;
    let cancelled = false;
    void Promise.all([
      carregar(siconfi, competencia, 'previa'),
      carregar(siconfi, competencia, 'homologada'),
    ]).then(([p, h]) => {
      if (cancelled) return;
      setPrevia(p);
      setHomologada(h);
    });
    return () => {
      cancelled = true;
    };
  }, [siconfi, competencia]);

  async function buscar(): Promise<void> {
    if (!siconfi || !competencia || buscando) return;
    setBuscando(true);
    setErro(null);
    try {
      await api.buscarHomologada(siconfi, competencia);
      setHomologada(await carregar(siconfi, competencia, 'homologada'));
    } catch (err) {
      setErro(err instanceof ApiError ? (err.status === 404 || err.status === 502 ? err.detail : err.userMessage) : 'Não foi possível buscar no SICONFI.');
    } finally {
      setBuscando(false);
    }
  }

  if (!siconfi || !competencia) {
    return <p className="samid-muted">Escolha um ente e uma competência no topo da tela.</p>;
  }

  const p = previa.resumo?.score.pontuacao;
  const h = homologada.resumo?.score.pontuacao;

  return (
    <div className="samid-stack">
      <section className="samid-card">
        <div className="samid-eyebrow">Mês · {siconfi}</div>
        <h2 className="samid-card-title">Prévia × homologada · {mesAno(competencia)}</h2>
        {p !== undefined && h !== undefined && (
          <p>
            Diferença de score (homologada − prévia):{' '}
            <strong className="mono">
              {h - p > 0 ? '+' : ''}
              {(h - p).toFixed(1)}
            </strong>
          </p>
        )}
      </section>
      <div className="samid-grid-2">
        <Coluna titulo="Prévia" origem="previa" lado={previa} />
        <Coluna
          titulo="Homologada"
          origem="homologada"
          lado={homologada}
          acao={
            <div style={{ margin: '8px 0 12px' }}>
              <button type="button" className="samid-btn samid-btn-ghost" onClick={() => void buscar()} disabled={buscando}>
                {buscando ? 'Buscando no SICONFI...' : homologada.envio ? 'Buscar de novo' : 'Buscar no SICONFI'}
              </button>
              {erro && (
                <div className="samid-pill samid-pill-erro" role="alert" style={{ marginTop: 6 }}>
                  {erro}
                </div>
              )}
            </div>
          }
        />
      </div>
    </div>
  );
}

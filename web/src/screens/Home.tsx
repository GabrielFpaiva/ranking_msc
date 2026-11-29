import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { ApiError, PreviaExistenteError, api } from '../api/client';
import { DimTag } from '../components/DimTag';
import { ScoreBadge } from '../components/ScoreBadge';
import { Sev } from '../components/Sev';
import { UploadDrop } from '../components/UploadDrop';
import { ScoreChart } from '../components/charts/ScoreChart';
import { useDrawer } from '../store/useDrawer';
import { useMCRA } from '../store/useMCRA';
import type { Previa, RegistroEnvio, RunSummary, ScoreHistory, Summary } from '../types';

const MESES = [
  'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto',
  'Setembro', 'Outubro', 'Novembro', 'Dezembro', 'Encerramento (13)',
];

/** "2025-11" → "11/2025". */
function mesAno(competencia: string): string {
  const [ano, mes] = competencia.split('-');
  return `${mes}/${ano}`;
}

function quando(iso: string | null): string {
  return iso ? new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' }) : 'data desconhecida';
}

const ACOES: Record<RegistroEnvio['acao'], string> = {
  envio: 'Envio',
  substituicao: 'Substituição',
  exclusao: 'Exclusão',
  busca: 'Busca no SICONFI',
};

/** Mês anterior ao de hoje: é a prévia que a equipe costuma testar. */
function mesPadrao(): { ano: number; mes: number } {
  const hoje = new Date();
  const anterior = new Date(hoje.getFullYear(), hoje.getMonth() - 1, 1);
  return { ano: anterior.getFullYear(), mes: anterior.getMonth() + 1 };
}

export function Home() {
  const { siconfi, competencia, lastRun, setLastRun, setCurrent, reset } = useMCRA();
  const [{ ano, mes }, setEscolha] = useState(mesPadrao);
  const [previa, setPrevia] = useState<Previa | null>(null);
  const [apagando, setApagando] = useState(false);
  const [envios, setEnvios] = useState<RegistroEnvio[]>([]);
  const [exclusoes, setExclusoes] = useState(0);
  const [homologada, setHomologada] = useState<Previa | null>(null);
  const [buscaRun, setBuscaRun] = useState<RunSummary | null>(null);
  const [buscando, setBuscando] = useState(false);
  const [buscaErro, setBuscaErro] = useState<string | null>(null);
  const { openRule } = useDrawer();
  const navigate = useNavigate();
  const [history, setHistory] = useState<ScoreHistory | null>(null);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [run, setRun] = useState<RunSummary | null>(lastRun);
  const [summary, setSummary] = useState<Summary | null>(null);

  // Score, contagem e top-regras refletem a competência ATIVA (dropdown da
  // TopBar), não o último upload — buscamos um resumo por competência.
  useEffect(() => {
    if (!siconfi || !competencia) {
      setSummary(null);
      return;
    }
    let cancelled = false;
    // Limpa o resumo anterior antes da nova busca: evita exibir score/contagem
    // de outra competência sob o título já trocado enquanto a request resolve.
    setSummary(null);
    api
      .summary(siconfi, competencia)
      .then((data) => {
        if (!cancelled) setSummary(data);
      })
      .catch(() => {
        if (!cancelled) setSummary(null);
      });
    return () => {
      cancelled = true;
    };
  }, [siconfi, competencia]);

  useEffect(() => {
    if (!siconfi || !competencia) {
      setPrevia(null);
      return;
    }
    let cancelled = false;
    api
      .previa(siconfi, competencia)
      .then((data) => {
        if (!cancelled) setPrevia(data);
      })
      .catch(() => {
        if (!cancelled) setPrevia(null);
      });
    return () => {
      cancelled = true;
    };
  }, [siconfi, competencia, run?.execucao_id]);

  useEffect(() => {
    setBuscaRun(null);
    setBuscaErro(null);
    if (!siconfi || !competencia) {
      setHomologada(null);
      return;
    }
    let cancelled = false;
    api
      .homologada(siconfi, competencia)
      .then((data) => {
        if (!cancelled) setHomologada(data);
      })
      .catch(() => {
        if (!cancelled) setHomologada(null);
      });
    return () => {
      cancelled = true;
    };
  }, [siconfi, competencia]);

  useEffect(() => {
    if (!siconfi) {
      setEnvios([]);
      return;
    }
    let cancelled = false;
    api
      .envios(siconfi)
      .then((data) => {
        if (!cancelled) setEnvios(data);
      })
      .catch(() => {
        if (!cancelled) setEnvios([]);
      });
    return () => {
      cancelled = true;
    };
  }, [siconfi, run?.execucao_id, exclusoes]);

  useEffect(() => {
    if (!siconfi) return;
    let cancelled = false;
    api
      .scoreHistory(siconfi, 6)
      .then((data) => {
        if (!cancelled) {
          setHistory(data);
          setHistoryError(null);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          const msg = err instanceof ApiError ? err.userMessage : 'Erro ao carregar histórico.';
          setHistoryError(msg);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [siconfi, run?.execucao_id]);

  async function handleFile(file: File): Promise<void> {
    let summary: RunSummary;
    try {
      try {
        summary = await api.run(file, { ano, mes });
      } catch (err) {
        if (!(err instanceof PreviaExistenteError)) throw err;
        const ok = window.confirm(
          `Já existe prévia de ${mesAno(err.competencia)} enviada por ${err.enviadoPor ?? 'alguém'} ` +
            `em ${quando(err.enviadoEm)}. Substituir?`,
        );
        if (!ok) return;
        summary = await api.run(file, { ano, mes, substituir: true });
      }
    } catch (err) {
      throw err instanceof ApiError ? new Error(err.userMessage) : err;
    }
    setRun(summary);
    setLastRun(summary);
  }

  async function buscarHomologada(): Promise<void> {
    if (!siconfi || !competencia || buscando) return;
    setBuscando(true);
    setBuscaErro(null);
    try {
      const resumo = await api.buscarHomologada(siconfi, competencia);
      setBuscaRun(resumo);
      setHomologada(await api.homologada(siconfi, competencia));
      setExclusoes((n) => n + 1); // recarrega o histórico (a busca entra nele)
    } catch (err) {
      setBuscaErro(
        err instanceof ApiError && (err.status === 404 || err.status === 502)
          ? err.detail
          : err instanceof ApiError
            ? err.userMessage
            : 'Não foi possível buscar no SICONFI.',
      );
    } finally {
      setBuscando(false);
    }
  }

  async function apagarPrevia(): Promise<void> {
    if (!siconfi || !competencia || apagando) return;
    if (!window.confirm(`Apagar a prévia de ${mesAno(competencia)}? As pendências do mês somem junto.`)) return;
    setApagando(true);
    try {
      await api.deletePrevia(siconfi, competencia);
      setPrevia(null);
      setRun(null);
      setExclusoes((n) => n + 1);
      const restantes = await api.competencias(siconfi);
      if (restantes.length > 0) setCurrent(siconfi, restantes[0].competencia);
      else reset();
    } catch (err) {
      window.alert(err instanceof ApiError ? err.userMessage : 'Não foi possível apagar a prévia.');
    } finally {
      setApagando(false);
    }
  }

  return (
    <div className="samid-stack">
      <div className="samid-grid-cols-3">
        <section className="samid-card">
          <div className="samid-card-head">
            <div>
              <div className="samid-eyebrow">Importar MSC</div>
              <h2 className="samid-card-title">Nova execução</h2>
            </div>
          </div>
          <div className="samid-compare-pickers" style={{ marginBottom: 12 }}>
            <label>
              <div className="samid-eyebrow">Mês</div>
              <select
                className="samid-select"
                value={mes}
                onChange={(e) => setEscolha({ ano, mes: Number(e.target.value) })}
              >
                {MESES.map((nome, i) => (
                  <option key={nome} value={i + 1}>
                    {nome}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <div className="samid-eyebrow">Ano</div>
              <input
                className="samid-input"
                type="number"
                min={2000}
                max={2100}
                value={ano}
                onChange={(e) => setEscolha({ ano: Number(e.target.value), mes })}
                style={{ width: 96 }}
              />
            </label>
          </div>
          <UploadDrop onFile={handleFile} />
          {previa && (
            <div className="samid-muted" style={{ marginTop: 12 }}>
              Prévia de {mesAno(previa.competencia)} enviada por {previa.enviado_por ?? '—'} em{' '}
              {quando(previa.enviado_em)}.{' '}
              <button
                type="button"
                className="samid-btn samid-btn-ghost"
                onClick={() => void apagarPrevia()}
                disabled={apagando}
              >
                {apagando ? 'Apagando...' : 'Apagar prévia'}
              </button>
            </div>
          )}
          {siconfi && competencia && (
            <div className="samid-muted" style={{ marginTop: 12 }}>
              Homologada (SICONFI) de {mesAno(competencia)}:{' '}
              {homologada
                ? `buscada por ${homologada.enviado_por ?? '—'} em ${quando(homologada.enviado_em)}.`
                : 'ainda não buscada.'}{' '}
              <button
                type="button"
                className="samid-btn samid-btn-ghost"
                onClick={() => void buscarHomologada()}
                disabled={buscando}
              >
                {buscando ? 'Buscando no SICONFI...' : homologada ? 'Buscar de novo' : 'Buscar no SICONFI'}
              </button>
              {buscaRun && (
                <div style={{ marginTop: 4 }}>
                  Score {buscaRun.score.pontuacao.toFixed(1)} ({buscaRun.score.banda}) ·{' '}
                  {buscaRun.total_pendencias.toLocaleString('pt-BR')} pendência(s) na homologada.
                </div>
              )}
              {buscaErro && (
                <div className="samid-pill samid-pill-erro" role="alert" style={{ marginTop: 4 }}>
                  {buscaErro}
                </div>
              )}
            </div>
          )}
          {run && run.competencia === competencia && (
            <>
              <div className="samid-kv" style={{ marginTop: 16 }}>
                <div>
                  <dt>Status</dt>
                  <dd>
                    <Sev level={run.status === 'OK' ? 'INFO' : run.status === 'PARCIAL' ? 'ALERTA' : 'ERRO'} />
                  </dd>
                </div>
                <div>
                  <dt>Competência</dt>
                  <dd className="mono">{run.competencia}</dd>
                </div>
                <div>
                  <dt>Ente</dt>
                  <dd className="mono">{run.siconfi}</dd>
                </div>
                <div>
                  <dt>Pendências</dt>
                  <dd className="mono">{run.total_pendencias.toLocaleString('pt-BR')}</dd>
                </div>
              </div>
            </>
          )}
        </section>

        <section className="samid-card samid-score-card">
          <div className="samid-card-head">
            <div>
              <div className="samid-eyebrow">Score de Conformidade</div>
              <h2 className="samid-card-title">{competencia ?? '—'}</h2>
            </div>
          </div>
          {summary ? (
            <>
              <ScoreBadge pontuacao={summary.score.pontuacao} banda={summary.score.banda} size="lg" />
              {summary.score_ajustado && (
                <p className="samid-muted" style={{ margin: '8px 0 0' }}>
                  Sem as {summary.total_dispensadas.toLocaleString('pt-BR')} pendência(s) dispensada(s):{' '}
                  <strong className="mono">{summary.score_ajustado.pontuacao.toFixed(1)}</strong> (
                  {summary.score_ajustado.banda})
                </p>
              )}
              <div className="samid-score-breakdown">
                {Object.entries(summary.score.dimensions).map(([key, dim]) => (
                  <div
                    key={key}
                    className="samid-score-row"
                    role="button"
                    tabIndex={0}
                    style={{ cursor: 'pointer' }}
                    title={`Ver pendências de ${dim.dimension}`}
                    onClick={() => navigate(`/pendencias?dimensao=${encodeURIComponent(dim.dimension)}`)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        navigate(`/pendencias?dimensao=${encodeURIComponent(dim.dimension)}`);
                      }
                    }}
                  >
                    <div className="samid-score-dim">{dim.dimension}</div>
                    <div className="samid-score-bar">
                      <div style={{ width: `${(dim.score * 100).toFixed(1)}%` }} />
                    </div>
                    <div className="samid-score-pct">{(dim.score * 100).toFixed(0)}%</div>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <p className="samid-muted">
              Faça upload de um CSV MSC para calcular o score da competência.
            </p>
          )}
        </section>

        <section className="samid-card">
          <div className="samid-card-head">
            <div>
              <div className="samid-eyebrow">Evolução · 6 meses</div>
              <h2 className="samid-card-title">Linha do tempo</h2>
            </div>
          </div>
          {historyError ? (
            <p className="samid-muted">Ainda não há histórico para este ente.</p>
          ) : history && history.points.length > 0 ? (
            <ScoreChart points={history.points} />
          ) : (
            <p className="samid-muted">Nenhum período persistido ainda.</p>
          )}
        </section>
      </div>

      <section className="samid-card">
        <div className="samid-card-head">
          <div>
            <div className="samid-eyebrow">Top 8 regras violadas</div>
            <h2 className="samid-card-title">
              {summary ? `${summary.total_pendencias.toLocaleString('pt-BR')} pendência(s) na competência` : 'Aguardando execução'}
            </h2>
          </div>
        </div>
        {summary && summary.top_regras.length > 0 ? (
          <div className="samid-bars">
            {summary.top_regras.map((r) => {
              const max = summary.top_regras[0].pendencias || 1;
              const pct = (r.pendencias / max) * 100;
              const fillClass =
                r.severidade_max === 'ERRO'
                  ? 'samid-bar-erro'
                  : r.severidade_max === 'ALERTA'
                    ? 'samid-bar-alerta'
                    : 'samid-bar-info';
              return (
                <div
                  key={r.regra_id}
                  className="samid-bar-row"
                  role="button"
                  tabIndex={0}
                  onClick={() => openRule(r.regra_id)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') openRule(r.regra_id);
                  }}
                >
                  <div className="samid-bar-rid">{r.regra_id}</div>
                  <div className="samid-bar-nome">{r.regra_nome}</div>
                  <DimTag name={r.dimensao} />
                  <Sev level={r.severidade_max} />
                  <div className="samid-bar-track">
                    <div className={`samid-bar-fill ${fillClass}`} style={{ width: `${pct}%` }} />
                  </div>
                  <div className="samid-bar-qty">{r.pendencias.toLocaleString('pt-BR')}</div>
                </div>
              );
            })}
          </div>
        ) : summary ? (
          <p className="samid-muted">Sem regras violadas — parabéns.</p>
        ) : (
          <p className="samid-muted">A lista aparece após a primeira execução.</p>
        )}
      </section>
      <section className="samid-card">
        <div className="samid-card-head">
          <div>
            <div className="samid-eyebrow">Prévias · {siconfi ?? '—'}</div>
            <h2 className="samid-card-title">Histórico de envios</h2>
          </div>
        </div>
        {envios.length > 0 ? (
          <table className="samid-table samid-table-dense">
            <thead>
              <tr>
                <th>Quando</th>
                <th>Competência</th>
                <th>Ação</th>
                <th>Quem</th>
              </tr>
            </thead>
            <tbody>
              {envios.map((e) => (
                <tr key={`${e.em}-${e.acao}-${e.competencia}`}>
                  <td className="mono">{quando(e.em)}</td>
                  <td className="mono">{mesAno(e.competencia)}</td>
                  <td>{ACOES[e.acao]}</td>
                  <td>{e.usuario ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="samid-muted">Nenhum envio registrado para este ente.</p>
        )}
      </section>
    </div>
  );
}

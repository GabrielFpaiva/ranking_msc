// Testes da Home na parte de prévia (F7-10): mês escolhido, confirmação de substituição e exclusão.

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { PreviaExistenteError, api } from '../api/client';
import type { RunSummary } from '../types';
import { Home } from './Home';

vi.mock('../api/client', async (importOriginal) => {
  const mod = await importOriginal<typeof import('../api/client')>();
  return {
    ...mod,
    api: {
      ...mod.api,
      run: vi.fn(),
      previa: vi.fn(),
      deletePrevia: vi.fn(),
      envios: vi.fn(),
      homologada: vi.fn(),
      buscarHomologada: vi.fn(),
      competencias: vi.fn(),
      summary: vi.fn(),
      scoreHistory: vi.fn(),
    },
  };
});

const setCurrent = vi.fn();
const reset = vi.fn();
vi.mock('../store/useMCRA', () => ({
  useMCRA: () => ({
    siconfi: '2507507EX',
    competencia: '2025-11',
    lastRun: null,
    setLastRun: vi.fn(),
    setCurrent,
    reset,
  }),
}));

vi.mock('../store/useDrawer', () => ({ useDrawer: () => ({ openRule: vi.fn() }) }));

const RUN = {
  execucao_id: 'e1',
  siconfi: '2507507EX',
  competencia: '2025-11',
  status: 'OK',
  total_pendencias: 3,
} as RunSummary;

function renderHome() {
  return render(
    <MemoryRouter>
      <Home />
    </MemoryRouter>,
  );
}

async function enviarCsv() {
  const input = document.querySelector('input[type="file"]') as HTMLInputElement;
  await userEvent.upload(input, new File(['x'], 'msc.csv', { type: 'text/csv' }));
}

describe('Home — prévia do mês', () => {
  beforeEach(() => {
    vi.mocked(api.previa).mockResolvedValue({
      siconfi: '2507507EX',
      competencia: '2025-11',
      enviado_por: 'ana',
      enviado_em: '2026-11-20T13:00:00+00:00',
    });
    vi.mocked(api.envios).mockResolvedValue([
      { competencia: '2025-11', origem: 'previa', acao: 'substituicao', usuario: 'bia', em: '2026-11-21T13:00:00+00:00' },
      { competencia: '2025-11', origem: 'previa', acao: 'envio', usuario: 'ana', em: '2026-11-20T13:00:00+00:00' },
    ]);
    vi.mocked(api.homologada).mockResolvedValue(null);
    vi.mocked(api.summary).mockRejectedValue(new Error('sem resumo'));
    vi.mocked(api.scoreHistory).mockRejectedValue(new Error('sem histórico'));
  });

  afterEach(() => vi.restoreAllMocks());

  it('mostra quem enviou a prévia do mês ativo', async () => {
    renderHome();
    expect(await screen.findByText(/Prévia de 11\/2025 enviada por ana/)).toBeTruthy();
  });

  it('busca a homologada no SICONFI e mostra score e data da busca', async () => {
    vi.mocked(api.buscarHomologada).mockResolvedValue({
      ...RUN,
      total_pendencias: 12,
      score: { pontuacao: 91.5, banda: 'A' },
    } as RunSummary);
    renderHome();
    await userEvent.click(await screen.findByRole('button', { name: 'Buscar no SICONFI' }));
    vi.mocked(api.homologada).mockResolvedValue({
      siconfi: '2507507EX', competencia: '2025-11', enviado_por: 'ana', enviado_em: '2026-11-29T15:00:00+00:00',
    });
    expect(await screen.findByText(/Score 91\.5 \(A\)/)).toBeTruthy();
    expect(api.buscarHomologada).toHaveBeenCalledWith('2507507EX', '2025-11');
  });

  it('lista o histórico de envios do ente', async () => {
    renderHome();
    expect(await screen.findByText('Substituição')).toBeTruthy();
    expect(screen.getByText('Envio')).toBeTruthy();
    expect(screen.getByText('bia')).toBeTruthy();
  });

  it('envia o mês escolhido e, com prévia existente, só substitui após confirmar', async () => {
    vi.mocked(api.run)
      .mockRejectedValueOnce(new PreviaExistenteError('2025-11', 'ana', '2026-11-20T13:00:00+00:00'))
      .mockResolvedValueOnce(RUN);
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(true);
    renderHome();
    await userEvent.selectOptions(screen.getByLabelText('Mês'), '11');
    await userEvent.clear(screen.getByLabelText('Ano'));
    await userEvent.type(screen.getByLabelText('Ano'), '2025');

    await enviarCsv();

    await waitFor(() => expect(api.run).toHaveBeenCalledTimes(2));
    expect(confirm.mock.calls[0][0]).toMatch(/Já existe prévia de 11\/2025 enviada por ana/);
    expect(vi.mocked(api.run).mock.calls[0][1]).toEqual({ ano: 2025, mes: 11 });
    expect(vi.mocked(api.run).mock.calls[1][1]).toEqual({ ano: 2025, mes: 11, substituir: true });
  });

  it('cancelar a confirmação não reenvia', async () => {
    vi.mocked(api.run).mockRejectedValueOnce(new PreviaExistenteError('2025-11', 'ana', null));
    vi.spyOn(window, 'confirm').mockReturnValue(false);
    renderHome();
    await enviarCsv();
    await waitFor(() => expect(window.confirm).toHaveBeenCalled());
    expect(api.run).toHaveBeenCalledTimes(1);
  });

  it('apagar a prévia troca para a competência restante', async () => {
    vi.mocked(api.deletePrevia).mockResolvedValue();
    vi.mocked(api.competencias).mockResolvedValue([
      { siconfi: '2507507EX', competencia: '2025-10', has_resultado: true },
    ]);
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    renderHome();
    await userEvent.click(await screen.findByRole('button', { name: 'Apagar prévia' }));
    await waitFor(() => expect(setCurrent).toHaveBeenCalledWith('2507507EX', '2025-10'));
    expect(api.deletePrevia).toHaveBeenCalledWith('2507507EX', '2025-11');
    expect(reset).not.toHaveBeenCalled();
    await waitFor(() => expect(api.envios).toHaveBeenCalledTimes(2)); // histórico recarrega
  });
});

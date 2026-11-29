// Testes da tela do mês (F7-13): prévia × homologada lado a lado.

import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { api } from '../api/client';
import type { Summary } from '../types';
import { Mes } from './Mes';

vi.mock('../api/client', async (importOriginal) => {
  const mod = await importOriginal<typeof import('../api/client')>();
  return {
    ...mod,
    api: { ...mod.api, summary: vi.fn(), previa: vi.fn(), homologada: vi.fn(), buscarHomologada: vi.fn() },
  };
});

vi.mock('../store/useMCRA', () => ({
  useMCRA: () => ({ siconfi: '2507507EX', competencia: '2025-11' }),
}));

function resumo(pontuacao: number, total: number): Summary {
  return {
    siconfi: '2507507EX',
    competencia: '2025-11',
    total_pendencias: total,
    score: {
      pontuacao,
      banda: 'B',
      dimensions: {},
      regras_executadas: 78,
      regras_falhas_erro: 0,
      regras_falhas_alerta: 0,
    },
    top_regras: [],
  } as unknown as Summary;
}

describe('Mes', () => {
  beforeEach(() => {
    vi.mocked(api.previa).mockResolvedValue({
      siconfi: '2507507EX', competencia: '2025-11', enviado_por: 'ana', enviado_em: '2026-11-20T13:00:00+00:00',
    });
    vi.mocked(api.summary).mockImplementation((_s, _c, origem) =>
      origem === 'homologada' ? Promise.reject(new Error('404')) : Promise.resolve(resumo(80, 120)),
    );
    vi.mocked(api.homologada).mockResolvedValue(null);
  });

  afterEach(() => vi.restoreAllMocks());

  it('mostra a prévia com score e a homologada ainda não buscada', async () => {
    render(<Mes />);
    const previa = await screen.findByRole('region', { name: 'Prévia' });
    expect(await within(previa).findByText('120 pendência(s)')).toBeTruthy();
    expect(within(previa).getByText(/Enviada por ana/)).toBeTruthy();
    const homologada = screen.getByRole('region', { name: 'Homologada' });
    expect(within(homologada).getByText('Homologada ainda não buscada.')).toBeTruthy();
    expect(screen.queryByText(/Diferença de score/)).toBeNull();
  });

  it('buscar no SICONFI preenche a homologada e mostra a diferença de score', async () => {
    vi.mocked(api.buscarHomologada).mockImplementation(async () => {
      vi.mocked(api.homologada).mockResolvedValue({
        siconfi: '2507507EX', competencia: '2025-11', enviado_por: 'bia', enviado_em: '2026-11-29T15:00:00+00:00',
      });
      vi.mocked(api.summary).mockImplementation((_s, _c, origem) =>
        Promise.resolve(origem === 'homologada' ? resumo(92.5, 40) : resumo(80, 120)),
      );
      return {} as never;
    });
    render(<Mes />);
    await userEvent.click(await screen.findByRole('button', { name: 'Buscar no SICONFI' }));
    const homologada = screen.getByRole('region', { name: 'Homologada' });
    expect(await within(homologada).findByText('40 pendência(s)')).toBeTruthy();
    expect(within(homologada).getByText(/Buscada por bia/)).toBeTruthy();
    await waitFor(() => expect(screen.getByText('+12.5')).toBeTruthy());
    expect(api.buscarHomologada).toHaveBeenCalledWith('2507507EX', '2025-11');
  });
});

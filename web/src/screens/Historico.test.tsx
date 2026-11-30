// Testes do histórico do score (F7-17).

import { render, screen, within } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';

import { api } from '../api/client';
import { Historico } from './Historico';

vi.mock('../api/client', async (importOriginal) => {
  const mod = await importOriginal<typeof import('../api/client')>();
  return { ...mod, api: { ...mod.api, historicoScore: vi.fn() } };
});
vi.mock('../store/useMCRA', () => ({ useMCRA: () => ({ siconfi: '2507507EX' }) }));

const EM = '2026-11-29T15:00:00+00:00';

describe('Historico', () => {
  it('mostra prévia, homologada e a diferença por mês', async () => {
    vi.mocked(api.historicoScore).mockResolvedValue([
      {
        competencia: '2025-12',
        previa: { pontuacao: 80, banda: 'B', calculado_em: EM },
        homologada: { pontuacao: 92.5, banda: 'A', calculado_em: EM },
      },
      { competencia: '2025-11', previa: { pontuacao: 70, banda: 'C', calculado_em: EM }, homologada: null },
    ]);
    render(<Historico />);
    const dez = (await screen.findByText('12/2025')).closest('tr') as HTMLElement;
    expect(within(dez).getByText('+12.5')).toBeTruthy();
    expect(within(dez).getByText('92.5')).toBeTruthy();
    const nov = screen.getByText('11/2025').closest('tr') as HTMLElement;
    expect(within(nov).getByText('70.0')).toBeTruthy();
    expect(within(nov).getAllByText('—')).toHaveLength(2);
    expect(api.historicoScore).toHaveBeenCalledWith('2507507EX');
  });

  it('sem score ainda mostra orientação', async () => {
    vi.mocked(api.historicoScore).mockResolvedValue([]);
    render(<Historico />);
    expect(await screen.findByText(/Nenhum score ainda/)).toBeTruthy();
  });
});

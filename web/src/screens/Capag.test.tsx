// Testes da CAPAG estimada (F7-19).

import { render, screen, within } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';

import { api } from '../api/client';
import { Capag } from './Capag';

vi.mock('../api/client', async (importOriginal) => {
  const mod = await importOriginal<typeof import('../api/client')>();
  return { ...mod, api: { ...mod.api, capag: vi.fn() } };
});
vi.mock('../store/useMCRA', () => ({ useMCRA: () => ({ siconfi: '2507507EX' }) }));

describe('Capag', () => {
  it('mostra nota, nota com ICF A e os três indicadores', async () => {
    vi.mocked(api.capag).mockResolvedValue({
      ano: 2025,
      indicadores: [
        { nome: 'Endividamento', valor: 0.260358, nota: 'A' },
        { nome: 'Poupança corrente', valor: 0.891227, nota: 'B' },
        { nome: 'Liquidez relativa', valor: 0.030523, nota: 'B' },
      ],
      nota: 'B',
      nota_se_icf_a: 'B+',
    });
    render(<Capag />);
    expect(await screen.findByText(/B\+ se o ICF do Ranking for A/)).toBeTruthy();
    const linha = screen.getByText('Endividamento').closest('tr') as HTMLElement;
    expect(within(linha).getByText('26,04%')).toBeTruthy();
    expect(screen.getByText(/a nota oficial é do Tesouro/)).toBeTruthy();
    expect(api.capag).toHaveBeenCalledWith('2507507EX', new Date().getFullYear() - 1);
  });
});

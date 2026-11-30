// Testes do balancete (F7-16).

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { ApiError, api } from '../api/client';
import type { Balancete, LinhaBalancete } from '../types';
import { BalanceteScreen } from './Balancete';

vi.mock('../api/client', async (importOriginal) => {
  const mod = await importOriginal<typeof import('../api/client')>();
  return { ...mod, api: { ...mod.api, balancete: vi.fn() } };
});
vi.mock('../store/useMCRA', () => ({
  useMCRA: () => ({ siconfi: '2507507EX', competencia: '2025-11' }),
}));
const openConta = vi.fn();
vi.mock('../store/useDrawer', () => ({ useDrawer: () => ({ openConta }) }));

function linha(conta: string, titulo: string, nivel: LinhaBalancete['nivel'], pendencias = 0): LinhaBalancete {
  return { conta_contabil: conta, titulo, nivel, saldo_inicial: 0, debito: 10, credito: 5, saldo_final: 5, pendencias };
}

const DADOS: Balancete = {
  siconfi: '2507507EX',
  competencia: '2025-11',
  origem: 'previa',
  contas: [
    linha('111110200', 'BANCOS CONTA MOVIMENTO', 'conta', 2),
    linha('211110100', 'SALÁRIOS A PAGAR', 'conta'),
  ],
  totais: [linha('100000000', 'ATIVO', 'classe', 2), linha('110000000', 'ATIVO CIRCULANTE', 'grupo', 2)],
};

describe('Balancete', () => {
  afterEach(() => vi.clearAllMocks());

  it('mostra totais e contas; busca por título ou conta e filtra pendência', async () => {
    vi.mocked(api.balancete).mockResolvedValue(DADOS);
    render(<BalanceteScreen />);
    expect(await screen.findByText('ATIVO CIRCULANTE')).toBeTruthy();
    expect(screen.getByText('2 conta(s)')).toBeTruthy();

    await userEvent.type(screen.getByLabelText('Buscar conta'), 'salário');
    expect(screen.getByText('1 conta(s)')).toBeTruthy();
    expect(screen.getByText('211110100')).toBeTruthy();

    await userEvent.clear(screen.getByLabelText('Buscar conta'));
    await userEvent.type(screen.getByLabelText('Buscar conta'), '1.1.1');
    expect(screen.getByText('111110200')).toBeTruthy();
    expect(screen.queryByText('211110100')).toBeNull();

    await userEvent.clear(screen.getByLabelText('Buscar conta'));
    await userEvent.click(screen.getByRole('checkbox', { name: 'Só contas com pendência' }));
    expect(screen.getByText('1 conta(s)')).toBeTruthy();

    await userEvent.click(screen.getByText('111110200'));
    expect(openConta).toHaveBeenCalledWith('111110200');
  });

  it('troca para a homologada e avisa quando ainda não foi buscada', async () => {
    vi.mocked(api.balancete).mockImplementation((_s, _c, origem) =>
      origem === 'homologada' ? Promise.reject(new ApiError(404, 'x')) : Promise.resolve(DADOS),
    );
    render(<BalanceteScreen />);
    await screen.findByText('ATIVO CIRCULANTE');
    await userEvent.click(screen.getByRole('radio', { name: 'Homologada' }));
    expect(await screen.findByText('Homologada ainda não buscada neste mês.')).toBeTruthy();
    await waitFor(() => expect(api.balancete).toHaveBeenLastCalledWith('2507507EX', '2025-11', 'homologada'));
  });
});

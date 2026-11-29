// Testes da lista de dispensadas (F7-14).

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { api } from '../api/client';
import { Dispensadas } from './Dispensadas';

vi.mock('../api/client', async (importOriginal) => {
  const mod = await importOriginal<typeof import('../api/client')>();
  return { ...mod, api: { ...mod.api, dispensadas: vi.fn(), desfazerDispensa: vi.fn() } };
});

const ITEM = {
  regra_id: 'R082', conta_contabil: '111110200', motivo: 'conta encerrada', usuario: 'ana',
  dispensada_em: '2026-11-29T15:00:00+00:00',
};

describe('Dispensadas', () => {
  afterEach(() => vi.restoreAllMocks());

  it('lista com motivo e quem, e desfazer recarrega', async () => {
    vi.mocked(api.dispensadas).mockResolvedValueOnce([ITEM]).mockResolvedValueOnce([]);
    vi.mocked(api.desfazerDispensa).mockResolvedValue();
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    render(<Dispensadas />);
    expect(await screen.findByText('conta encerrada')).toBeTruthy();
    expect(screen.getByText('ana')).toBeTruthy();

    await userEvent.click(screen.getByRole('button', { name: 'Desfazer' }));

    expect(api.desfazerDispensa).toHaveBeenCalledWith('R082', '111110200');
    await waitFor(() => expect(screen.getByText(/Nenhuma pendência dispensada/)).toBeTruthy());
  });
});

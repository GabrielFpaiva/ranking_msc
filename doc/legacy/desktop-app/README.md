# Aplicativo desktop (aposentado em 29/11/2026, F7-09)

De 21/09/2026 a 29/11/2026 o MCRA foi entregue como instalador Windows (pywebview +
PyInstaller + Inno Setup), com dados em `%LOCALAPPDATA%\MCRA` em cada máquina. A Fase 7
trocou isso por um site único (Render + Supabase): ver `doc/2026-11-27-fase7-mcra-web-design.md`.

Conteúdo, com os caminhos que tinha na raiz do repositório:

- `desktop/` — launcher, servidor local e bootstrap da config.
- `installer/mcra.iss`, `mcra.spec` — instalador e empacotamento.
- `.github/workflows/release.yml` — workflow `Release desktop`.
- `scripts/seed_users.py`, `config/settings.desktop.yaml` — template de usuários embutido.
- `tests/` — testes dessas peças. O pytest coleta só `tests/` da raiz, então ficam inertes.

Nada aqui é usado pelo build atual.

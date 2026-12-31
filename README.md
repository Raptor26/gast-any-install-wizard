# gast-any-wizard

Интерактивный кроссплатформенный wizard установки [gast-any](https://github.com/paul-gauthier/grep-ast)
(grep-ast) с выбором версии tree-sitter-language-pack:

- **1.29.0** — свежая, грамматики скачиваются по сети при первом вызове (нужен интернет);
- **0.13.0** — грамматики внутри пакета, полностью офлайн.

Ставит изолированное окружение, создаёт обёртку `gast-any` с дополнительными
C++-расширениями (`.hh`, `.ipp`, `.inl`, `.tpp`, `.tcc`, `.C`, `.cp`) и проверяет
результат: загрузку парсера `cpp` и поиск с контекстом. Идемпотентен — повторный
запуск продолжает с уже сделанным. Зависимостей нет, только стандартная библиотека.

## Запуск без клонирования (нужен Python 3.9+)

```bash
# macOS / Linux
pipx run --spec git+https://github.com/Raptor26/gast-any-install-wizard gast-any-install
# или
uvx --from git+https://github.com/Raptor26/gast-any-install-wizard gast-any-install
```

```powershell
# Windows (сначала установите Python: winget install Python.Python.3.13)
pipx run --spec git+https://github.com/Raptor26/gast-any-install-wizard gast-any-install
```

## Запуск из клона

```bash
git clone https://github.com/Raptor26/gast-any-install-wizard
cd gast-any-install-wizard
python3 -m gast_any_wizard        # macOS/Linux
py -m gast_any_wizard             # Windows
```

## Ветки по ОС

| ОС | Окружение | Обёртка |
| --- | --- | --- |
| macOS | Homebrew python3 + pipx (`~/.local/pipx/venvs/grep-ast`) | `~/.local/bin/gast-any` |
| Linux | собственный venv `~/.local/share/gast-any/venv` (без pipx, без проблем PEP 668) | `~/.local/bin/gast-any` |
| Windows | собственный venv `%LOCALAPPDATA%\gast-any\venv` | `~/.local/bin/gast-any.cmd` |

После установки: `gast-any <identifier> <files...>` (откройте новый терминал,
если `~/.local/bin` ещё не в PATH).

## Важно

`pipx reinstall/upgrade grep-ast` может притянуть более свежую
tree-sitter-language-pack 1.29.x, которой нужен интернет для загрузки грамматик.
После любой такой переустановки запустите wizard ещё раз и при заблокированной
сети выберите вариант 2 (0.13.0, офлайн).

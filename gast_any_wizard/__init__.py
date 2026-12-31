#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gast-any: установка на любой ОС (grep-ast + tree-sitter-language-pack).

Только стандартная библиотека, зависимостей нет.

Запуск:
  pipx run --spec git+https://github.com/Raptor26/gast-any-install-wizard gast-any-install
  uvx --from git+https://github.com/Raptor26/gast-any-install-wizard gast-any-install
  python -m gast_any_wizard          (из клона репозитория)

Ветки:
  macOS   — Homebrew + pipx (как в bash-версии, переиспользует существующее окружение).
  Linux   — собственный venv от интерпретатора, под которым запущен wizard
            (не зависит от pipx и PEP 668).
  Windows — собственный venv в %LOCALAPPDATA%\\gast-any\\venv, обёртка gast-any.cmd.

Идемпотентен: повторный запуск переиспользует окружение и спрашивает перед
перезаписью обёртки. Прервать можно Ctrl-C в любой момент.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import time
import venv
import webbrowser
from pathlib import Path

if sys.version_info < (3, 9):
    sys.exit("Нужен Python 3.9+ (запустите wizard более свежим интерпретатором).")

IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"
HOME = Path.home()
GREP_AST_SPEC = "grep-ast==0.8.1"
PARSER_TIMEOUT_S = 300  # лимит ожидания сетевой загрузки грамматик (1.29.x)

# ──────────────────────────────────────────────────────────────────────────
# Мини-библиотека UX (аналог bash-библиотеки wizard).
# ──────────────────────────────────────────────────────────────────────────

if IS_WIN:
    os.system("")  # включает обработку ANSI-escape в консоли Windows 10+

_TTY = sys.stdout.isatty()
if _TTY:
    BOLD, DIM, RESET = "\033[1m", "\033[2m", "\033[0m"
    BLUE, GREEN, YELLOW = "\033[34m", "\033[32m", "\033[33m"
else:
    BOLD = DIM = RESET = BLUE = GREEN = YELLOW = ""

TOTAL_STAGES = 5
_STAGE_INDEX = 0
DONE = []      # что сделано за этот запуск (для итогового экрана)
SKIPPED = []   # что осталось сделать вручную


def _clear():
    if _TTY:
        print("\033[2J\033[3J\033[H", end="", flush=True)


def say(msg):
    print(f"  {msg}")


def step(msg):
    print(f"  {BLUE}•{RESET} {msg}")


def note(msg):
    print(f"  {DIM}{msg}{RESET}")


def warn(msg):
    print(f"  {YELLOW}⚠ {msg}{RESET}")


def die(msg):
    warn(msg)
    sys.exit(1)


def pause(msg="Нажмите Enter, чтобы продолжить"):
    try:
        input(f"  {DIM}{msg}{RESET} ")
    except EOFError:
        pass


def confirm(question):
    try:
        reply = input(f"  {YELLOW}? {question} [y/N] {RESET}").strip().lower()
    except EOFError:
        return False
    return reply in ("y", "yes", "д", "да")


def open_url(url):
    print(f"  {GREEN}↗ opening{RESET} {url}")
    try:
        if not webbrowser.open(url):
            warn(f"не удалось открыть браузер — откройте вручную: {url}")
    except Exception:
        warn(f"не удалось открыть браузер — откройте вручную: {url}")


def banner(title):
    _clear()
    print(f"\n{BOLD}{BLUE}  {title}{RESET}")
    print(f"{DIM}  {TOTAL_STAGES} stages{RESET}\n")
    print(f"{DIM}  Wizard ведёт по шагам и проверяет результат каждого этапа.")
    print(f"  Прервать — Ctrl-C; повторный запуск продолжает с уже сделанным.{RESET}")
    pause("Готовы начать?")


def stage(name):
    global _STAGE_INDEX
    _clear()
    _STAGE_INDEX += 1
    print(f"\n{BOLD}{BLUE}▸ Stage {_STAGE_INDEX}/{TOTAL_STAGES} · {name}{RESET}")


def finish():
    _clear()
    print(f"\n{BOLD}{GREEN}  ✓ Установка завершена{RESET}")
    for item in DONE:
        note(f"  ✓ {item}")
    if SKIPPED:
        print()
        warn("осталось сделать вручную:")
        for item in SKIPPED:
            note(f"  - {item}")
    print()


def run(cmd, **kw):
    """Запуск с наследованием stdout/stderr; падение завершает wizard."""
    printable = " ".join(str(c) for c in cmd)
    note(f"$ {printable}")
    try:
        subprocess.run([str(c) for c in cmd], check=True, **kw)
    except subprocess.CalledProcessError as e:
        die(f"команда завершилась с кодом {e.returncode}: {printable}")
    except FileNotFoundError:
        die(f"команда не найдена: {cmd[0]}")


def capture(cmd, **kw):
    return subprocess.run(
        [str(c) for c in cmd], capture_output=True, text=True, **kw
    )


def which(name):
    return shutil.which(name)


# ──────────────────────────────────────────────────────────────────────────
# Этап 1: предпосылки (разные ветки по ОС).
# ──────────────────────────────────────────────────────────────────────────


def stage1_prerequisites():
    stage("Предпосылки: Python и инструментарий")
    if IS_MAC:
        return stage1_macos()
    if IS_WIN:
        return stage1_windows()
    return stage1_linux()


def stage1_macos():
    if not which("brew"):
        warn("Homebrew не найден — без него дальнейшие шаги невозможны.")
        say("Установите Homebrew (потребуется пароль администратора):")
        open_url("https://brew.sh")
        step("Скопируйте команду установки с сайта и выполните её в отдельном терминале.")
        pause("Нажмите Enter, когда Homebrew установлен")
        if not which("brew"):
            die("brew всё ещё не в PATH. Откройте новый терминал и перезапустите wizard.")
    say("Homebrew: " + capture(["brew", "--version"]).stdout.splitlines()[0])

    prefix = capture(["brew", "--prefix"]).stdout.strip()
    py = Path(prefix) / "bin" / "python3"
    if not os.access(py, os.X_OK):
        say("brew python3 не найден — установлю крайний python3 из Homebrew.")
        if confirm("Выполнить brew install python3?"):
            run(["brew", "install", "python3"])
        else:
            die("Без brew python3 установка не продолжается.")
    outdated = capture(["brew", "outdated", "--quiet", "python3"])
    if outdated.returncode == 0 and outdated.stdout.strip():
        say("В Homebrew доступен более свежий python3.")
        if confirm("Выполнить brew upgrade python3? (может затронуть другие venv, привязанные к старой версии)"):
            run(["brew", "upgrade", "python3"])
    if not os.access(py, os.X_OK):
        die(f"Не найден интерпретатор: {py}")
    say(f"python3: {py} ({capture([py, '--version']).stdout.strip()})")

    if not which("pipx"):
        say("pipx не найден — установлю через Homebrew.")
        if confirm("Выполнить brew install pipx?"):
            run(["brew", "install", "pipx"])
        else:
            die("Без pipx установка не продолжается.")
    run(["pipx", "ensurepath"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    note("pipx ensurepath: ~/.local/bin добавлен в PATH (в уже открытых терминалах — после перезапуска).")
    say("pipx: " + capture(["pipx", "--version"]).stdout.strip())
    pause("Предпосылки готовы. Enter — дальше")
    return {"mode": "pipx", "base_py": py}


def stage1_linux():
    base = Path(sys.executable).resolve()
    say(f"Python wizard: {base} ({sys.version.split()[0]})")
    # venv должен уметь создавать окружения с pip (Debian/Ubuntu: пакет python3-venv).
    probe = capture([base, "-m", "ensurepip", "--version"])
    if probe.returncode != 0:
        warn("Модуль ensurepip недоступен — обычно не хватает пакета python3-venv.")
        pm_cmds = [
            ("apt-get", ["sudo", "apt-get", "install", "-y", "python3-venv", "python3-pip"]),
            ("dnf", ["sudo", "dnf", "install", "-y", "python3-pip"]),
            ("pacman", ["sudo", "pacman", "-S", "--needed", "python-pip"]),
            ("zypper", ["sudo", "zypper", "install", "-y", "python3-pip"]),
            ("apk", ["sudo", "apk", "add", "py3-pip"]),
        ]
        for pm, cmd in pm_cmds:
            if which(pm):
                say("Предполагаемая команда: " + " ".join(cmd))
                if confirm("Выполнить её?"):
                    run(cmd)
                break
        else:
            say("Пакетный менеджер не распознан — установите python3-venv/python3-pip вручную.")
        if capture([base, "-m", "ensurepip", "--version"]).returncode != 0:
            die("ensurepip всё ещё недоступен. Установите python3-venv и перезапустите wizard.")
    pause("Предпосылки готовы. Enter — дальше")
    return {"mode": "venv", "base_py": base,
            "venv_dir": HOME / ".local" / "share" / "gast-any" / "venv"}


def stage1_windows():
    base = Path(sys.executable).resolve()
    say(f"Python wizard: {base} ({sys.version.split()[0]})")
    if capture([base, "-m", "pip", "--version"]).returncode != 0:
        say("pip не найден — пробую ensurepip.")
        run([base, "-m", "ensurepip", "--upgrade"])
    local = os.environ.get("LOCALAPPDATA") or str(HOME / "AppData" / "Local")
    pause("Предпосылки готовы. Enter — дальше")
    return {"mode": "venv", "base_py": base,
            "venv_dir": Path(local) / "gast-any" / "venv"}


# ──────────────────────────────────────────────────────────────────────────
# Этап 2: окружение grep-ast.
# ──────────────────────────────────────────────────────────────────────────


def stage2_grep_ast(cfg):
    stage("grep-ast: изолированное окружение")
    base_py = cfg["base_py"]
    if cfg["mode"] == "pipx":
        envs = capture(["pipx", "environment", "--value", "PIPX_LOCAL_VENVS"])
        venvs = Path(envs.stdout.strip()) if envs.returncode == 0 and envs.stdout.strip() \
            else HOME / ".local" / "pipx" / "venvs"
        venv_dir = venvs / "grep-ast"
        say(f"Ставлю {GREP_AST_SPEC} в pipx-окружение на {base_py}.")
        note("pipx install --force игнорирует --python для существующего окружения,")
        note("поэтому смена интерпретатора делается через pipx reinstall --python.")
        if not confirm(f"Установить/пересоздать окружение grep-ast на {base_py}?"):
            die("Пропущено — без grep-ast дальнейшие шаги бессмысленны.")
        if venv_dir.is_dir():
            run(["pipx", "reinstall", "grep-ast", "--python", base_py])
        run(["pipx", "install", "--force", GREP_AST_SPEC, "--python", base_py])
        vpy = venv_dir / "bin" / "python"
    else:
        venv_dir = cfg["venv_dir"]
        vpy = venv_dir / ("Scripts" if IS_WIN else "bin") / ("python.exe" if IS_WIN else "python")
        say(f"Ставлю {GREP_AST_SPEC} в собственный venv: {venv_dir}")
        if not confirm("Создать/обновить окружение grep-ast?"):
            die("Пропущено — без grep-ast дальнейшие шаги бессмысленны.")
        recreate = not vpy.exists()
        if not recreate:
            # Интерпретатор базового Python сменился (обновление системы) — пересоздаём.
            cfg_file = venv_dir / "pyvenv.cfg"
            home_line = ""
            if cfg_file.exists():
                for line in cfg_file.read_text(encoding="utf-8").splitlines():
                    if line.lower().startswith("home"):
                        home_line = line.split("=", 1)[1].strip()
            recreate = Path(home_line).resolve() != base_py.parent.resolve() if home_line else True
            if recreate:
                say("Базовый интерпретатор изменился — пересоздаю venv.")
        if recreate:
            try:
                venv.create(str(venv_dir), with_pip=True, clear=True, symlinks=not IS_WIN)
            except Exception as e:
                die(f"Не удалось создать venv ({e}). На Debian/Ubuntu: sudo apt install python3-venv.")
        run([vpy, "-m", "pip", "install", GREP_AST_SPEC])

    if not os.access(vpy, os.X_OK):
        die(f"Не найден интерпретатор окружения: {vpy}")
    say(f"Окружение: {venv_dir}")
    say("Python окружения: " + capture([vpy, "--version"]).stdout.strip())
    pause("Enter — дальше")
    cfg["venv_dir"] = venv_dir
    cfg["vpy"] = vpy
    return cfg


# ──────────────────────────────────────────────────────────────────────────
# Этап 3: tree-sitter-language-pack — выбор версии.
# ──────────────────────────────────────────────────────────────────────────


def stage3_langpack(cfg):
    stage("tree-sitter-language-pack: выбор версии")
    say("Выберите версию пакета грамматик:")
    say("  1) 1.29.0 — свежая. НУЖЕН ИНТЕРНЕТ: грамматики скачиваются при первом")
    say("     вызове get_parser. Wheel ~2.2 МБ + загрузка грамматик по сети.")
    say("     Если сеть блокирует загрузку — DownloadError или зависание.")
    say("  2) 0.13.0 — ОФЛАЙН: грамматики внутри пакета, интернет не нужен.")
    say("     Wheel ~31.5 МБ, при медленной сети до CDN PyPI качается несколько минут.")
    while True:
        try:
            choice = input(f"  {YELLOW}? Версия [1/2, Enter=1]: {RESET}").strip() or "1"
        except EOFError:
            choice = "1"
        if choice in ("1", "2"):
            break
        warn("Введите 1 или 2.")
    version = "1.29.0" if choice == "1" else "0.13.0"
    spec = f"tree-sitter-language-pack=={version}"
    say(f"Выбрано: {spec}")
    if not confirm(f"Установить {spec} в окружение grep-ast?"):
        die("Пропущено — без пакета грамматик gast-any не работает.")
    vpy = cfg["vpy"]
    if which("uv"):
        say("Использую uv (быстрее).")
        run(["uv", "pip", "install", "--python", vpy, "--reinstall", spec])
    elif cfg["mode"] == "pipx":
        say("uv нет — использую pipx runpip (pip внутри окружения).")
        run(["pipx", "runpip", "grep-ast", "install", "--force-reinstall", spec])
    else:
        say("uv нет — использую pip окружения.")
        run([vpy, "-m", "pip", "install", "--force-reinstall", spec])

    probe = capture([vpy, "-c",
                     "import importlib.metadata as m; print(m.version('tree-sitter-language-pack'))"])
    installed = probe.stdout.strip()
    if probe.returncode != 0 or installed != version:
        die(f"Ожидалась версия {version}, установлена {installed or '?'} — проверьте вывод выше.")
    say(f"Установлено: tree-sitter-language-pack {installed}")
    pause("Enter — дальше")
    cfg["langpack_version"] = version
    return cfg


# ──────────────────────────────────────────────────────────────────────────
# Этап 4: обёртка gast-any.
# ──────────────────────────────────────────────────────────────────────────

WRAPPER_BODY = """\
import sys
from grep_ast.parsers import PARSERS
PARSERS.update({".hh": "cpp", ".ipp": "cpp", ".inl": "cpp", ".tpp": "cpp", ".tcc": "cpp", ".C": "cpp", ".cp": "cpp"})
from grep_ast.main import main
sys.exit(main())
"""


def stage4_wrapper(cfg):
    stage("Обёртка gast-any")
    bin_dir = HOME / ".local" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    vpy = cfg["vpy"]
    say("Создаю обёртку: интерпретатор окружения + C++-расширения в карте парсеров.")

    if IS_WIN:
        wrapper_py = bin_dir / "gast-any.py"
        wrapper_cmd = bin_dir / "gast-any.cmd"
        targets = [wrapper_py, wrapper_cmd]
    else:
        wrapper = bin_dir / "gast-any"
        targets = [wrapper]

    write = True
    if any(t.exists() for t in targets):
        warn("Обёртка уже существует: " + ", ".join(str(t) for t in targets if t.exists()))
        if not confirm("Перезаписать её?"):
            write = False
            say("Оставляю существующую обёртку без изменений.")
    if write:
        if IS_WIN:
            wrapper_py.write_text(WRAPPER_BODY, encoding="utf-8")
            wrapper_cmd.write_text(
                f'@echo off\r\n"{vpy}" -E "%~dp0gast-any.py" %*\r\n',
                encoding="utf-8",
            )
            say(f"Создано: {wrapper_py}")
            say(f"Создано: {wrapper_cmd}")
            cfg["wrapper"] = wrapper_cmd
        else:
            wrapper.write_text(f"#!{vpy} -E\n" + WRAPPER_BODY, encoding="utf-8")
            wrapper.chmod(0o755)
            say(f"Создано: {wrapper}")
            cfg["wrapper"] = wrapper
        DONE.append("обёртка gast-any")
    else:
        cfg["wrapper"] = targets[-1]

    path_dirs = os.environ.get("PATH", "").split(os.pathsep)
    if str(bin_dir) in path_dirs:
        say(f"{bin_dir} уже в PATH текущего терминала.")
    elif IS_WIN:
        warn(f"{bin_dir} не в PATH этого терминала.")
        if confirm("Добавить каталог в PATH пользователя (через PowerShell, без перезаписи системного PATH)?"):
            ps = (
                "$d='" + str(bin_dir) + "';"
                "$p=[Environment]::GetEnvironmentVariable('Path','User');"
                "if(($p -split ';') -notcontains $d){"
                "[Environment]::SetEnvironmentVariable('Path',($p.TrimEnd(';')+';'+$d),'User')}"
            )
            run(["powershell", "-NoProfile", "-Command", ps])
            note("PATH пользователя обновлён — откройте новый терминал.")
            DONE.append("PATH пользователя дополнен")
        else:
            SKIPPED.append(f"добавить {bin_dir} в PATH вручную")
    else:
        warn(f"{bin_dir} не в PATH этого терминала — откройте новый терминал")
        note("(pipx ensurepath уже прописал его в rc-файл; иначе добавьте строку:")
        note(f'  export PATH="$HOME/.local/bin:$PATH"  в ~/.bashrc / ~/.zshrc)')
        SKIPPED.append(f"добавить {bin_dir} в PATH (новый терминал или rc-файл)")
    pause("Enter — дальше")
    return cfg


# ──────────────────────────────────────────────────────────────────────────
# Этап 5: проверка.
# ──────────────────────────────────────────────────────────────────────────


def check_parser_with_timeout(vpy):
    """get_parser('cpp') с индикатором ожидания и лимитом 300 с (для 1.29.x)."""
    cmd = [str(vpy), "-c",
           "from tree_sitter_language_pack import get_parser; "
           "get_parser('cpp'); print('   cpp parser OK')"]
    note(f"1.29.0: первый вызов скачивает грамматики по сети — нужен интернет.")
    note(f"API не отдаёт прогресс байтов, поэтому полоса — индикатор ожидания с таймером (лимит {PARSER_TIMEOUT_S} с).")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    start = time.monotonic()
    timed_out = False
    while proc.poll() is None:
        elapsed = int(time.monotonic() - start)
        if elapsed > PARSER_TIMEOUT_S:
            proc.kill()
            timed_out = True
            warn(f"Лимит {PARSER_TIMEOUT_S} с истёк — прерываю загрузку.")
            break
        if _TTY:
            pos = (elapsed * 2) % 20
            bar = "·" * 20
            bar = bar[:pos] + "█" + bar[pos + 1:]
            print(f"\r  [{bar}] {elapsed:3d} с ", end="", flush=True)
        time.sleep(0.5)
    out, _ = proc.communicate()
    if _TTY:
        print()
    print(out, end="")
    return 1 if timed_out else proc.returncode


def stage5_verify(cfg):
    stage("Проверка: парсер cpp и поиск с контекстом")
    vpy = cfg["vpy"]
    say('1) get_parser("cpp"):')
    if cfg["langpack_version"] == "1.29.0":
        rc = check_parser_with_timeout(vpy)
    else:
        res = capture([vpy, "-c",
                       "from tree_sitter_language_pack import get_parser; "
                       "get_parser('cpp'); print('   cpp parser OK')"])
        print(res.stdout, end="")
        print(res.stderr, end="")
        rc = res.returncode
    if rc != 0:
        warn(f'get_parser("cpp") не сработал (код {rc}).')
        warn("Если это DownloadError/зависание — нет интернета или сеть блокирует загрузку грамматик.")
        warn("Запасной вариант: перезапустить wizard и на этапе 3 выбрать вариант 2 (0.13.0, офлайн).")
        sys.exit(1)
    DONE.append("парсер cpp загружается")

    say("2) gast-any на тестовом C++-файле (.hh — расширение из карты обёртки):")
    sample = Path(tempfile.mkdtemp()) / "sample.hh"
    sample.write_text(
        "namespace demo {\n\n"
        "inline auto gravity_measurement_row(int axis) -> int\n"
        "{\n   return axis * 2;\n}\n\n"
        "} // namespace demo\n",
        encoding="utf-8",
    )
    wrapper = cfg["wrapper"]
    try:
        if IS_WIN:
            # .cmd нельзя запустить через CreateProcess напрямую — нужен shell.
            res = subprocess.run(
                f'"{wrapper}" -n gravity_measurement_row "{sample}"',
                shell=True, capture_output=True, text=True,
            )
        else:
            res = capture([wrapper, "-n", "gravity_measurement_row", sample])
        print(res.stdout, end="")
        print(res.stderr, end="")
        # grep-ast возвращает 0 и при отсутствии совпадений, поэтому проверяем вывод.
        if res.returncode != 0:
            warn("gast-any завершился с ошибкой — проверьте вывод выше.")
            sys.exit(1)
        if "gravity_measurement_row" not in res.stdout:
            warn("gast-any не нашёл функцию — проверьте вывод выше.")
            sys.exit(1)
        say("Поиск с контекстом работает.")
        DONE.append("поиск с контекстом работает")
    finally:
        shutil.rmtree(sample.parent, ignore_errors=True)

    print()
    if cfg["mode"] == "pipx":
        warn("Важно на будущее: pipx reinstall/upgrade grep-ast может притянуть более")
        warn("свежую tree-sitter-language-pack 1.29.x — после любой такой переустановки")
        warn("запустите этот wizard ещё раз (он идемпотентен).")
    else:
        warn("Важно на будущее: после обновления системного Python пересоздайте окружение —")
        warn("запустите этот wizard ещё раз (он идемпотентен и сам пересоздаст venv).")
    warn("Если интернет недоступен или загрузка грамматик блокируется —")
    warn("выберите на этапе 3 вариант 2 (0.13.0, офлайн).")
    pause("Enter — итог")


# ──────────────────────────────────────────────────────────────────────────


def main():
    banner("gast-any: установка (grep-ast + tree-sitter грамматики)")
    cfg = stage1_prerequisites()
    cfg = stage2_grep_ast(cfg)
    cfg = stage3_langpack(cfg)
    cfg = stage4_wrapper(cfg)
    stage5_verify(cfg)
    finish()


def cli():
    try:
        main()
    except KeyboardInterrupt:
        print()
        warn("Прервано. Повторный запуск продолжит с уже сделанным.")
        sys.exit(130)


if __name__ == "__main__":
    cli()

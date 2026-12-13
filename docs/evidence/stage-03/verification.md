# Dowody AG-026–034 · 13.12.2026

Kod na [gałęzi etapu 3](https://github.com/laser10111/AI-Guard/commit/15d98db61ae9b4798eb8d4f38df6976c103b0f00).
Drzewo plików `f2e52b3030c0f1590adf4916f9f4f7d971f04b17` identyczne z lokalnym
commitem d585562. Lokalna historia okna pozostała w agent/edge-demo i agent/cloud-local-history.
Baza integracji cb09c21. [GitHub Actions 49146590515](https://github.com/laser10111/AI-Guard/actions/runs/49146590515).

| Próba | Zaobserwowany wynik |
|---|---|
| Windows, Python 3.13.15, stan początkowy 095e4f5 | 34 testy i 18 podprzypadków PASS |
| Pierwsza seria Cloud | 20 PASS, 1 FAIL w test_single_decision_per_request, 204 zamiast 409 |
| Powtórzenie po poprawce i po przeglądzie | 55 testów i 18 podprzypadków PASS, w tym 21 nowych przypadków |
| Tkinter, klient ASGI, fikcyjne dane | 1 odmowa, 2 sukcesy, 12 żądań HTTP. Przy 4 odmowach i 2 sukcesach 18 żądań. Tylko admin widzi podgląd. Wylogowanie i wymuszone wygaśnięcie wyczyściły widok. |
| Kontrola geometrii Tkinter | 810×520, 1120×714, 1440×880 w obu motywach. Sprawdzono rozmiary wymagane przez etykiety, przyciski i kontenery. |
| Windows Work, świeży certyfikat SAN dla 127.0.0.1 | BLOCKED. Na 9443 klient zgłosił CERTIFICATE_VERIFY_FAILED, unable to get local issuer certificate. Przed wysłaniem HTTP. Nie ustalano ponownie wystawcy. Proces zatrzymano. |
| Ruff, pip check, Bandit -ll | PASS, 0 medium i high, 1 low B404 |
| Skrypt kontroli Git przed commitem | PASS, 20 ścieżek prywatnych, 5 publicznych, 78 plików, 130 historycznych obiektów. Ograniczony zestaw wzorców. |
| pip-audit --strict | Brak zgłoszonych podatności. Prywatny katalog tymczasowy i certyfikaty zaufane w procesie zgodnie z procedurą etapu 2. |
| [Linux](https://github.com/laser10111/AI-Guard/actions/runs/49146590515/job/151183593415) | PASS. 55 testów i 18 podprzypadków, kontrola kodu i pakietów, PoC, nginx -t, integracja TLS, Edge i Chrome. |
| [Windows CI](https://github.com/laser10111/AI-Guard/actions/runs/49146590515/job/151183593120) | PASS. Prywatne laboratorium i HTTPS Edge. |

## Wynik testu sieciowego na Linux

Pierwsze wywołanie eksportera potwierdziło 2 zdarzenia edge-auth-local i 4 edge-proxy-local.
Drugie potwierdziło 0 i 0. W bazie pozostały jedno poprawne logowanie i jedna odmowa.
Powiązane wyniki HTTP to odpowiednio 303 i 401. Skrypt sprawdził też obecność fikcyjnych
znaczników w bazie i logu dostępowym. Nie znaleziono żadnego z badanych znaczników.

## Odtworzenie

Windows PowerShell, gałąź stage-03-cloud, istniejąca .venv z requirements-dev.txt.
Pierwsze polecenie wybiera katalog. Drugie sprawdza gałąź. Kolejne uruchamiają
pełną regresję, lint, analizę statyczną, kontrolę spójności pakietów i kontrolę Git.
Oczekiwane wyniki podano w tabeli. Liczba obiektów Git rośnie z historią.

```powershell
Set-Location -LiteralPath 'F:\workspace\AI-Guard-M2'
git status --short --branch
.\.venv\Scripts\python.exe -E -m pytest -q
.\.venv\Scripts\python.exe -E -m ruff check edge cloud edge_demo.py telemetry.py poc tests scripts
.\.venv\Scripts\python.exe -E -m bandit -r edge cloud edge_demo.py telemetry.py poc scripts -ll
.\.venv\Scripts\python.exe -E -m pip check
.\.venv\Scripts\python.exe -E scripts/check_foundation.py
```

Powtórzenie audytu pakietów na Windows opisano w [procedurze etapu 2](../stage-02/verification.md).
Na odizolowanym Linuxie, w Bash w katalogu głównym tej samej gałęzi z aktywnym
środowiskiem Python 3.13, requirements-dev.txt, OpenSSL, curl i Nginx w PATH
oraz wolnymi portami loopback 8443, 8444 i 9443 uruchom poniższy test.

```bash
bash scripts/test-monitoring.sh
```

Skrypt tworzy tymczasowe certyfikaty, sekrety i konta, uruchamia Edge, Nginx i Cloud,
wykonuje dwie próby oraz dwa eksporty, a następnie zatrzymuje usługi i usuwa swój katalog.
Oczekiwany ostatni komunikat testu to `PASS: verified TLS, Nginx, two sources, correlation, re-export, minimization`.
Nie używaj istniejących baz i nie przekazuj żadnych haseł.

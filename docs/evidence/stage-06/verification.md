# Etap 6 · wykonane kontrole

20.12.2026 · [kod d8c0a4f](https://github.com/laser10111/AI-Guard/commit/d8c0a4f182048f08e172cc13fe4cc5bebe56dc81) · [przebieg GitHub Actions](https://github.com/laser10111/AI-Guard/actions/runs/50660750042) · [pakiet do niezależnego audytu](review.md).

## Powtórzenie bez otwierania portów

W PowerShell na komputerze autora w istniejącej kopii Work, z Pythonem 3.13 i przygotowaną `.venv`, wykonaj kolejno. Pierwsze polecenie wybiera katalog. Drugie powinno pokazać `stage-06-dashboard`. Przy innej gałęzi zachowaj własne zmiany i wybierz właściwą kopię przed testem.

```powershell
Set-Location -LiteralPath 'F:\workspace\AI-Guard-M2'
git status -sb
.\.venv\Scripts\python.exe -E -X utf8 -m pytest -q tests/test_panel.py
.\.venv\Scripts\python.exe -E -X utf8 -m coverage run --source=edge,cloud,edge_demo,telemetry,storage,poc,scripts -m pytest -q -rs --tb=short
.\.venv\Scripts\python.exe -E -X utf8 -m coverage report
```

Trzecie polecenie sprawdza panel na bazach tymczasowych, oczekuj 8 testów PASS. Czwarte i piąte uruchamiają pełną regresję oraz zestawienie pokrycia instrukcji. Kontrole panelu tworzą fikcyjne konta z losowymi hasłami. Przy odtwarzaniu z archiwum kodu użyj jego katalogu głównego i własnego środowiska z requirements-dev.txt. Kontrola historii wymaga kopii Git.

| Test | Rzeczywisty wynik |
|---|---|
| Windows lokalnie, Python 3.13.15 | 128 testów i 18 podprzypadków PASS w 74,19 s, pokrycie całości 89%, cloud/overview.py 100%, cloud/panel.py 82%, edge/main.py 99% |
| T-UI-01 | Anonimowy odczyt kieruje do logowania, eksport zwraca 401. Zwykła rola dostaje 403. Token utworzony przez Edge nie daje dostępu. Zmiana roli podczas odczytu kończy się 401. |
| T-UI-02 | Zestaw 152 rekordów odtwarza expected.json. Sprawdzono stronę 2 i 3 strony odmów, pustą bazę, ograniczenie liczby rekordów przy obniżonym limicie, 429, zły Host, HTTP, parametry i błędne Origin oraz CSRF. Znacznik z pola payload nie trafia do HTML. Nieznana reguła powoduje 503. |
| T-UI-03 | Audyt logowania, widoku, odmowy, raportu i wylogowania. Niedostępny dziennik uniemożliwia odczyt. Po korekcie D6-01 i D6-02 wszystkie 8 testów panelu PASS. |
| Ruff, pip check, higiena | PASS. Przed dokumentacją sprawdzono 118 plików i 302 obiekty historyczne. Skaner używa ograniczonej listy wzorców. |
| Bandit | 0 średnich, 0 wysokich, 5 niskich w istniejącym kodzie. |
| Lokalny pip-audit | BLOCKED, połączenie odrzucone przez środowisko, PermissionError 13. |
| Windows lokalny HTTPS | BLOCKED. Uvicorn wystartował na 127.0.0.2:9446. Klient HTTPX ze wskazanym certyfikatem przerwał pobranie formularza z CERTIFICATE_VERIFY_FAILED, unable to get local issuer certificate. Przyczyna po stronie konkretnego produktu pozostaje niepotwierdzona. Nie zmieniano systemowego zaufania. Test logowania w miejscowym Chrome NOT RUN. |
| CI Linux | 127 testów PASS, 1 pominięty, 18 podprzypadków PASS, 74% pokrycia. Higiena i audyt zależności PASS. Po eksporcie przez Nginx osobny serwer panelu i klient HTTPX sprawdziły dedykowany certyfikat, administratora, ML, raport i wylogowanie. |
| Chrome w CI Linux | PASS. Użyto localhost:9446 w odizolowanej próbie ze wspólnym certyfikatem testowym runnera. Edge pracował pod adresem 127.0.0.1. Sprawdzono logowanie, obecność CSS i 12 kolumn wykresu, brak przewijania strony w poziomie dla żądanych szerokości okien 1440 i 390, filtr odmów, wylogowanie i ponowną odmowę odczytu. Nie jest to pomiar na fizycznym telefonie. |

## Test sieciowy dla recenzenta

W jednorazowym środowisku Linux z gałęzią `stage-06-dashboard`, z katalogu głównego repozytorium i aktywnym środowiskiem Python 3.13 z requirements-dev.txt, mając Bash, Nginx, OpenSSL, curl oraz wolne porty laboratorium, wykonaj

```bash
bash scripts/test-monitoring.sh
```

Skrypt tworzy tymczasowe certyfikaty i bazy. Oczekuj komunikatu `PASS: verified dedicated Cloud panel TLS, admin, ML, report and logout`. Usługi i ich katalog znikają po teście. To procedura z CI Linux. Nie wykonuj jej na działającej instalacji. Weryfikacja Chrome jest oddzielnym krokiem workflow.

CI Windows dla d8c0a4f zakończyło się pomyślnie. Zaliczone 128 testów i 18 podprzypadków w 202,54 s oraz dotychczasowa kontrola HTTPS Edge. Próba sieciowa samego panelu działa w zadaniu Linux. Audyty zależności obu zadań CI nie wykazały znanych podatności w chwili testu.

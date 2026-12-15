# Dowody AG-078–082 · 14–15.12.2026

[Rejestr i ocena ryzyk](../../security/audits/stage-03-hardening.md) · [Plan ML](../../machine-learning/experiment-plan.md). Laboratorium na danych syntetycznych. Zapisano wyniki zbiorcze bez logów użytkowników, haseł, kluczy, tokenów i baz.

## Wersje i wykonanie

| Wersja | Sprawdzenie | Wynik |
|---|---|---|
| 76a89f9 · v0.2.0 | Kontrolowany test w tymczasowej bazie | 5 × 303, potem 429 mimo poprawnych danych. Inny adres dla tego samego konta też 429. Tylko pięć zdarzeń. Pierwsze zdarzenie starsze niż doba zatrzymało eksport wszystkich pięciu. |
| [5a56c87](https://github.com/laser10111/AI-Guard/actions/runs/49343271511) | Pierwsza seria po zmianach | CI Linux i Windows PASS. Windows lokalnie 76 + 18, pokrycie 85%. |
| [99feb85](https://github.com/laser10111/AI-Guard/actions/runs/49344467787) | Wznowienie, diagnostyka i ACL | CI PASS. Lokalnie 81 + 18 w 45,08 s. Dwa nowe przypadki uruchomione osobno na tej wersji zakończyły się błędem. |
| [99e7082](https://github.com/laser10111/AI-Guard/actions/runs/49582780079) | Naprawa H16 i H19 | Dwa przypadki PASS. Pełny Windows lokalnie 83 + 18 w 37,22 s. Oba zadania CI PASS. |
| [7351d2d](https://github.com/laser10111/AI-Guard/actions/runs/49583447047) | Dodanie testu potwierdzeń ASGI i audytu Windows | [Linux](https://github.com/laser10111/AI-Guard/actions/runs/49583447047/job/152680873283) PASS, [Windows](https://github.com/laser10111/AI-Guard/actions/runs/49583447047/job/152680872684) PASS. To wersja kodu i testów oceniona poniżej. |

## Regresja końcowa

| Kontrola | Wynik i ograniczenie |
|---|---|
| Windows Work · Python 3.13.15 | PASS 84 testy, 18 podprzypadków, 43,61 s. 1477 z 1705 instrukcji, 87%. GUI 86%, telemetry.py 100%, edge/queue.py 99%, edge/export.py 88%, edge/__main__.py 0% w tym pomiarze. |
| Windows CI | PASS 84 + 18 w 83,18 s, w tym GUI i ACL. Osobny test HTTPS Edge PASS. Pokrycia na tym runnerze nie mierzono. |
| Linux CI | PASS 83 + 18 w 30,76 s, jedno pominięcie z powodu natywnego GUI Windows. 1116 z 1705 instrukcji, 65%. Integracja HTTPS, Chrome, reprodukcja historycznego PoC PASS. |
| Kontrole kodu | Ruff i pip check PASS. Bandit -ll PASS, 0 średnich, 0 wysokich. W przeglądzie pięciu niskich wskazań trzy B105 dotyczyły kodów wyniku resetu, dwa B404 importów subprocess dla Git i kontroli ACL. Ostrzeżenie o zbędnym wyciszeniu B603 w cloud/__main__.py nie oznacza wyniku wysokiego ryzyka. |
| Higiena w Work | PASS na 7351d2d z przygotowaną dokumentacją, 20 ścieżek prywatnych, 5 publicznych, 88 kandydatów i 206 obiektów historii. Sprawdzono lokalne odnośniki dokumentacji oraz zgodność liczby i statusów H01–40. |
| Higiena w CI | PASS dla 20 prywatnych i 5 publicznych ścieżek, 85 plików kandydujących i 196 historycznych obiektów na 7351d2d. Wzorce nie gwarantują wykrycia każdego sekretu. |
| Zależności | pip-audit --strict w CI Windows i Linux PASS, bez znanych podatności w rozwiązanych zestawach. Windows Work 15.12 BLOCKED, połączenie z usługą PyPI przerwane przez PermissionError 13. Lokalne filelock 4.5.1, platformdirs 4.14.10, PyYAML 6.0.4, urllib3 2.8.0 różnią się od 4.6.1, 4.15.1, 6.0.5, 2.8.1 w CI Windows. Wynik CI nie certyfikuje tej kopii. |
| Poza zakresem wykonania | Windows Work E11 historycznie BLOCKED, lokalny retest tego odcinka NOT RUN. Lokalny Nginx, Docker, uszkodzenie całej bazy, długotrwałe wyczerpanie dysku i obciążenie produkcyjne NOT RUN. Bez zmian w ochronie hosta. |

Pokrycie dotyczy instrukcji w wymienionych niżej modułach uruchomionych przez pytest. Nie doliczamy osobnych procesów TLS, testu przeglądarki ani skryptów CI. Nie jest to procent bezpieczeństwa aplikacji.

## Sprawdzenia ukierunkowane

1. **Dostępność.** Sześć poprawnych uwierzytelnień zwalnia wszystkie rezerwacje. Po pięciu błędach pierwsze źródło otrzymuje 429, drugie 303. H16 odtworzono przez przesunięcie zegara testowego podczas sprawdzania hasła. Na 99feb85 liczba późniejszych rezerwacji wynosiła zero zamiast jednej. Po korekcie pozostała jedna.
2. **Widoczność.** W teście z podstawionym wynikiem hashującego weryfikatora 12 prób wobec jednego nieznanego konta dało 5 błędów i 7 blokad. Drugie źródło wobec 12 nazw dało 10 błędów, 2 blokady i 12 pseudonimów. Kolektor zapisał 24 zdarzenia. To obserwowalność obu wzorców na wejściu Edge, bez pomiaru jakości detekcji. Nginx może ograniczyć żądania wcześniej. Wtedy brak tożsamości konta.
3. **Reset.** Wymuszony błąd zapisu zdarzenia wycofał zmianę, zachował sesję i kod. Poprawny reset cofnął sesję. Sprawdzono cztery wyniki i brak znaczników poświadczeń w bazie Cloud.
4. **Kwarantanna.** Mieszana paczka z wpisem sprzed 25 h i niespójnym kodem dała dwa poprawne wyniki auth oraz dwie pozycje DLQ. Niepoprawny JSON proxy dał jeden wpis DLQ obok jednej prawidłowej dostawy. Po ponownym otwarciu liczniki zachowane. Osobno H19 na 99feb85 zwrócił brak potwierdzeń obu źródeł. Po zmianie błędny UTF-8 trafia do DLQ, po jednym poprawnym rekordzie z obu źródeł dociera do Cloud.
5. **Integralność i powtórzenie.** Konflikt jednego wpisu nie zatrzymał kolejnego. Zmienione potwierdzane dane pozostały w kolejce. Wymuszona awaria zapisu po 204 dała po ponowieniu dokładnie jeden wpis w Cloud. Odpowiedzi 400 i 401 zatrzymały eksport po jednej próbie, 503 po trzech. Symulacja 408/429/503 i błędu transportu zweryfikowała identyczne bajty oraz pierwsze opóźnienie 0,2 s.
6. **Rotacja i współbieżność.** Dwie wadliwe linie, obrót .1, 251 dostaw w cyklach 100 + 151, następnie skrócenie zarejestrowano. Przy 10 000 wpisów proxy kursor pozostał na początku. Równoległe potwierdzenie i 30 zapisów nie zgubiły wpisu. Test SQLite zapisał 20 × 50 pozycji przy odczytach. Dodatkowy test ASGI wysłał 20 paczek równolegle przy 20 odczytach, otrzymał 20 odpowiedzi 204 z poprawnym skrótem i 1000 wpisów końcowych. Test ASGI omija sieć.
7. **Linux TLS.** Sprawdzono konfigurację Nginx i gotowość usług. Bez certyfikatu bramy oba porty wewnętrzne odmawiały połączenia. Trzy adresy pętli zwrotnej dały trzy różne pseudonimy. Host localhost z właściwym Origin zaakceptowany. W Cloud znaleziono 400/413/429. Kolejne wyniki eksportu auth/proxy wyniosły 2/5, 0/0, 2/18. W każdym cyklu 0 oczekujących i 0 w kwarantannie.

## Odtworzenie

Windows PowerShell, dedykowana kopia `F:\workspace\AI-Guard-M2`, gałąź `stage-03-hardening` lub zintegrowany `develop`. Najpierw przygotuj .venv zgodnie z [README](../../../README.md), z Pythonem 3.13, Tk oraz requirements-dev.txt. Nie uruchamiaj prób w bazie użytkownika.

```powershell
Set-Location -LiteralPath 'F:\workspace\AI-Guard-M2'
git status --short --branch
git rev-parse HEAD
$python = '.\.venv\Scripts\python.exe'
& $python -E -m pytest -q tests/test_hardening.py
& $python -E -m coverage run --source=edge,cloud,edge_demo,telemetry,storage,poc,scripts -m pytest -q -rs
& $python -E -m coverage report
```

Pierwsze polecenia sprawdzają katalog, gałąź i rewizję. Następnie uruchamiane są przypadki 3.1, pełna regresja i raport pokrycia. Oczekuj braku błędów i tabeli pokrycia. Kontrole jakości z tego samego okna wymagają Git oraz sieci dla ostatniej kontroli.

```powershell
& $python -E -m pip check
& $python -E -m ruff check edge cloud edge_demo.py telemetry.py storage.py poc tests scripts
& $python -E -m bandit -r edge cloud edge_demo.py telemetry.py storage.py poc scripts -ll
& $python -E scripts/check_foundation.py
& $python -E -m pip_audit --strict --progress-spinner off
```

Sprawdzają kolejno spójność zależności, kod, zagrożenia od średnich wzwyż, higienę Git oraz znane podatności. Każde polecenie powinno zwrócić kod 0. Odmowa połączenia oznacza brak wyniku audytu.

Linux, Bash w katalogu głównym osobnej kopii tej samej gałęzi, aktywne środowisko Python 3.13 z requirements-dev.txt, dostępne nginx, openssl, curl i wolne porty loopback 8443, 8444, 9443, 9445. Polecenie `bash scripts/test-monitoring.sh` tworzy jednorazowe certyfikaty i dane, weryfikuje połączenia oraz eksport. Oczekuj dwóch komunikatów PASS oraz kodu 0. Po zakończeniu skrypt usuwa własny tymczasowy katalog. Nie wyłączaj sprawdzania TLS przy błędzie.

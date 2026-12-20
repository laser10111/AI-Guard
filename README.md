# AI Guard · panel Cloud · etap 6 w audycie

[Instrukcja niezależnego audytu](docs/evidence/stage-06/review.md) · [Testy i odtworzenie](docs/evidence/stage-06/verification.md) · [Przegląd wewnętrzny](docs/security/audits/stage-06.md).

Panel jest osobną usługą Cloud. Aplikacja okienkowa poniżej zachowuje dotychczasowe działanie. Dane testowe i wynik oczekiwany znajdują się w `docs/evidence/stage-06/`.

### Uruchomienie w przygotowanym laboratorium

W Bash z katalogu głównego projektu na gałęzi `stage-06-dashboard`, z aktywnym środowiskiem Python 3.13 i zależnościami projektu, użyj prywatnego katalogu laboratorium wskazanego przez zmienną `LAB`. Wymagane są istniejąca baza kolektora `runtime/cloud/events.sqlite3`, plik `certs/panel-cert.pem` z adresem IP 127.0.0.2 oraz odpowiadający mu prywatny klucz `certs/panel-key.pem`. Klient musi zweryfikować certyfikat. Przy błędzie przerwij próbę. Gotowy test bez potrzeby własnej konfiguracji TLS opisuje [procedura izolowana](docs/evidence/stage-06/verification.md).

```bash
python -m cloud.panel --lab "${LAB:?}" create-admin operator
python -m cloud.panel --lab "${LAB:?}" serve --shadow
```

Pierwsze polecenie wykonaj tylko przy tworzeniu fikcyjnego konta Cloud. Dwukrotnie podaj unikalne hasło laboratoryjne mające 12–128 znaków. Oczekuj `Cloud administrator created.`. Drugie uruchamia panel pod adresem `https://127.0.0.2:9446/login` i opcjonalną ocenę ML. Po zalogowaniu możesz filtrować logowania, sprawdzać alerty i pobrać agregaty JSON. Ctrl+C zatrzymuje usługę. Nie używaj hasła Edge. Przy pracy na Windows w kopii Work zacznij od testów w pamięci, ponieważ lokalny HTTPS jest zablokowany przez błąd weryfikacji certyfikatu.

## Detekcja logowań i obserwacja ML v0.4.0

[Porównanie reguł z Isolation Forest](docs/machine-learning/ml-evaluation.md) · [Jak odtworzyć eksperyment](docs/evidence/stage-05/verification.md). Reguły tworzą alerty. Model działa opcjonalnie w tle i podaje wyłącznie statystykę lokalną.

## Pokaz Isolation Forest na Windows

W PowerShell, w głównym katalogu projektu na gałęzi `stage-05-ml` lub po integracji na `develop`, z przygotowaną `.venv` i zależnościami z [instrukcji](docs/evidence/stage-05/verification.md), uruchom

```powershell
.\.venv\Scripts\python.exe -E -X utf8 -m scripts.demo_shadow
```

Skrypt tworzy tymczasową bazę, przekazuje 9 fikcyjnych decyzji do FastAPI w pamięci i przesuwa wyłącznie zegar pokazu. Oczekuj jednego alertu reguł i jednego nietypowego okna na dwa. To przykład działania, skuteczność zmierzono osobno na 16 128 oknach. [Jak działa tryb obserwacyjny](docs/machine-learning/shadow.md).

## Pokaz w oknie na Windows

W głównym katalogu repozytorium na gałęzi `stage-05-ml` lub po integracji na `develop` kliknij dwukrotnie
**Start-AI-Guard.cmd**. Wymaga Pythona 3.13 z Tk i lokalnej .venv z requirements-dev.txt.
Korzystaj wyłącznie z losowych danych programu.

1. Zmień podpowiedziane hasło użytkownika na dowolny błędny tekst i kliknij **Zaloguj się**.
2. Kliknij ponownie **Użytkownik**, zaloguj się i sprawdź **Sprawdź dostęp do /admin**.
   Zobaczysz 403. Wyloguj się.
3. Wybierz **Administrator**, zaloguj się i kliknij **Monitoring Cloud**.
   W świeżo otwartym oknie oczekuj 2 sukcesów i 1 odmowy. Wiersze łączą wynik z kodem HTTP.
   Żądań HTTP jest więcej, ponieważ obejmują też formularze, kontrolę sesji i wylogowanie.
4. Przycisk **Dziennik lokalny** przywraca historię operacji. Po zamknięciu programu
   tymczasowe bazy znikają. Nie używaj rzeczywistych danych.

Okno wywołuje FastAPI wewnątrz procesu. Nie potrzebuje Internetu ani certyfikatów.
Wariant sieciowy testuje Nginx i osobne usługi przez HTTPS w laboratorium Linux.
[Odtworzenie i dowody](docs/evidence/stage-04/verification.md) · [Audyt](docs/security/audits/stage-04.md).
Reguły działają w Cloud. Integracja ML i osobny panel są zaplanowane na później.

## Pokaz alertu dla jednego konta

1. Uruchom świeżą instancję okna. Wybierz **Użytkownik**. W ciągu pięciu minut wykonaj pięć prób z celowo błędnym fikcyjnym hasłem. Pole hasła jest czyszczone po każdej próbie.
2. Przełącz na **Administrator** i użyj danych wstawionych przez program. Kliknij **Monitoring Cloud → Alerty**.
3. Wskaż **Jedno konto** i godzinę UTC. Pięć błędów dotyczyło jednego celu u tego samego klienta. Między 00 a 06 UTC może pojawić się też **Nocna seria**.
4. Kliknij **Logowania**, aby pokazać wyniki. Każda próba ma też ślad HTTP. Tych dwóch zapisów nie sumujemy. Po wylogowaniu lista znika.

Alert oznacza sytuację do sprawdzenia. Za ograniczenie prób odpowiada Edge. [Scenariusz incydentu i retest](docs/evidence/stage-04/verification.md).

## Osobny serwer Edge z etapu 2

Aplikacja laboratoryjna uruchamia logowanie FastAPI przez HTTPS pod adresem
[127.0.0.1:8443/login](https://127.0.0.1:8443/login). Konta, sesje i kolejka zdarzeń
pozostają w lokalnej bazie SQLite. Do demonstracji używaj tylko fikcyjnych danych.

## Pierwsze uruchomienie na Windows

Wymagania obejmują Python 3.13, OpenSSL z obsługą `-addext`, Git oraz dostęp do PyPI.
Otwórz PowerShell w dedykowanej kopii repozytorium na gałęzi `stage-04-detection`
lub po integracji na `develop`. Zwykła sesja użytkownika wystarcza.
W Work kopia ma ścieżkę `F:\workspace\AI-Guard-M2`. Na innym komputerze wpisz ścieżkę własnej kopii. Poniższe polecenia
wykonuj kolejno w tym samym oknie. Zatrzymaj się przy błędzie.

1. Przejdź do katalogu i sprawdź nazwę gałęzi oraz pliki lokalne. Zmiany własne zachowaj.

```powershell
Set-Location -LiteralPath 'F:\workspace\AI-Guard-M2'
git status --short --branch
Get-Command openssl.exe
```

2. Środowisko .venv oddziela biblioteki projektu. Jeśli już istnieje, użyj go po sprawdzeniu wersji.
W nowej kopii utwórz je poleceniem `py -3.13 -m venv .venv`. W dotychczasowej kopii Work jest już przygotowane.

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: pip==26.2.1
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Oczekuj Pythona 3.13 i komunikatu `No broken requirements found` po udanej instalacji.
Przy braku połączenia z PyPI potrzebujesz sieci lub zatwierdzonego zestawu pakietów offline.

3. Ustaw lokalizację prywatnego katalogu. Tylko przy pierwszym uruchomieniu wykonaj skrypt
przygotowujący uprawnienia, certyfikat na siedem dni i klucz. Skrypt zatrzyma się, jeśli katalog
już istnieje. Oczekuj wyniku OK i odcisku SHA-256. Zachowaj go do porównania w przeglądarce.

```powershell
$lab = Join-Path $env:LOCALAPPDATA 'AI-Guard\Edge-v010'
.\scripts\prepare-edge.ps1
```

4. Utwórz dwa konta. Dla każdego wpisz dwukrotnie inne, fikcyjne hasło o długości 12–128 znaków.
Terminal ukrywa wpisywane znaki. Wynik każdej operacji to `Synthetic account created.`

```powershell
.\.venv\Scripts\python.exe -m edge --lab $lab create-user test-user --role user
.\.venv\Scripts\python.exe -m edge --lab $lab create-user test-admin --role admin
```

5. Uruchom serwer. Terminal pozostaje zajęty do naciśnięcia Ctrl+C. Przy kolejnych demonstracjach
wystarczy przejść do katalogu repozytorium, ustawić zmienną $lab i wykonać poniższe polecenie.

```powershell
.\.venv\Scripts\python.exe -m edge --lab $lab serve
```

## Demonstracja

W osobnym profilu laboratoryjnym otwórz [formularz](https://127.0.0.1:8443/login).
Przy lokalnym certyfikacie samopodpisanym sprawdź odcisk SHA-256 przed dopuszczeniem
wyjątku wyłącznie dla tej usługi. Jeśli odcisk różni się lub przeglądarka odmawia,
przerwij próbę przed wpisaniem danych. Taką sytuację w Work opisuje [E11](docs/testing/findings.md).
Nie wprowadzaj globalnego zaufania. Odcisk sprawdzisz też w drugim PowerShellu po ustawieniu $lab.

```powershell
openssl x509 -in "$lab\certs\edge-cert.pem" -noout -dates -fingerprint -sha256
curl.exe --cacert "$lab\certs\edge-cert.pem" https://127.0.0.1:8443/login
```

Po weryfikacji TLS curl wyświetli HTML formularza. Przy wygaśnięciu certyfikatu zachowaj
starą bazę i przygotuj osobne laboratorium z nową nazwą katalogu po przeglądzie danych.

| Krok | Co pokażesz |
|---|---|
| Wejdź na [/admin](https://127.0.0.1:8443/admin) przed logowaniem | 401, wymagana sesja |
| Wpisz błędne hasło | Wspólny komunikat o niepoprawnych danych |
| Zaloguj test-user i otwórz /admin | 403, konto bez uprawnienia |
| Wróć na / i kliknij Wyloguj | Formularz, ponownie 401 na /admin |
| Zaloguj test-admin i wybierz odnośnik administracyjny | 200 i komunikat administratora Edge |

Po pięciu błędach dla tego samego konta i adresu w ciągu 300 sekund odczekaj do wygaśnięcia limitu.
Sukces zwalnia własną rezerwację. Osobno działają limity adresu, instancji oraz ruchu w Nginx.
Wersja z wcześniejszą bazą zachowuje poprzednie liczniki
przez okres przejściowy. Katalog --lab musi być ten sam dla tworzenia kont i serwera.
Bez tej opcji obowiązują pierwotne ścieżki względem bieżącego katalogu.

## Powtórzenie kontroli

W tym samym PowerShellu z katalogu repozytorium zainstaluj narzędzia testowe i wykonaj kontrole.
Oczekuj zaliczonych testów i kodu wyjścia 0. Wynik skanowania zależy od aktualnej bazy podatności.

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts/check_foundation.py
.\.venv\Scripts\python.exe -m ruff check edge cloud telemetry.py storage.py edge_demo.py poc tests scripts
.\.venv\Scripts\python.exe -m bandit -r edge cloud telemetry.py storage.py edge_demo.py poc scripts -ll
.\.venv\Scripts\python.exe -m pip_audit --strict
```

Testy HTTPS i Chrome uruchamia workflow w jednorazowym środowisku z pustą bazą.
Skrypty testowe tworzą konta i wymagają osobnego laboratorium.
Eksperyment M2 uruchamia `.\.venv\Scripts\python.exe -m poc.isolation_forest`.
Zwraca JSON z porównaniem reguł i ML.

[Audyt](docs/security/audits/stage-02.md) · [Mechanizmy](docs/security/security-controls.md) ·
[Tożsamość](docs/security/identity-management.md) · [Zdarzenia](docs/security/logging.md) ·
[Pakiet M2](docs/management/m2-checklist.md)

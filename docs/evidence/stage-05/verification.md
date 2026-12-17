# AG-046–049 · ślad weryfikacji offline

15.12.2026 · Windows · gałąź `stage-05-ml` od `42389df`. [Wynik i interpretacja](../../machine-learning/ml-evaluation.md) · [Audyt](../../security/audits/stage-05.md)

## Kolejność

1. Na dedykowanym Pythonie 3.13.15 uruchomiono `python -m poc.compare freeze`. Trening z 11 660 widocznych zwykłych okien. W kalibracji 7651 okien zwykłych oraz 180, 142 i 91 incydentów odpowiednio dla jednego celu, wielu celów i krótkich serii. [Protokół](protocol.json) zapisano razem z kodem w [d4f96d3bf7048933dbf38c05c659e20af980e7ca](https://github.com/laser10111/AI-Guard/commit/d4f96d3bf7048933dbf38c05c659e20af980e7ca).
2. Po zapisie uruchomiono `python -m poc.compare test`. [Wyniki](results.json) obejmują 56 dób, ziarno 917633. Polecenie `verify` ponownie wygenerowało pomiar z tymi samymi ustawieniami i potwierdziło zgodność. Nie używano wyniku do zmiany parametrów.
3. Dodatkowa kontrola na wszystkich częściach dała 36 288 różnych identyfikatorów klientów i tyle samo różnych skrótów śladów. Skrót obejmuje też identyfikator okna. Profile liczbowe mogą się powtarzać. W osobnej kontroli w pamięci SQLite przekazano 39 195 unikalnych decyzji testowych dostarczonych przed końcem okna do `cloud.detection.save_signals`. Zbiór klientów z alarmem liczył 1488 w obu metodach sprawdzenia etapu 4, różnica zbiorów wyniosła 0. Nie testowano w ten sposób transportu sieciowego.
4. Po zapisie raportu JSON dodano test spójności liczb i skrótów oraz próbę pełnej procedury na nowych, małych danych. Zmiana wyniku w katalogu tymczasowym jest wykrywana. Powtórne tworzenie istniejącego protokołu kończy się odmową.

SHA-256 z uporządkowanego JSON w funkcji `poc.compare.digest` (formatowanie pliku nie ma znaczenia)

- protocol.json · `19777b75cd1c3810f292ee6d27f429dc73ce9b7012b6930f60ca271bed04cf1d`
- results.json · `a0703d4c450b76016cd8fc244c767563e9abf1c4e62811e53ca0f9e46ee5fabb`

## Jak powtórzyć pomiar

W PowerShell na komputerze autora, w istniejącej kopii laboratoryjnej z gałęzią `stage-05-ml` i jej środowiskiem `.venv`, wykonuj kolejno. Pierwsze polecenie wybiera katalog. Drugie powinno pokazać `stage-05-ml`. Przy innej gałęzi przerwij przed sprawdzeniem.

```powershell
Set-Location -LiteralPath 'F:\workspace\AI-Guard-M2'
git branch --show-current
.\.venv\Scripts\python.exe -E -X utf8 -m poc.compare verify
.\.venv\Scripts\python.exe -E -X utf8 -m pytest -q tests/test_comparison.py tests/test_ml_evidence.py
```

Trzecie polecenie ponawia trening, kalibrację i obliczenia bez nadpisywania dowodów. Oczekuj `PASS: reproducible metrics`. Czwarte sprawdza mechanikę eksperymentu i dowody, oczekuj 9 testów PASS. Użyto NumPy 2.5.5, SciPy 1.18.1 i scikit-learn 1.10.0. Inna wersja Pythona, tych bibliotek lub badanych źródeł może spowodować odmowę odtworzenia. Zachowaj oryginalny protokół. W czystej kopii gałęzi z Pythonem 3.13.15 i dostępnym PyPI można najpierw przygotować osobne środowisko, o ile katalog `.venv` jeszcze nie istnieje.

```powershell
py -3.13 -V
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-dev.txt numpy==2.5.5 scipy==1.18.1
```

Sprawdź wersję po pierwszym poleceniu. Drugie tworzy środowisko projektu, trzecie instaluje zależności wyłącznie w nim. Ta ścieżka instalacji od zera nie była przedmiotem lokalnej próby. W istniejącej kopii nie wywołuj `freeze` ani `test`. Oba tworzą nowe pliki.

## Kontrole

| Kontrola | Wynik |
|---|---|
| Windows lokalnie przed dodaniem kontroli dowodów | 109 testów i 18 podprzypadków PASS |
| Windows po uzupełnieniu testów | 111 i 18 PASS w 48,00 s. Pokrycie instrukcji 89%, compare 98%, windows 95%, detekcja 100% |
| Ruff, pip check, Bandit -ll | PASS, 0 średnich i wysokich, 5 niskich wskazań w istniejącym kodzie |
| pip-audit lokalny | BLOCKED, połączenie odrzucone przez środowisko, PermissionError 13 |
| [GitHub Actions dla zamrożonego kodu](https://github.com/laser10111/AI-Guard/actions/runs/49598652160) | Windows 109 i 18 PASS. Linux 108 i 18 PASS, 1 pominięty, 67% pokrycia. Oba audyty zależności bez znanych podatności. Linux potwierdził higienę repozytorium i integrację TLS z Nginx oraz Cloud. |

CI uruchamia testy regresji oraz historyczny PoC. Powtórzenie całego nowego eksperymentu w dokładnym środowisku wykonano lokalnie. Zakres coverage obejmuje edge, cloud, edge_demo, telemetry, storage, poc i scripts. Wynik weryfikacji dotyczy odtwarzalności i poprawności technicznej, nie potwierdza przewagi ML.

## Integracja AG-045 · 17.12.2026

[Wersja kodu 9dbae23](https://github.com/laser10111/AI-Guard/commit/9dbae231c4de07b939c141e79b35aecf27da5e1a) · [GitHub Actions](https://github.com/laser10111/AI-Guard/actions/runs/50102333586) · [Instrukcja pokazu](../../machine-learning/shadow.md)

Wykonano na Windows, Python 3.13.15, w tej samej kopii Work i na tej samej gałęzi co powyżej. W PowerShell pierwsze polecenie uruchamia pokaz w pamięci, drugie dziewięć testów obserwacji, a dwa ostatnie pełną regresję i raport pokrycia. Oczekiwane wyniki dla tej wersji podano pod poleceniami.

```powershell
.\.venv\Scripts\python.exe -E -X utf8 -m scripts.demo_shadow
.\.venv\Scripts\python.exe -E -X utf8 -m pytest -q tests/test_shadow.py
.\.venv\Scripts\python.exe -E -X utf8 -m coverage run --source=edge,cloud,edge_demo,telemetry,storage,poc,scripts -m pytest -q -rs --tb=short
.\.venv\Scripts\python.exe -E -X utf8 -m coverage report
```

| Sprawdzenie | Wynik |
|---|---|
| Pokaz przez FastAPI w pamięci | 9 decyzji, 2 klientów, 1 alert reguł, 1 nietypowe okno według lasu, 0 spóźnień i 0 rozbieżności zegara |
| Odtworzenie `poc.compare verify` | PASS. Nie zmieniano testu, cech ani progów |
| Regresja po naprawie D5-01 | 9/9 testów integracji PASS. Łącznie 120 testów i 18 podprzypadków PASS w 67,29 s |
| Pokrycie instrukcji Windows | 89% razem, 100% cloud/shadow.py oraz cloud/detection.py, 99% cloud/main.py |
| Dostęp i powtórzenia | 401 bez tokenu, 404 dla próby pobrania statystyki. Cztery współbieżne dostawy dostały 204 i właściwy skrót. W bazie 9 zdarzeń i 1 alert mimo błędu ML |
| Granice | 4096 sygnałów i 512 klientów obsłużone w jednej macierzy z zastępczym modelem. Kolejny sygnał powoduje pominięcie okna. Przekroczenie limitu klientów sprawdzono przy obniżonym limicie |
| Lokalnie | Ruff i pip check PASS. Bandit 0 średnich i wysokich, 5 niskich w istniejącym kodzie. Higiena 106 plików i 276 historycznych obiektów PASS przed dopisaniem dokumentacji. pip-audit BLOCKED, PermissionError 13 |
| CI Linux | 119 testów i 18 podprzypadków PASS, 1 pominięty, 72% pokrycia. Audyt zależności, higiena, TLS, Nginx i eksport do Cloud PASS. Dla zapisu po HTTPS potwierdzono poprawną liczbę widocznych klientów w ocenie ML przy symulowanym końcu okna |

Nie mierzono przepustowości produkcyjnej. Pełnego cyklu działającego kolektora z naturalnym upływem kolejnych pięciu minut i włączonym ML nie sprawdzano przez sieć. Testy rozdzielają cykl FastAPI w pamięci, rzeczywisty eksport po TLS oraz ocenę zapisanych danych.

CI Windows dla 9dbae23 zakończyło się pomyślnie. Wykonano 120 testów i 18 podprzypadków oraz kontrolę TLS na loopback. Na obu platformach `pip-audit --strict` nie zgłosił znanych podatności w badanym zestawie. Wynik dotyczy chwili wykonania kontroli.

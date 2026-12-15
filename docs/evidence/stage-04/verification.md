# Etap 4 · dowody weryfikacji v0.3.0

15.12.2026 · AG-035–040 · branch `stage-04-detection`, baza `dfad51b`, kod [82a7cca](https://github.com/laser10111/AI-Guard/commit/82a7cca9063e7080ad286ad799929459ddca31d7). [Audyt](../../security/audits/stage-04.md) · [GitHub Actions](https://github.com/laser10111/AI-Guard/actions/runs/49590981798).

## Zakres wykonania

| Środowisko | Rzeczywisty wynik |
|---|---|
| Windows Work · testy celowane | Początkowo 29 testów okna i utwardzenia PASS. Następnie 16 przypadków detekcji PASS przed zaostrzeniem warunku błędu. Zaostrzony test wykazał D4-01, wynik 409 zamiast 503. Po poprawce 39 testów detekcji, kolektora i GUI PASS. Zestawy nakładają się. |
| Windows Work · pełne wykonanie | BLOCKED. Podczas pełnej regresji po dodaniu kolejnych przypadków utracono połączenie z wykonawcą. Wyniku końcowego i lokalnego coverage nie uzyskano. Lokalne pip check, Ruff i Bandit -ll PASS, pip-audit BLOCKED przez PermissionError 13. Brak zmian w zabezpieczeniach. |
| [Windows CI](https://github.com/laser10111/AI-Guard/actions/runs/49590981798/job/152708008615) | PASS 102 testy i 18 podprzypadków w 83,92 s. Natywny Tk, zamknięcie widoku po utracie sesji, uprawnienia i HTTPS Edge. pip check i pip-audit PASS. Pokrycia Windows w CI nie mierzono. |
| [Linux CI](https://github.com/laser10111/AI-Guard/actions/runs/49590981798/job/152708008409) | PASS 101 testów i 18 podprzypadków w 34,27 s. Pominięto test natywnego okna Windows. Łącznie 1198 z 1815 instrukcji, 66%. cloud/detection.py 68/68, cloud/main.py 122/124. Pokrycie instrukcji nie jest miarą skuteczności detekcji. |
| Kontrole Linux | Ruff, spójność zależności, pip-audit, historyczny PoC, Nginx z TLS, Chrome i testy HTTPS PASS. Bandit 0 wysokich, 0 średnich, 5 niskich jak w etapie 3.1. Higiena PASS dla 20 prywatnych i 5 publicznych ścieżek, 90 kandydatów i 224 obiektów historii na 82a7cca. |

Po utracie połączenia odtworzono zmiany na GitHubie od tej samej bazy. Odczyt siedmiu plików z commitu potwierdził zgodność z przygotowaną wersją. Nie zakładamy synchronizacji lokalnej kopii. Weryfikacja końcowa dotyczy rewizji CI.

## Co sprawdzono

1. **T-DET-01/02.** Każda reguła ma próbę poniżej i na progu oraz weryfikację ID dowodów, czasu, priorytetu i pseudonimu. Dla ostatniego zdarzenia oddalonego od pierwszego o 299,999999 s powstał alert. Przy 300 s i 300,000001 s nie powstał. Test uwzględnił dostarczenie środkowej próby na końcu. Noc obejmuje 00 UTC, wyklucza 06 UTC.
2. **T-DET-03.** Dziesięć prób z ośmioma blokadami, jednym błędem i jednym sukcesem w nocy wywołało tylko alarm ruchu. Oddzielne identyfikatory klientów nie składają się na jedną serię. Odrzucenia HTTP, operacje resetu oraz v1 nie zwiększyły liczników logowania.
3. **T-DET-04.** Pięć różnych decyzji dostarczonych trzykrotnie równolegle dało pięć zapisów i jeden alert. Dziesięć paczek po sto błędów tą samą nocą i dla tej samej pary dało 1000 decyzji oraz trzy alerty różnych typów, łącznie 18 ID dowodów. Aktualizacja schematu oraz ponowna dostawa pięciu starych zdarzeń zachowały ich liczbę bez wstecznego alarmu.
4. **T-DET-05.** Sprawdzono cztery niepoprawne pola z dodatkową linią, brak zapisu znacznika i brak sieciowego odczytu alertów. D4-01 odtworzono kontrolowanym błędem SQLite. Po poprawce otrzymano 503 bez skrótu potwierdzenia. Po usunięciu przyczyny powtórzenie tej samej paczki nie podwoiło alarmu.
5. **T-DET-06.** W integracji Linux pięć zdarzeń wygenerowano w prywatnym outbox Edge i wysłano przez HTTPS do kolektora za Nginx. Potwierdzono dokładnie jeden alert repeated. Ten fragment korzysta z przygotowanych decyzji, bez pięciu sieciowych prób haseł. Oddzielnie przeszły testy formularza. W Windows GUI przygotowane zdarzenia uruchomiły widok administratora. Test sprawdził brak pseudonimu na liście i zniknięcie treści po utracie sesji oraz wylogowaniu.

## Scenariusz incydentu na prezentację

W świeżym, tymczasowym pokazie Windows wykonaj [scenariusz jednego konta](../../../README.md#pokaz-alertu-dla-jednego-konta). Oczekuj pięciu błędów, poprawnego wejścia administratora i alertu Jedno konto. W nocy może pojawić się też Nocna seria. To instrukcja ręcznego pokazu, nie deklaracja przeprowadzenia prezentacji.

**Interpretacja.** Administrator sprawdza godziny, kod reguły i wyniki w dzienniku. Seria może wynikać z pomyłki użytkownika. Sam sygnał nie rozstrzyga o włamaniu. Opisz oddzielnie decyzję Edge, wpis proxy i alert Cloud. Nie sumuj tych trzech śladów jako trzech prób.

## Odtworzenie testów

Windows PowerShell, główny katalog osobnej, zsynchronizowanej kopii `stage-04-detection` lub `develop` po integracji. Wymagane Git, Python 3.13 z Tk i przygotowane .venv z requirements-dev.txt według README. Poniższe polecenia sprawdzają gałąź i SHA, następnie wykonują powiązane testy oraz pełną serię i pokazują tabelę pokrycia. Oczekuj kodów 0 i braku niepowodzeń. Jeśli lokalna kopia ma niezatwierdzone zmiany, zachowaj je i porównaj z wersją GitHub przed synchronizacją.

```powershell
git status --short --branch
git rev-parse HEAD
$python = '.\.venv\Scripts\python.exe'
& $python -E -m pytest -q tests/test_detection.py tests/test_cloud.py tests/test_desktop.py
& $python -E -m coverage run --source=edge,cloud,edge_demo,telemetry,storage,poc,scripts -m pytest -q -rs
& $python -E -m coverage report
```

[Kontrole jakości i wymagania laboratorium Linux](../stage-03-hardening/verification.md#odtworzenie) pozostają takie same. Dla bieżącej gałęzi w osobnym laboratorium Linux z Bash z katalogu głównego uruchom `bash scripts/test-monitoring.sh`. Dodatkowy komunikat PASS potwierdza jedno zgłoszenie repeated. Lokalnego E11, testu produkcyjnego i oceny jakości ML nie wykonywano.

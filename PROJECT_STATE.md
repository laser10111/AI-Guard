# AI Guard · etap 6 · 20.12.2026 · AUDIT

Gałąź stage-06-dashboard od develop 852bfa6 po PR #9. [Kod do recenzji](https://github.com/laser10111/AI-Guard/commit/d8c0a4f182048f08e172cc13fe4cc5bebe56dc81) · [instrukcja dla recenzenta](docs/evidence/stage-06/review.md) · [dowody](docs/evidence/stage-06/verification.md) · [audyt własny](docs/security/audits/stage-06.md).

AG-050–057 w audycie. Osobny panel HTTPS na 127.0.0.2:9446 ma własne tożsamości, dostęp do Cloud tylko do odczytu, filtrowanie, statystyki, alerty, opcjonalną ocenę ML oraz eksport zbiorczy JSON. Pokaz Tk z etapu 4 jest odrębny. Do testów w pamięci wystarczy dedykowane środowisko w kopii Work.

Pełna lokalna regresja Windows 128 i 18 podprzypadków PASS, 89% pokrycia. [CI kodu](https://github.com/laser10111/AI-Guard/actions/runs/50660750042) Windows i Linux PASS. Chrome i HTTPS panelu sprawdzono w CI Linux. Lokalna weryfikacja certyfikatu oraz lokalny pip-audit BLOCKED. D6-01 i D6-02 poprawione, retest PASS.

Security Gate otwarta. Bez integracji na czas niezależnego przeglądu. Przy wznowieniu sprawdź stan gałęzi i CI. Skonsoliduj faktycznie przekazane uwagi, zweryfikuj je w izolacji, dodaj testy, popraw i powtórz ocenę. Nie rozpoczynać etapu 7 ani nie zmieniać main bez zgody. Prezentacja etapów 4–5 przypada 16.01.2027.

## Historia etapu 5 · v0.4.0 · 17.12.2026

**Etap 5 · AG-041–049 · Security Gate PASS dla opcjonalnego obserwatora 9dbae23.** [Audyt](docs/security/audits/stage-05.md) · [dowody](docs/evidence/stage-05/verification.md) · [CI Windows i Linux](https://github.com/laser10111/AI-Guard/actions/runs/50102333586).

Cloud może oceniać ostatnie zamknięte okno UTC po włączeniu opcji `--shadow`. Wyniki to lokalne agregaty. W aplikacji nadal alarmują reguły. [Pokaz na dwóch klientach](docs/machine-learning/shadow.md) · [ocena na 16 128 oknach](docs/machine-learning/ml-evaluation.md). Las uzyskał 66,58% Recall wobec 71,28% dla reguł po kalibracji. Nie zmieniono progów po teście.

Windows lokalnie i w CI 120 testów oraz 18 podprzypadków PASS, Linux 119 oraz 18 PASS i jedno pominięcie. Pokrycie Windows 89%, cloud/shadow.py 100%. D5-01 poprawiono. Lokalny pip-audit BLOCKED, obie platformy w CI PASS. Kontrole zapisanego wcześniej 326bbef także zakończyły się powodzeniem w [przebiegu 49599799617](https://github.com/laser10111/AI-Guard/actions/runs/49599799617).

Przy wznowieniu sprawdź stan PR z stage-05-ml do develop i najnowsze CI. Termin prezentacji etapów 4–5 to 16.01.2027. Nie rozpoczynać etapu 6 ani nie modyfikować main bez zgody. Zachować dane historyczne oraz protokół testu. Nowe hipotezy wymagają nowego zbioru.

## Historia etapu 5 · 15.12.2026

**Etap 5 · porównanie offline na stage-05-ml od develop 42389df · etap w toku.** [Wyniki](docs/machine-learning/ml-evaluation.md) · [odtworzenie i testy](docs/evidence/stage-05/verification.md) · [audyt częściowy](docs/security/audits/stage-05.md).

Na zlecenie autora zakończono AG-041–044 i AG-046–048. Po zamrożeniu d4f96d3 w 16 128 syntetycznych oknach na 787 incydentów wykryto 561 regułami po kalibracji, 524 lasem oraz 562 sumą obu metod. Suma dodała 74 fałszywe alarmy. Brak uzasadnienia do zmiany działania aplikacji. Bieżące reguły v0.3.0 pozostają bez zmian.

Lokalna pełna regresja Windows 111 testów i 18 podprzypadków PASS, pokrycie 89%. Przy wznowieniu sprawdź stan gałęzi i najnowsze CI. AG-045 TODO, AG-049 AUDIT. Security Gate całego etapu 5 otwarta. Przed integracją ustalić rolę modelu w API. Nowa hipoteza wymaga nowego testu. Prezentacja 16.01.2027. Nie rozpoczynać etapu 6 ani nie zmieniać main bez zgody.

## Historia etapu 4 · zintegrowano przez PR #8

**Etap 4 · AG-035–040. Security Gate PASS dla laboratoryjnego kodu 82a7cca.** [Audyt](docs/security/audits/stage-04.md) · [dowody](docs/evidence/stage-04/verification.md) · [CI](https://github.com/laser10111/AI-Guard/actions/runs/49590981798).

Gałąź stage-04-detection od develop dfad51b. Cztery reguły logowań v2 działają w Cloud. Ruchome okno 300 s, zapis alertu razem ze zdarzeniami, ochrona przed duplikatami. Administrator pokazu otwiera Monitoring Cloud → Alerty. [Scenariusz](README.md#pokaz-alertu-dla-jednego-konta) wymaga wyłącznie danych fikcyjnych. Alert nie blokuje konta.

Windows CI 102 testy i 18 podprzypadków PASS. Linux 101 i 18, jedno pominięcie GUI, pokrycie instrukcji modułu reguł 100%, łącznie 66%. D4-01 poprawiono i sprawdzono. Pełna lokalna regresja BLOCKED po utracie połączenia Work. Lokalny pip-audit BLOCKED, CI obu systemów PASS. Nie zmieniano zabezpieczeń Windows.

Po odzyskaniu połączenia potwierdzono zgodność siedmiu lokalnych plików z 82a7cca i zsynchronizowano kopię Work z develop bez utraty zmian.

## Historia etapu 3.1 · zintegrowano przez PR #7

# AI Guard · v0.2.1 · 15.12.2026

**Etap 3.1 zakończony w zakresie laboratoryjnym. Security Gate PASS dla kodu 7351d2d.** [Audyt](docs/security/audits/stage-03-hardening.md) · [dowody](docs/evidence/stage-03-hardening/verification.md) · [CI](https://github.com/laser10111/AI-Guard/actions/runs/49583447047).

Gałąź stage-03-hardening od develop 76a89f9. AG-078–082 zrealizowane. Nginx rozdziela klientów, usługi wymagają certyfikatu bramy, F05 v2 rozróżnia odmowy i ograniczenia, obie kolejki izolują wadliwe rekordy. Zachowano pokaz okienkowy i dotychczasowe PoC. Lokalnie 84 testy + 18 podprzypadków, pokrycie 87%. CI Windows i Linux PASS, również pip-audit w obu zadaniach. Lokalnie ponowienie pip-audit BLOCKED, wersje różnią się od CI. E11 Windows Work pozostaje ograniczeniem, bez zmian ochrony hosta.

Przed wznowieniem sprawdź stan PR do develop i wynik CI dla najnowszego SHA. Kopia Work to F:\workspace\AI-Guard-M2. Pokaz przez Start-AI-Guard.cmd korzysta z danych tymczasowych, bez ruchu sieciowego. Integrację z Nginx odtwarza osobne laboratorium Linux.

Etap 4 nie został rozpoczęty. Zaczekaj na decyzję autora w sprawie AG-035–040. Prezentacja etapów 4–5 przypada 16.01.2027. [Protokół AG-082](docs/machine-learning/experiment-plan.md) czeka na wykonanie w etapie 5. AG-083–085 zostają w etapie 7. Nie zmieniaj main bez wyraźnej zgody.

## Historia poprzedniego etapu

# AI Guard — monitoring v0.2.0, 13.12.2026

Etap 3 na `stage-03-cloud`, kod `15d98db`. [Audyt](docs/security/audits/stage-03.md)
i [dowody](docs/evidence/stage-03/verification.md). Security Gate PASS dla prototypu.
Pełna seria 55 testów i 18 podprzypadków PASS. Nginx oraz TLS Edge–Cloud PASS na Linuxie
w [CI](https://github.com/laser10111/AI-Guard/actions/runs/49146590515).
Na Windows Work test sieciowy 9443 BLOCKED, szczegóły w dowodach. Nie zmieniano ochrony hosta.

Pokaz w `F:\workspace\AI-Guard-M2` działa dwuklikiem Start-AI-Guard.cmd.
Po zalogowaniu jako Administrator wybierz Monitoring Cloud. Kolektor ma oddzielną SQLite.
W oknie zapis jest automatyczny, bazy tymczasowe, bez ruchu sieciowego. W laboratorium Linux
eksporter działa partiami na wywołanie. Nginx dostarcza minimalny log HTTP.
[Scenariusz](README.md) obejmuje zwykłe konto, odmowę i weryfikację liczników.

Przy wznowieniu sprawdź stan integracji gałęzi i CI. Kolejny zakres to AG-035–040
po decyzji autora. Nie rozpoczęto detekcji. Main wymaga odrębnej zgody.
Poniższe wpisy są historyczne.

## Stan po weryfikacji lokalnej, 12.12.2026

Próbny odbiór M2 przypada 13.12.2026 według autora. [Lista M2](docs/management/m2-checklist.md).
Edge v0.1.0 (AG-016–025) zintegrowano przez [PR #2](https://github.com/laser10111/AI-Guard/pull/2).
Punktem odniesienia jest `develop` na `9a47b60`. [CI](https://github.com/laser10111/AI-Guard/actions/runs/48949212296)
zaliczyło HTTPS na Linux i Windows oraz formularz Chrome na Linux.

## Stan kopii Work

- W `F:\workspace\AI-Guard-M2` działa `.venv` z Pythonem 3.13.15. PyPI i instalacja z requirements-dev.txt działają.
- Lokalnie zaliczono 29 testów i 18 podprzypadków, kontrole kodu, audyt 64 pakietów oraz odtworzenie wyników PoC M2.
- Na PC serwer Edge wystartował, ale pokaz HTTPS na porcie 8443 jest **BLOCKED**. [Diagnoza E11](docs/evidence/stage-02/e11.md) na cb09c21 potwierdziła podmianę certyfikatu przez filtr HTTPS w obu wariantach. Lokalny Chrome **NOT RUN**.
- Obie role sprawdzono dodatkowo przez TLS w pamięci. Serwer zakończono. Nie przygotowano trwałej bazy ani kont demonstracyjnych.
- Docker i Compose są niedostępne w tej sesji. Scenariusz testu wewnątrz jednego kontenera pozostaje **NOT RUN**. [Audyt](docs/security/audits/stage-02.md) i [dowody](docs/evidence/stage-02/verification.md) opisują zakres prób i ograniczenia.

Przy wznowieniu sprawdź stan gałęzi i ponów próbę HTTPS w zatwierdzonym laboratorium z potwierdzoną tożsamością serwera.
Do tego czasu na M2 można pokazać testy lokalne i dowody CI. Etap 3 wymaga nowej dyspozycji.
Terminy M3/M4 wymagają potwierdzenia. Wydanie na main wymaga zgody autora.

## Pokaz lokalny 13.12.2026 — AG-024

W kopii Work na lokalnej gałęzi `agent/edge-demo` uruchom `Start-AI-Guard.cmd`
dwuklikiem. Wymaga istniejącej .venv z requirements-dev.txt i Pythona z Tk.
Wybierz Użytkownik lub Administrator, kliknij Zaloguj, sprawdź dostęp do
/admin i wyloguj się. Losowe dane i oddzielna baza SQLite są tymczasowe.

Okno korzysta z istniejących tras FastAPI przez HTTPX ASGI w jednym procesie.
Nie otwiera portu. Weryfikacja HTTPS na Windows pozostaje BLOCKED (E11).
Lokalna próba przycisków potwierdziła odmowę dla błędnego hasła (401),
role (403/200) i odmowę po wylogowaniu (401). Pytest 29 testów i 18
podprzypadków PASS. Ruff i Bandit od medium dla klienta PASS.

## Interfejs Edge 13.12.2026 — AG-024

Okno można skalować i maksymalizować.
Przycisk w prawym górnym rogu i Ctrl+T przełączają jasny oraz ciemny motyw w bieżącym
uruchomieniu. Dziennik okna zawiera czas, nazwę operacji i kod odpowiedzi dla ośmiu
ostatnich zdarzeń. Grafika odcisku palca jest dekoracyjna. Program nie pobiera biometrii.

Sprawdzono skalowanie w ośmiu rozmiarach od 810×520 do 2560×1350, maksymalizację,
zmianę motywu przy edycji danych oraz podczas aktywnej sesji i scenariusze
401, 403, 200 oraz wylogowanie. Kontrole klienta nie obejmują testu sieciowego E11.

## Odzyskiwanie dostępu w oknie Edge — 13.12.2026

Na gałęzi `agent/edge-demo` w ciągu 5 minut po zalogowaniu kliknij
„Wygeneruj kod zapasowy”. Zapisz kod, ukryj go, wyloguj się i wybierz
„Zapomniałem hasła”. Podaj login, kod oraz dwukrotnie fikcyjne hasło
(12–128 znaków). Po zmianie wpisz je ręcznie. Konto, nowe hasło i kod
istnieją tylko do zamknięcia tej instancji aplikacji. Używaj danych fikcyjnych.
Nie dodano tras sieciowych ani zmian w Cloud. [Zasady](docs/security/identity-management.md).

## Zapamiętaj hasło — klient okienkowy, AG-024

Opcja domyślnie wyłączona. Po udanym logowaniu uzupełnia pole po wylogowaniu
tylko dla wybranego konta w tym uruchomieniu. Odznaczenie lub reset hasła
usuwa zapamiętaną wartość. Zakładki kont nadal wstawiają początkowe dane
demonstracyjne. Po zmianie hasła to uzupełnianie przestaje działać dla tego konta.
Każdy z dostępem do okna może użyć zapamiętanego hasła. Tylko fikcyjne dane.
Sprawdzono w obu motywach wylogowanie, różne role, błędne hasło, odznaczenie
opcji i reset przy użyciu kodu. Próby GUI PASS.

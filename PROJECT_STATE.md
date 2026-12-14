# AI Guard — etap 3.1 WSTRZYMANY na prośbę autora, 14.12.2026

Punkt wznowienia w F:\workspace\AI-Guard-M2 na gałęzi stage-03-hardening od develop 76a89f9 (v0.2.0).
Security Gate OTWARTY. AG-078–082 IN PROGRESS. Bez integracji i bez etapu 4.
Commit 5a56c87 jest na GitHubie. [CI Linux i Windows](https://github.com/laser10111/AI-Guard/actions/runs/49343271511) PASS, w tym Nginx i mTLS na Linuxie.
Windows lokalnie 76 testów i 18 podprzypadków PASS, coverage 85% instrukcji dla tej rewizji.
W punkcie zapisu dodano kontrolę pliku tokenów, trwałą diagnostykę błędów eksportu i dodatkowe testy. Po dodatkach na Windows lokalnie 81 testów i 18 podprzypadków PASS w 33,59 s, coverage 87% (1698 instrukcji, 228 niepokrytych). CI dla punktu zapisu do weryfikacji.

## Wznowienie

1. Przeczytaj AGENTS.md. Porównaj stan lokalny i origin/stage-03-hardening, sprawdź CI dla najnowszego SHA. Zachowaj lokalne zmiany. Sprawdź pełną regresję w .venv Python 3.13, coverage dla edge,cloud,edge_demo,telemetry,storage,poc,scripts, Ruff, Bandit, pip-audit i scripts/check_foundation.py. Sprawdź też log integracji Linux. Lokalny Docker i Nginx niedostępne, E11 Windows 9443 pozostaje ograniczeniem.
2. Dokończ rejestr i dowody w docs/security/audits/stage-03-hardening.md oraz docs/evidence/stage-03-hardening/verification.md. Nie powtarzaj pełnego audytu. Źródła Untitled.docx AUD01–11, audyt_ai_guard.md AUD01–07, zrzuty i rozmowa. Nie przypisuj autorstwa niepodpisanym materiałom bez potwierdzenia. Zweryfikuj i policz unikalne ustalenia oraz statusy.
3. Na bazie odtworzono sześć poprawnych prób dających 5 × 303 i 429, odmowę z innego adresu, tylko pięć zdarzeń i zatrzymanie eksportu pięciu wpisów przez pierwszy starszy niż 24 h. Poprawki obejmują mTLS bramy, limity pary konto–klient, klienta i instancji, zwrot po sukcesie, F05 v2 z pseudonimami, odzyskiwanie, DLQ, dzielenie paczek, retry, watch, rotację logów, SQLite, GUI i CI. Powiąż z tests/test_hardening.py. Ograniczenia obejmują wspólny NAT, limit globalny, retencję DLQ, rotację sekretów i pełną izolację etapu 7.
4. Uzupełnij plan ML etapu 5 bez modyfikacji PoC. Historyczny test 600 okien, 120 ataków, noc 0 TP i 42 z 62 FP, spraying 40 okien z 139 porażkami na 619 prób. Zaplanuj niezależny test, kalibrację osobno, realistyczne klasy w każdej porze i sygnały obserwowalne po limitowaniu.
5. Uzupełnij dokumentację architektury, STRIDE, ryzyk, zabezpieczeń, usterek, testów, backlogu i harmonogramu (prezentacja 16.01.2027). Dopiero po ponownej weryfikacji i Gate rozważ PR do develop. Nie zmieniaj main.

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

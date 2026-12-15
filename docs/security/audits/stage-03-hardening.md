# Etap 3.1 · audyt ukierunkowany v0.2.1

14–15.12.2026 · AG-078–082 · baza v0.2.0 na `develop` (`76a89f9`), zmiany `5a56c87`, `99feb85`, `99e7082`, `7351d2d`. [Wyniki i sposób odtworzenia](../../evidence/stage-03-hardening/verification.md) · [poprzedni audyt](stage-03.md).

**40 pozycji, w tym 38 potwierdzonych i 2 odrzucone.** Spośród potwierdzonych 25 naprawiono, dla 7 ograniczono ryzyko, 6 odroczono. W liczbie 40 są dwa dodatkowe przypadki W (H16 i H19). Z samych uwag wejściowych pochodzi 38 pozycji po scaleniu duplikatów.

## Zakres i pochodzenie

Porównano ustalenia z kodem, testami i założeniami jednego laboratorium na loopback. Nie powtarzano całego audytu. Ryzyko opisuje skutki przed poprawką w tym środowisku. Wysokie oznacza utratę podstawowej funkcji dla całego laboratorium. Średnie oznacza częściową niedostępność, utratę sygnału lub zniekształcenie wyniku. Niskie obejmuje rzadkie warunki, ergonomię i dodatkowe bariery. Nie ekstrapolujemy na wdrożenie publiczne.

- D01–11 oznaczają numery AUD z `Untitled.docx`. C01–07 pochodzą z `audyt_ai_guard.md`. Wątek ML autor projektu przypisał Gemini 4 Carbon. Oba pliki są niepodpisane. Brak jednoznacznego powiązania D z Gemini 4 Neon, dlatego zachowujemy oznaczenie pliku.
- O oznacza fragment oceny Claude Opus 5.5 o blokadach. Z to tabela ze zrzutu bez pewnego autorstwa. G to omówienie wcześniejszych uwag przez GPT-6.2 w rozmowie. Nie traktujemy omówienia jako drugiego niezależnego pomiaru. W oznacza weryfikację własną.
- Jedna pozycja odpowiada jednemu problemowi i decyzji. Połączono powtórzenia i rozdzielono wielowątkowe AUD. Sugestie redakcyjne, wybór licencji i porządki `.gitkeep` wyłączono z liczby ustaleń technicznych. Nie publikujemy surowych załączników.
- **F** naprawiono, **M** ograniczono, **P** pozostawiono do zaplanowanego etapu, **R** odrzucono wobec sprawdzanej wersji. F, M i P są potwierdzone. Kolumna „Weryfikacja” odróżnia pomiar od inspekcji. Nazwy testów bez `test_` dotyczą głównie `tests/test_hardening.py`. **TLS** oznacza `scripts/test-monitoring.sh` z `tests/cloud_https.py`. Pozycje P opisują kryterium przyszłego testu.

## Logowanie i obserwowalność

| ID | Źródło | Miejsce i problem | Ryzyko | Weryfikacja | Decyzja | Regresja | Stan |
|---|---|---|---|---|---|---|---|
| H01 | D01 C01 O | edge/main.py, monitoring.conf · wspólny adres Nginx | wysokie | Kod 0.2.0 czytał adres połączenia | Adres z gniazda bramy, pojedynczy X-Real-IP, mTLS do usług, bez zaufania do nagłówków w trybie samodzielnym | TLS, gateway_validates_metadata | F |
| H02 | O C01 | edge/store.py · blokada konta między adresami | średnie | Poprawny login z drugiego adresu dawał 429 | Limit pary konto–adres oraz osobne budżety adresu i instancji | success_does_not_spend_budget | F |
| H03 | C01 | Store.reserve_attempt · sukces zużywał limit | średnie | Szósta próba poprawna dawała 429 | Zwrot rezerwacji przy sukcesie | success_does_not_spend_budget | F |
| H04 | D01 D04 | infrastructure/monitoring.conf · brak ograniczeń ruchu | średnie | Inspekcja konfiguracji | Limit formularzy, ruchu i połączeń po obu stronach | TLS, 429 i 413 | F |
| H05 | C01 Z G | Store.authenticate · niewidoczne blokady | średnie | Pięć zapisów na sześć prób | login_throttled z wynikiem limited, osobno od błędu hasła | signal_under_limits | F |
| H06 | C01 Z G | telemetry.py · brak korelacji nieznanych kont i klientów | średnie | W v1 null, brak peer | UUID z HMAC i osobne dziedziny dla kont i adresów | signal_under_limits | F |
| H07 | D03 C03 | edge/recovery.py · brak śladu odzyskania | średnie | Brak zapisu w starej ścieżce | Pięć zdarzeń v2, zapis razem ze zmianą stanu | recovery_atomic_and_private | F |
| H08 | C03 | Recovery.reset · jeden mały limit wspólny | niskie | Analiza lokalnego okna | 5 na cel i 30 na instancję w 300 s, pozostał limit ochronny całego procesu | recovery_budget_and_unknown_users, recovery_atomic_and_private | M |
| H09 | D09 C03 | monitoring.conf · brak zdarzeń bez odpowiedzi Edge | średnie | Stary log wymagał ID upstream | Nginx generuje własny identyfikator przy braku ID odpowiedzi | TLS, 400/413/429 w Cloud | F |
| H10 | D09 C04 | monitoring.conf, same_origin · Host nadpisany | średnie | Niezgodność localhost z Origin w kodzie | Dwa jawne hosty z portem, zachowanie Host i ścisły Origin | TLS, gateway_validates_metadata | F |
| H11 | D04 | edge/main.py, cloud/main.py · powolne żądania | średnie | Ocena konfiguracji, bez testu przeciążenia sieci | Buforowanie i timeouty Nginx, wczesna walidacja, limity workerów. Brak globalnej gwarancji czasu całego połączenia | form_read_deadline, cloud_header_and_timeout | M |
| H12 | D05 C07 | recovery.issue, Store, cloud/__main__.py · koszt Argon2 przed odmową i w eksporcie | średnie | Inspekcja kolejności | Kontrola sesji i miejsca przed kosztem, ponowna kontrola przy zapisie, eksporter pomija skrót zastępczy | no_early_argon, cli_export_and_watch | F |
| H13 | D11 C07 | edge/main.py · niejednoznaczny format i wymiana CSRF w drugiej karcie | niskie | Odczyt starego parsera | Jeden typ, brak kodowania, powtórne GET zachowuje poprawny token | precheck_headers | F |
| H14 | D11 | edge/store.py · zmiana nazwy nie cofa sesji | niskie | Inspekcja triggera | Cofnięcie i ponowne sprawdzenie tożsamości | legacy_migration_and_rename | F |
| H15 | D11 C07 | edge_demo.py · błędna odpowiedź przerywa obsługę okna | niskie | Ocena obsługi HTTP i CSRF | Sprawdzenie odpowiedzi, komunikat i czyszczenie stanu | desktop_recovery_delivery_and_fail_closed na Windows | F |
| H16 | W | Store.authenticate · ponowne użycie rowid po wygaśnięciu | niskie | Symulacja pauzy 301 s, znikła nowa rezerwacja | Zwrot wymaga zgodności identyfikatora, czasu, konta i adresu | late_success_preserves_new_reservation | F |

## Dostarczanie, dane i infrastruktura

| ID | Źródło | Miejsce i problem | Ryzyko | Weryfikacja | Decyzja | Regresja | Stan |
|---|---|---|---|---|---|---|---|
| H17 | D02 C02 Z G | edge/export.py · stary lub konfliktowy wpis zatrzymuje źródło | wysokie | 25 h, w bazie pozostało pięć pozycji | Podział przy 409/422, tylko odrzucony pojedynczy rekord do trwałej DLQ | quarantine_mixed_and_restart, conflict_isolated_and_ack_compare | F |
| H18 | D02 D10 C02 | edge/queue.py · wadliwy rekord przed wysyłką | średnie | Uszkodzony wynik i JSON | Sprawdzenie obu źródeł i kwarantanna w transakcji | quarantine_mixed_and_restart | F |
| H19 | W | Outbox.events · uszkodzony UTF-8 przerywa pobieranie przed walidacją | średnie | Obie kolejki zwróciły brak wyniku na 99feb85 | Wąski dekoder zwraca uszkodzone bajty do odrzucenia przy walidacji | invalid_sqlite_text_isolated | F |
| H20 | D02 | edge/proxy.py · niepoprawne linie, obrót i skrócenie logu | średnie | Przełączenie na .1 i nadpisanie | Kursor, tożsamość pliku, skrót ostatnich bajtów, kwarantanna. Starszych utraconych generacji nie odtworzymy | rotation_corruption_and_drain | M |
| H21 | D07 C02 | edge/export.py · błędy przejściowe i nieczytelny stan | średnie | Symulowane odpowiedzi i transport | Do trzech prób, opóźnienie, trwały kod błędu, zachowanie danych | backoff_success, stop_preserves_unconfirmed | F |
| H22 | D07 C07 Z G | cloud/__main__.py · jedna paczka, brak cykliczności | średnie | 251 poprawnych rekordów | Ograniczony cykl oraz opcjonalny watch | rotation_corruption_and_drain, cli_export_and_watch | F |
| H23 | D06 C07 | storage.py · krótkie czekanie i konkurencja SQLite | średnie | Ryzyko z konfiguracji, brak dowodu trwałej utraty przez brak WAL | 5 s, FULL i krótkie transakcje. Pozostaje jeden piszący | concurrent_distinct_writes_and_chronology, concurrent_batch_acknowledgements, proxy_capacity_and_concurrent_ack | M |
| H24 | D06 | stare acknowledge · ryzyko promocji transakcji odczytu do zapisu | brak | Stare executemany zaczynało od DELETE bez poprzedzającego odczytu w tej transakcji | Odrzucono diagnozę. Nowa kontrola porównuje także treść przed usunięciem | write_failure_after_delivery, conflict_isolated_and_ack_compare | R |
| H25 | D08 | storage.py, scripts/check-lab.ps1 · okno uprawnień i ACL | średnie | Inspekcja otwierania i kontrola plików | Prywatny katalog i tryb od utworzenia, weryfikacja ACL CLI. Pozostaje wspólny właściciel | private_modes | M |
| H26 | D10 | Ledger.summary · kolejność odbioru zamiast wystąpienia | niskie | Odwrócone czasy dostaw | Kolejność UTC z rowid dla remisów | concurrent_distinct_writes_and_chronology | F |
| H27 | D10 C07 | cloud/main.py, edge/proxy.py · nietrwałe liczniki błędów | niskie | Inspekcja stanu w pamięci | SQLite dla odrzuceń i diagnostyki. Przy niedostępnym dysku licznik zastępczy pozostaje ulotny | quarantine_mixed_and_restart, stop_preserves_unconfirmed | M |
| H28 | D11 C07 | test-monitoring.sh, export.py, Cloud · start, klucze i polityka HTTPS | niskie | Porównanie konfiguracji | Gotowość TLS, osobne pary i role X.509, minimum 1.2 w bramie i kliencie, HSTS i nosniff kolektora | TLS, cloud_header_and_timeout | F |
| H29 | C06 | foundation.yml · niepełne wyzwalacze | średnie | Brak main i przyszłych etapów w filtrze | main, develop, stage-**, agent/** i PR na obie gałęzie. Nie testowano zapisem na main | przegląd YAML i rzeczywisty push stage-03-hardening | F |
| H30 | C06 D11 | README, CI · wersja pip, zakres kontroli, ścieżka i stan wydania | niskie | Inspekcja, stary pip z raportu nie był uruchamiany | pip 26.2.1, uzupełnione polecenia, aktualna gałąź i odnośniki | pip check, audyt CI, przegląd poleceń | F |
| H31 | D11 C07 | scripts/check_foundation.py · token usługowy poza wzorcem | średnie | Wzorce v0.2.0 | JSON źródeł i Bearer dla 64 znaków hex | scanner, kontrola historii | F |
| H32 | D11 | requirements*.txt · brak zamrożenia całego drzewa | niskie | Bez hashy zależności pośrednich | Wersje bezpośrednie i pip, zapis wersji w CI, audyt. AG-085 | przyszły test instalacji z hashami na obu systemach | M |
| H33 | C07 | check_foundation.py · procesy na każdy obiekt Git | niskie | Inspekcja pętli po historii | Dla małego repo wystarcza, AG-085 oceni tryb wsadowy | porównać liczbę obiektów i trafienia | P |
| H34 | C07 | poc/isolation_forest.py · ostrzeżenia składni nosec | niskie | Inspekcja komentarza | Oddzielono uzasadnienie B311 bez zmiany generatora | Bandit, reprodukcja PoC w CI | F |
| H35 | Z G D | Cloud, logi i DLQ · brak retencji i ochrony archiwum | średnie | Inspekcja cyklu życia | Prywatne laboratorium, AG-083 przed trwałym wdrożeniem | przyszły test limitu dysku i audyt zachowania DLQ | P |
| H36 | Z G | docs/management/backlog.md · nieaktualny status monitoringu | brak | Na bazie 76a89f9 AG-026–034 już DONE | Uwaga dotyczy wcześniejszego stanu | porównanie Git bazy | R |

## Wiarygodność eksperymentu

| ID | Źródło | Miejsce i problem | Ryzyko | Weryfikacja | Decyzja | Regresja w etapie 5 | Stan |
|---|---|---|---|---|---|---|---|
| H37 | C05 | make_split · brak ataków nocnych | średnie | 0 ze 120 | Obie klasy przez całą dobę | sprawdzić tabelę godzina × klasa | P |
| H38 | C05 | baseline · samodzielny alarm nocny | średnie | 42 z 62 FP wyłącznie przez godzinę | Uczciwa baza i osobny wariant bez czasu | porównać FPR według pory | P |
| H39 | C05 | make_split · nierealny spraying | średnie | 139 niepowodzeń na 619 prób | Nieliczne próby na konto i przewaga niepowodzeń | kontrola profilu przed ograniczeniami i po nich | P |
| H40 | C01 C05 | FEATURE_NAMES · próby generatora różne od obserwacji | średnie | Próba 12 zdarzeń daje 5 lub 10 faktycznych odmów hasła | Cechy z F05 i jawne ograniczenia obserwacji | zgodność z odtworzeniem strumienia | P |

## Ponowny przegląd i decyzja

Przejrzano zaufanie do nagłówków i certyfikatów, moment pobrania rezerwacji i jej zwrotu, granice transakcji resetu, selekcję rekordów DLQ i porównanie treści przed ACK. Weryfikacja ujawniła H16 i H19. Najpierw potwierdzono niepowodzenie testów, następnie poprawiono kod i powtórzono regresję. Testy rozróżniają błędy transportowe od 409/422. Żaden przypadek nie wymagał wyłączenia ochrony systemowej. Podział paczek nie zmienił kontroli świeżości, tożsamości ani sumy przy odbiorze.

Potwierdzono widoczność sygnałów wobec jednego i wielu kont na poziomie Edge. Samo odrzucenie w bramie dostarcza tylko metadanych HTTP. Nie znamy celu próby, gdy żądanie nie dotarło do Edge. Skuteczność faktycznej detekcji nie została zmierzona. [Protokół ML](../../machine-learning/experiment-plan.md) zamyka zadanie planistyczne AG-082, pozostawiając wykonanie H37–40 na etap 5.

**Security Gate PASS dla prototypu laboratoryjnego na 7351d2d.** Oba zadania CI i testy wymagane dla tej konfiguracji zaliczono. Nie pozostało znane nierozwiązane ustalenie wysokie lub krytyczne w sprawdzonym zakresie ani wykryty sekret. Lokalny pip-audit 15.12 BLOCKED, dlatego decyzja o zależnościach dotyczy zestawów sprawdzonych w CI. Nie obejmuje lokalnego HTTPS z E11, instalacji produkcyjnej ani trwałego archiwum. AG-083–085 obejmują ryzyka wdrożeniowe. Wymagać zielonego CI dla końcowego PR do develop. Start etapu 4 wymaga oddzielnej decyzji autora.

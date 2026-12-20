# Plan testów — AG-013

Autor uruchamia testy na fikcyjnych danych. Przed integracją zachowuje identyfikator wersji, wynik, opis poprawki i wynik powtórzenia. Testy usług czekają na izolowane środowisko.

| ID | Etap i przypadek | Oczekiwany wynik |
|---|---|---|
| T-ML-01/02/03 | M2: podział danych, zmiana etykiety, ponowienie eksperymentu | Brak wspólnych identyfikatorów i czasów, cechy niezależne od etykiety, identyczny wynik dla tego samego ziarna |
| T-AUTH-01/02 | Edge: poprawne i błędne logowanie, kontrola danych w bazie | Sesja tylko po sukcesie, w bazie skrót hasła i sesji |
| T-AUTH-03/04 | Edge: brak CSRF, wylogowanie i ponowne użycie wygasłej sesji | Odmowa operacji lub ponowne żądanie logowania |
| T-LOG-01/02 | Logowanie z oznaczonymi fikcyjnymi wartościami i korelacja proxy | Brak wartości poufnych w obu logach, wspólny request_id, jedna próba w liczniku |
| T-API-01 | Kolektor: fikcyjny token innego źródła | Odmowa, liczba rekordów bez zmian |
| T-API-02/03 | Powtórzenie poprawnej paczki, potem paczka z błędnym rekordem | Jedna kopia każdego zdarzenia, brak częściowego zapisu |
| T-API-04 | Paczka przekraczająca limit o jeden bajt | Odrzucenie przed zapisem |
| T-DET-01 | Reguły: sekwencje tuż poniżej i na progu | Alert zgodny z regułą, identyfikatory źródłowych zdarzeń |
| T-UI-01/02/03 | Panel: konto zwykłe, konto admina, zapis operacji | Odmowa dla zwykłego konta, bezpieczne wyświetlenie danych adminowi i wpis audytowy |


## Rozszerzenie testów etapu 2
| ID | Test | Oczekiwany wynik |
|---|---|---|
| T-AUTH-01/02 | test_success_hashes_cookie_and_telemetry, test_generic_error_no_enumeration | Poprawna sesja, Argon2id i skrót tokenu, wspólny komunikat odmowy |
| T-AUTH-03/04 | test_csrf_origin_and_logout, test_rotation_and_expiry | Odmowa CSRF, revokacja, nowy token i wygaśnięcie |
| T-AUTH-05 | test_rbac_and_anonymous | 401 bez sesji, 403 user, 200 admin |
| T-AUTH-06 | test_brute_force_budget_and_forwarded_header | Limit konta niezależnie od przesłanego X-Forwarded-For |
| T-AUTH-07 | test_injection_and_form_limits | Odrzucenie nieprawidłowych danych i limit rozmiaru |
| T-AUTH-08 | test_https_host_and_security_headers | Brak HTTP i obcych Host, nagłówki bezpieczeństwa |
| T-AUTH-09 | Edge HTTPS smoke test CI | Rzeczywisty handshake TLS i odpowiedź formularza z weryfikacją certyfikatu |
| T-LOG-01 | test_success_hashes_cookie_and_telemetry, test_full_outbox_fails_closed | Minimalne zdarzenie, atomowy zapis, odmowa po zapełnieniu |
| T-AUTH-10 | Zmiana roli i hasła podczas weryfikacji | Wygaśnięcie sesji i odmowa zapisu na podstawie starego stanu |
| T-AUTH-11 | Granica okna, równoległe próby, stara baza | Brak przekroczenia limitu, zachowanie wcześniejszych rezerwacji |
| T-AUTH-12 | Powolny formularz i zajęte miejsca Argon2 | Przerwanie odczytu, 503 i odzyskanie dostępności |
| T-AUTH-13 | Chrome i klient HTTPS | Logowanie, role i wylogowanie przez TLS w odizolowanym środowisku |
| T-AUTH-14 | Powtórzony Origin, znaki spoza ASCII, znaczniki HTML | Odmowa lub bezpieczne kodowanie wartości |
| T-LOG-03 | Wymuszony błąd SQLite i niespójny kod zdarzenia | Wycofanie całej transakcji i odrzucenie uszkodzonej paczki |

## Etap 3 · tests/test_cloud.py i tests/cloud_https.py

| ID | Próba | Oczekiwany wynik |
|---|---|---|
| T-API-01/04 | Tokeny, schemat i granice paczki | Odmowa obcego źródła, akceptacja 64 KiB i 100 poprawnych rekordów, odmowa 1 bajtu ponad limit |
| T-API-02/03 | Restart, konflikt, współbieżność, ponowienie z innym ID | Jedna decyzja na żądanie i źródło, brak zapisu fragmentu |
| T-API-05 | Awaria dysku lub błędne potwierdzenie | Brak usunięcia niepotwierdzonych wpisów |
| T-API-06 | Stare i przyszłe dane, częstotliwość | 422, licznik odrzuceń i niezależne limity źródeł |
| T-LOG-01/02 | Logi proxy i auth w ASGI i przez TLS | Brak znaczników, zgodne kody i korelacja, pusty ponowny eksport |
| T-LOG-04 | Niepełny wiersz i błędna trasa | Brak przesunięcia pozycji poza poprawny rekord |
| T-MON-01 | Podgląd w oknie | Odmowa zwykłej roli i ukrycie po wygaśnięciu lub wylogowaniu |

## Etap 3.1 · AG-078–082

Sprawdzić dostępność po sukcesach i błędach z różnych źródeł, brak podszycia przez nagłówki, odrzucenia przed Edge, walidację, telemetrię resetu i brak danych jawnych. Oczekujemy rozróżnienia błędu i ograniczenia, izolacji starego lub uszkodzonego rekordu i zachowania wszystkiego bez wiarygodnego ACK. Po restarcie mają pozostać kwarantanna i liczniki. Równolegle zapisać 20 × 50 wpisów przy odczycie podsumowań i skontrolować każdy skrót odpowiedzi. Wykonać testy GUI i ACL Windows, TLS z Nginx Linux, kontrole statyczne, zależności, pełną regresję oraz reprodukcję PoC. [Macierz ustaleń](../security/audits/stage-03-hardening.md) i [wyniki](../evidence/stage-03-hardening/verification.md).

## Etap 4 · T-DET

| ID | Próba kontrolowana | Warunek zaliczenia |
|---|---|---|
| 01 | Tuż pod i na każdym z czterech progów | Brak przedwczesnego alertu. Poprawny kod, priorytet, czas i identyfikatory dowodów po osiągnięciu progu. |
| 02 | Nieuporządkowane dostawy i granice UTC | 299,999999 s w oknie, 300 s już poza nim. Godzina 06 nie jest nocą. |
| 03 | Wielu klientów, wiele kont i 429 | Osobne zakresy, wykluczenie HTTP, v1 oraz resetu. Blokada wliczona tylko do natężenia. |
| 04 | Równoległość, restart, migracja, duża seria | Brak ponownego naliczania. Po 300 s można zgłosić nowy incydent. |
| 05 | Błąd zapisu alertu, konflikt, kontrola danych | Wycofanie paczki, prawidłowe rozróżnienie 409 i 503, brak tekstu z wejścia w alertach. |
| 06 | GUI Windows i TLS Linux | Widok po autoryzacji, zamknięcie przy utracie roli lub sesji, potwierdzony eksport serii po HTTPS. |

## T-ML · etap 5

Weryfikować rozdzielenie okresów i cech, odtwarzalność, wyniki Edge oraz F05, duplikaty, kwarantannę, opóźnienie, zgodność z detekcją Cloud i koszt alarmów. Sprawdzić odmowę treningu na oznaczonych incydentach, zgodność protokołu i wykrycie zmiany wyników. [Kryteria i odtworzenie](../evidence/stage-05/verification.md).

## T-ML-API · AG-045, AG-049

Odtworzyć pokaz FastAPI na dwóch klientach. Sprawdzić domyślne wyłączenie, granice czasu i liczby danych, spóźnienia, niespójny zegar, powtórzenia, awarie modelu i konsoli, podmianę protokołu i brak odczytu HTTP. Cztery współbieżne dostawy mają zachować pojedynczy zapis i prawidłowe potwierdzenie. W CI porównać liczbę klientów po eksporcie HTTPS z widocznymi w oknach.

## T-UI-01–03 · AG-050–057

Sprawdzić rozdzielenie sesji, uprawnień, poprawność liczników i bezpieczne renderowanie. Wymagać zapisu operacji przed wydaniem HTML i JSON, także przy błędnym eksporcie. [Macierz niezależnej kontroli](../evidence/stage-06/review.md). Pokaz w przeglądarce obejmuje logowanie, filtrowanie, szerokość strony i zamknięcie sesji.

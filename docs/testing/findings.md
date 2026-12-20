# Usterki i korekty Edge — 12.12.2026

Oceny dotyczą lokalnego laboratorium. Potencjalny skutek zmiany konta jest większy w usłudze wielodostępnej.

| ID i ryzyko | Obserwacja oraz wpływ | Korekta i retest |
|---|---|---|
| E01 średnie | Zmiana roli nadawała uprawnienia starej sesji. Zmiana hasła w czasie sprawdzania pozwalała zatwierdzić nieaktualny wynik. | Wyzwalacz usuwa sesje, a transakcja sprawdza aktualny skrót i rolę. T-AUTH-10 PASS. |
| E02 średnie | Stałe przedziały dopuszczały skok liczby prób na granicy okresów. | Ruchome okno i atomowa rezerwacja, test starej bazy i konkurencji. T-AUTH-11 PASS. |
| E03 średnie | Ograniczenie bajtów nie ograniczało czasu czytania formularza. | Termin pięciu sekund oraz test zwolnienia miejsc weryfikacji. T-AUTH-12 PASS. |
| E04 średnie | Odczyt kolejki bez walidacji mógł przekazać niespójny wynik konsumentowi. | Kontrola formatu i zgodności pól, test wycofania zapisu. T-LOG-03 PASS. |
| E05 funkcjonalne | Test Chrome nie zakończył logowania przy no-referrer, mimo sukcesu klienta HTTP. | same-origin przy zachowaniu wymagania Origin, pełny retest Chrome PASS. |
| E06 średnie | Wspólny katalog Windows dziedziczył zbyt szeroki odczyt klucza. | Usunięto testową parę z tej sesji. Opcja --lab i kontrola ACL. Windows CI PASS, konfiguracja docelowego PC BLOCKED. |
| E07 niskie | Kilka instalacji OpenSSL powodowało błąd PowerShell. | Wybór pierwszego programu z PATH. Windows CI PASS. |
| E08 niskie | Niejednoznaczny Origin i normalizacja znaków spoza ASCII były dopuszczane przed walidacją. | Wymagany jeden Origin, sprawdzenie ASCII przed zmianą wielkości liter. T-AUTH-14 PASS. |
| E09 niskie | Próba Windows wypisywała HTML formularza z jednorazowego środowiska CI, w tym losową wartość CSRF bez ciasteczka. | Wyjście curl przekierowano do NUL. Kontrola logów Windows w 48948850826 PASS. |
| E10 test | W 48948850826 odczyt adresu tuż po kliknięciu Wyloguj nie potwierdził przekierowania. | Test oczekuje do 10 s na adres i formularz, po czym sprawdza ponownie stronę chronioną. Retest na develop w 48949212296 PASS. |
| E11 środowisko | Lokalny filtr HTTPS przedstawia inny certyfikat niż Edge. Przyjęcie go bez weryfikacji grozi przesłaniem formularza do niepotwierdzonego odbiorcy. | Odmowa połączenia przed wysłaniem danych. Retest z laboratoryjnym urzędem certyfikacji również BLOCKED. Wymagany test z potwierdzonym certyfikatem w zatwierdzonym laboratorium. |

## Etap 3 · 13.12.2026

| ID | Obserwacja | Korekta i retest |
|---|---|---|
| C01 średnie | Dwa event_id dla request_id jednego źródła mogły zawyżać liczbę prób. Pierwszy test zwrócił 204. | Unikalny indeks (request_id, source_id). Test regresji zwraca 409, drugi strumień dozwolony. PASS. |
| E11 środowisko | Windows Work 9443 przerwał weryfikację przed HTTP. Nie badano ponownie wystawcy. | TLS przez Nginx i eksport do Cloud PASS na Linuxie. Lokalnie BLOCKED. |

## Etap 3.1 · 15.12.2026

[Rejestr H01–H40 z dowodami, decyzjami i testami](../security/audits/stage-03-hardening.md) stanowi szczegółową część tego dziennika. H16 i H19 wykryto w reteście 99feb85. Na tej wersji obie nowe regresje zgłosiły błąd. W 99e7082 poprawiono dopasowanie rezerwacji i izolację błędnego tekstu. Obie regresje PASS. Historyczne E11 pozostaje ograniczeniem Windows Work. Dalsze prace infrastrukturalne przypisano do AG-083–085, metodyczne do etapu 5.

## Etap 4 · AG-040

**D4-01 · średnie · naprawione.** Symulowany błąd ograniczenia SQLite w tabeli alertów zwrócił 409. Eksporter mógł wtedy potraktować poprawne źródło jak konflikt i przenieść wpis do kwarantanny. W `Ledger.save` rozróżniono konflikt ID zdarzenia lub żądania od awarii zapisu. Test `test_no_ack_when_alert_storage_fails_and_no_log_text` wymaga 503, braku potwierdzenia, wycofania danych i jednokrotnego alarmu po ponowieniu. [Dowody](../evidence/stage-04/verification.md).

## ML-01 · 15.12.2026 · otwarte ograniczenie detekcji

Krótkie serie są trudne do odróżnienia od pomyłek. Reguły po kalibracji wykryły 3 ze 188 takich okien, las 0. Nie zmieniono progów po teście. Kolejny eksperyment wymaga osobnego zbioru. ML-02 · fałszywe alarmy przy współdzielonym adresie. Sprawdzić ponownie przed integracją. [Szczegóły](../machine-learning/ml-evaluation.md).

## D5-01 · 17.12.2026 · niski · zamknięte

W testach nowego obserwatora zamknięcie wyjścia konsoli powodowało BrokenPipeError i propagację wyjątku przy zamknięciu FastAPI. Publikacja agregatu działa teraz poza pętlą HTTP. Problemy z wyjściem oznaczamy lokalnie jako `output=unavailable`. Retest `test_console_failure_keeps_observer_running` i pełna regresja PASS.

## D6-01 i D6-02 · 20.12.2026

D6-01 · niskie · zamknięte. Błędne pola formularza raportu powodowały odpowiedź 400 bez audytu. Odtworzono nieudanym testem oczekującym jednego wpisu, zaobserwowano zero. Dodano obsługę InvalidForm w procedurze eksportu. Retest potwierdził wpis o odmowie.

D6-02 · funkcjonalne · zamknięte. W przeglądzie kodu stwierdzono możliwość wyświetlenia numeru strony wyższego niż liczba dostępnych stron. Po sprawdzeniu liczby wyników zwracamy 400. Test `test_invalid_page_and_malformed_export_audit` PASS. Dla tej drugiej obserwacji nie zapisano osobnego testu sprzed poprawki.

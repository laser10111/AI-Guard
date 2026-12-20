# AI Guard · przekazanie etapu 6 do niezależnego audytu

20.12.2026 · AG-050–057 · [kod porównywany z etapem 5](https://github.com/laser10111/AI-Guard/compare/852bfa62cab6c493cc12fdc4a010c5e99e9331e1...d8c0a4f182048f08e172cc13fe4cc5bebe56dc81) · [testy i środowisko](verification.md).

## Zadanie dla recenzenta

Samodzielnie oceń wdrożony panel Cloud i jego wpływ na Edge. Rozpocznij od kodu oraz testów. Dopiero po zapisaniu własnych wniosków porównaj je z [przeglądem autora zmian](../../security/audits/stage-06.md). Nie przypisuj ryzyka na podstawie samego braku funkcji produkcyjnej. Uwzględnij MVP, jeden lokalny proces, syntetyczny ruch i rozdzielenie baz. Oceniaj tylko własną izolowaną kopię. Nie wykonuj prób przeciwko usługom publicznym. Nie zmieniaj zabezpieczeń ani zaufania TLS.

| Obszar | Pytanie do rozstrzygnięcia | Kod lub dowód |
|---|---|---|
| TB06 i RBAC | Czy anonimowy klient, zwykła rola, sesja Edge, wylogowanie lub utrata roli mogą pozostawić dostęp do HTML albo JSON? | cloud/panel.py, edge/main.py, edge/store.py |
| Stan sesji | Czy tożsamość rozdzielono w bazie, ciasteczkach i adresie hosta? Czy są sprawdzane Origin i odrębne tokeny operacji? | tests/test_panel.py, tests/panel_https.py |
| Zapisana treść | Czy wpis w bazie może stać się HTML, sterować nagłówkami albo wnieść dane prywatne do raportu? | cloud/overview.py, cloud/templates/, tests/test_panel.py |
| Dostęp do obiektów | Czy nieznane parametry, powtórzenia i stronicowanie mogą rozszerzyć odczyt? Czy istnieje ścieżka dostępu po identyfikatorze? | parse_filters, Reader.snapshot, create_panel |
| Integralność | Czy ograniczenie Edge liczy się osobno od błędów? Czy log proxy dubluje próbę? Które znaczniki czasu sterują zakresem? | events.json, expected.json, cloud/detection.py |
| Dostępność | Jakie są skutki limitu 120 żądań na minutę, niedostępności bazy, dużego okna i awarii dziennika? | cloud/panel.py, cloud/overview.py, storage.py |
| ML | Czy obserwacja pokazuje właściwe okno, a dane historyczne są wyraźnie oddzielone? Jakie sygnały pomija agregat? | cloud/shadow.py, cloud/templates/panel.html, docs/machine-learning/ |
| Regresja | Czy wspólny mechanizm uwierzytelniania zmienił ochronę Edge? Czy ustawienia środowiska CI odpowiadają opisowi? | git diff edge/main.py, tests/edge_browser.py, scripts/test-monitoring.sh |

## Dane kontrolne

[events.json](events.json) to uporządkowana lista 152 fikcyjnych rekordów F05, bez haseł i tokenów. Nie wysyłaj jej jako jednej paczki do kolektora. To dane do odtworzenia offline ze stałym zegarem. Zawierają dwa źródła i przekraczają rozmiar pojedynczej paczki. Test sprawdza tożsamość pliku z generatorem. `scripts/panel_fixture.py` przekazuje dane przez walidator do tymczasowego Ledger z czasem odbioru o sekundę późniejszym od czasu zdarzenia.

Przedział obejmuje 24 godziny od 19.12.2026 17:00 UTC włącznie do 20.12.2026 17:00 UTC wyłącznie. [expected.json](expected.json) opisuje 122 sukcesy, 19 błędów, 10 ograniczeń i 3 alerty. Pojedynczy rekord HTTP 429 jest skorelowany z decyzją Edge. Suma logowań to 151, liczba stron 19. Ostatnia godzina zawiera pięć odmów. Test nie odtwarza rzeczywistej historii uwierzytelniania.

## Format zwrotu

Dla każdego ustalenia podaj ID, źródło oceny, wersję, plik i linie, warunki wstępne, obserwację, wpływ, uzasadniony poziom ryzyka, bezpieczny test regresyjny i możliwie małą korektę. Rozróżnij potwierdzone zachowanie, hipotezę i kontrolę niewykonaną. Zaznacz duplikaty. Zakończ listą problemów blokujących oraz ryzyk akceptowalnych w laboratorium. Brak wyniku uruchomienia oznacz NOT RUN lub BLOCKED.

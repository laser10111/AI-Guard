# Model zagrożeń STRIDE — AG-011

Analizujemy projekt pokazany w [przepływach danych](../architecture/data-flow.md). Chronimy konta, sesje, wiarygodność historii logowań i dostępność kolektora. Właścicielem ryzyka jest autor projektu. Poniższe zabezpieczenia czekają na implementację w odpowiednich etapach.

| Kategoria | Przykład i granica | Kontrola | Test odbiorowy |
|---|---|---|---|
| Podszycie | Obce źródło deklaruje nazwę aplikacji Edge w F05 | Powiązanie tokenu ze źródłem po stronie kolektora | T-API-01 |
| Modyfikacja | Ponowiona paczka zmienia liczbę błędnych logowań w F06 | Transakcja, unikalny identyfikator zdarzenia i walidacja całej paczki | T-API-02/03 |
| Wyparcie się działania | Administrator kwestionuje odczyt danych w F09 | Identyfikator operacji, czas serwera i audyt dostępu | T-UI-03 |
| Ujawnienie | Log proxy zapisuje ciasteczko sesji w F04 | Lista dozwolonych pól i odrzucanie parametrów URL | T-LOG-01/02 |
| Odmowa usługi | Zbyt duża paczka zajmuje pamięć kolektora w F05 | Limit przed parsowaniem i ograniczona kolejka | T-API-04 |
| Podniesienie uprawnień | Konto Edge uzyskuje dostęp do panelu Cloud w F10 | Osobne konta i sprawdzanie roli przy każdym odczycie | T-UI-01/02 |

Scenariusz do demonstracji po integracji: seria syntetycznych nieudanych logowań trafia z Edge do Cloud. Administrator sprawdza powiązane wpisy proxy po request_id i potwierdza jeden alert. Ponowienie paczki nie zwiększa liczby prób. Dowodem będzie liczba zdarzeń i alertów przed ponowieniem oraz po nim.


## Etap 2 — rozszerzenie modelu Edge
| Kategoria | Zagrożenie | Kontrola kodu / dalsza weryfikacja |
|---|---|---|
| S | Zgadywanie haseł lub kradzież sesji | Argon2id, limity, losowy token, TLS, HttpOnly |
| T | SQLi, CSRF, nieprawidłowy formularz | Parametry SQL, Origin, token CSRF, limit i walidacja |
| R | Brak dowodu wyniku logowania | Minimalny trwały outbox, UUID i UTC; audyt integralności przy eksporcie |
| I | Dane kont i sesji w repozytorium, enumeracja | Hash, wspólny komunikat, lokalne pliki i higiena Git |
| D | Koszt Argon2, wielkie formularze, pełna kolejka | Ograniczenie równoległości i prób, limit 4096 B, 503 |
| E | Użytkownik Edge wchodzi do admin | Sprawdzenie roli na serwerze i sesji; konto Cloud pozostaje odrębne |
Kontrole implementacyjne wymagają wyników CI. Ochrona proxy i Cloud pozostaje planowana.

# Mechanizmy bezpieczeństwa — etap 2 (Edge)

| Kontrola | Implementacja | Test / ograniczenie |
|---|---|---|
| TLS | Uvicorn, pętla zwrotna 127.0.0.1, certyfikat obowiązkowy, proxy_headers=False | ASGI wymaga HTTPS; smoke test TLS w CI; Nginx w etapie 3 |
| SQLi | Parametry zapytań SQLite i ograniczony format loginu | test_injection_and_form_limits |
| CSRF | Ścisły Origin + losowy token w formularzu i ciasteczku logowania; wylogowanie z tokenem wyprowadzonym z sesji | test_csrf_origin_and_logout |
| XSS | Automatyczne escape Jinja2, CSP bez skryptów, brak odbijania wejścia | test_injection_and_form_limits, test_https_host_and_security_headers |
| RBAC i sesja | Sesje po stronie serwera, rotacja, wygasanie i usuwanie | test_rbac_and_anonymous, test_rotation_and_expiry |
| Brute force | Atomowy licznik SQLite, 5 prób na konto, 10 na peer, 60 globalnie na 5 min; maks. 2 weryfikacje jednocześnie | test_brute_force_budget_and_forwarded_header |
| Ograniczenia wejścia | Formularz URL-encoded max 4096 B, jawna lista pól, odrzucanie duplikatów | test_injection_and_form_limits |
| Sekrety i logi | Brak haseł w kodzie; runtime/, certs/ i klucze ignorowane | kontrola higieny repozytorium |
| Pełna kolejka | Brak cichej utraty zdarzeń, odmowa nowego logowania 503 | test_full_outbox_fails_closed |

Limity obejmują prawidłowo sformowane próby logowania (także sukcesy), są
ruchome i mogą umożliwić czasowe blokowanie
konta; to kompromis lab. Nie ufamy nagłówkom forwarded. Przed wprowadzeniem proxy
w etapie 3 trzeba zaprojektować zaufaną identyfikację peer, limity na proxy oraz
przeprowadzić audyt konfiguracji. Współbieżność Uvicorn jest ograniczona do 20.

HTTPS jest bezpośrednio terminowany w procesie w etapie 2; CI sprawdza formularz w Chrome i role przez HTTPS. Serwer nie obsługuje zwykłego HTTP.
Nie wyłączaj ochrony hosta ani weryfikacji certyfikatów. Security Gate dotyczy
zakresu wykonanych testów, nie bezpieczeństwa produkcyjnego.

## Wzmocnienia po audycie AG-025

- Blokada zapisu SQLite obejmuje odczyt liczników i rezerwację próby. Limit obejmuje ostatnie 300 sekund. Przy aktualizacji starsze liczniki liczą się jeszcze do 300 sekund po końcu ich przedziału.
- Maksymalnie dwa wywołania weryfikacji naraz ograniczają koszt pamięci Argon2 do około 128 MiB plus narzut. Kolejne żądanie dostaje 503. Odczyt formularza ma limit pięciu sekund.
- Polityka `same-origin` zachowuje Origin formularza wysłanego z własnej strony. Aplikacja sprawdza pojedynczy Origin, token i ciasteczko. Zewnętrzny adres nie otrzymuje odsyłacza.
- Ciasteczko sesji jest poświadczeniem. Jego przejęcie nadal pozwoli używać sesji do wygaśnięcia lub unieważnienia. TLS chroni transport, HttpOnly ogranicza odczyt przez skrypty, Secure ogranicza wysyłanie do HTTPS, a SameSite ogranicza żądania między witrynami.

## AG-026–034 · Cloud

- POST /v1/events przyjmuje wyłącznie HTTPS, jeden nagłówek Bearer i application/json bez kodowania treści. Brak tras odczytu i dokumentacji API.
- Weryfikacja tokenów o długości 256 bitów z porównaniem stałoczasowym. Token wiąże paczkę z konkretnym źródłem.
- Maksymalnie 120 żądań w ruchomej minucie na rozpoznane źródło, jeden proces, limit współbieżności Uvicorn 20, odczyt ciała do 5 s. 64 KiB na paczkę, do 100 wpisów po 2 KiB.
- UTC w oknie od 24 godzin przed odbiorem do 60 sekund po nim. Licznik odrzuconych paczek poza oknem w pamięci kolektora.
- Parametry SQL, transakcja SQLite, unikalność per źródło dla ID zdarzenia i żądania. Konflikt zmienionego wpisu wycofuje całą paczkę. Potwierdzenie po zatwierdzeniu.
- Podgląd w oknie sprawdza /admin oraz aktywną rolę w bazie przed odczytem i co dwie sekundy. Każdy, kto obsługuje pokaz, może wybrać fikcyjne konto administratora.

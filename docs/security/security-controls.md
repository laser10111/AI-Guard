# Mechanizmy bezpieczeństwa — etap 2 (Edge)

| Kontrola | Implementacja | Test / ograniczenie |
|---|---|---|
| TLS | Uvicorn, pętla zwrotna 127.0.0.1, certyfikat obowiązkowy, proxy_headers=False | ASGI wymaga HTTPS; smoke test TLS w CI; Nginx w etapie 3 |
| SQLi | Parametry zapytań SQLite i ograniczony format loginu | test_injection_and_form_limits |
| CSRF | Ścisły Origin + losowy token w formularzu i ciasteczku logowania; wylogowanie z tokenem wyprowadzonym z sesji | test_csrf_origin_and_logout |
| XSS | Automatyczne escape Jinja2, CSP bez skryptów, brak odbijania wejścia | test_injection_and_form_limits, test_https_host_and_security_headers |
| RBAC i sesja | Sesje po stronie serwera, rotacja, wygasanie i usuwanie | test_rbac_and_anonymous, test_rotation_and_expiry |
| Brute force | Atomowy licznik SQLite, 5 na parę konto–adres, 10 na adres, 60 globalnie na 5 min, maks. 2 weryfikacje jednocześnie | test_brute_force_budget_and_forwarded_header |
| Ograniczenia wejścia | Formularz URL-encoded max 4096 B, jawna lista pól, odrzucanie duplikatów | test_injection_and_form_limits |
| Sekrety i logi | Brak haseł w kodzie; runtime/, certs/ i klucze ignorowane | kontrola higieny repozytorium |
| Pełna kolejka | Brak cichej utraty zdarzeń, odmowa nowego logowania 503 | test_full_outbox_fails_closed |

W v0.2.1 aktywne rezerwacje i niepowodzenia zajmują limit przez maksymalnie 300 s
przy prawidłowym zegarze. Sukces zwraca swoją rezerwację. Poprzednich błędów nie kasuje.
Żądania z tego samego adresu nadal dzielą budżet. Uvicorn ma limit współbieżności 20.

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
- UTC w oknie od 24 godzin przed odbiorem do 60 sekund po nim. Licznik odrzuconych paczek poza oknem w SQLite kolektora.
- Parametry SQL, transakcja SQLite, unikalność per źródło dla ID zdarzenia i żądania. Konflikt zmienionego wpisu wycofuje całą paczkę. Potwierdzenie po zatwierdzeniu.
- Podgląd w oknie sprawdza /admin oraz aktywną rolę w bazie przed odczytem i co dwie sekundy. Każdy, kto obsługuje pokaz, może wybrać fikcyjne konto administratora.

## AG-078–081 · v0.2.1

Nginx na loopback akceptuje dla WWW wyłącznie `localhost:8444` albo `127.0.0.1:8444`. Origin formularza musi dokładnie odpowiadać HTTPS i Host. Brama kontroluje formularze logowania i wylogowania łącznie (12/min, burst 10), ruch WWW (20/s, burst 30) i kolektor (10/s, burst 24). Limit równoległych połączeń wynosi 8 na adres w obrębie wspólnej strefy. Limity ruchu obejmują także poprawne żądania. Timeouty nagłówka i ciała w Nginx wynoszą 5 s. Limit ciała formularza wynosi 4 KiB.

Brama i klient eksportu wymagają co najmniej TLS 1.2. Uvicorn korzysta z domyślnych ustawień kontekstu Pythona 3.13, osobnych certyfikatów i wymaga klienta bramy w trybie integracji. Nie publikować portów. SQLite ma timeout 5 s i synchronous FULL. Na Linux wymagane są prywatne katalogi i pliki od chwili utworzenia. CLI Cloud na Windows sprawdza właściciela, listy dostępu i punkty ponownej analizy. To nie chroni przed procesem tego samego użytkownika.

[Obsługa błędów i ograniczenia archiwum](logging.md#monitorowanie-v021) · [rejestr](audits/stage-03-hardening.md).

## AG-035–040 · detekcja

Reguły pracują na zweryfikowanych decyzjach v2. Alert nie blokuje konta. Identyczny wpis jest pomijany. Konflikt tożsamości daje 409, a błąd SQLite przy generowaniu alertu 503 bez potwierdzenia. W obu przypadkach nowa paczka podlega wycofaniu. Identyfikatory są wiązane jako parametry SQL. Interfejs wybiera opis z zamkniętego słownika oraz formatuje czas. Podgląd wymaga roli administratora i ponownej kontroli przy odświeżaniu co 2 s. W trybie demonstracyjnym operator może wybrać fikcyjne konto administratora.

## AG-045 · tryb obserwacyjny

Opcja lokalna, brak wejścia konfiguracyjnego przez sieć. Model korzysta tylko z zatwierdzonych zdarzeń w bazie przez połączenie SQLite `mode=ro` z limitem oczekiwania 250 ms. Czas odbioru pochodzi z kolektora. Model nie zmienia uprawnień, sesji ani alertów. Brak danych identyfikujących w komunikatach diagnostycznych. Jeden cykl obliczeń na zamknięte okno i limity wejścia ograniczają obciążenie. [Audyt](audits/stage-05.md).

## Panel · AG-050–057

HTTPS, kontrola hosta i roli, osobna sesja, odrębne dowody CSRF dla eksportu i wylogowania. Odpowiedzi panelu bez przechowywania w pamięci podręcznej. Brak skryptów w aplikacji, style z własnego hosta, automatyczne kodowanie HTML. Okresy i filtry z listy dozwolonych wartości, po 8 wyników na stronę, odrzucenie przekroczenia 5000 zdarzeń lub 5000 alertów. Jeden proces obsługuje maksymalnie 12 współbieżnych połączeń według konfiguracji Uvicorn. Limit panelu wynosi 120 żądań w ruchomej minucie z wyjątkiem wylogowania.

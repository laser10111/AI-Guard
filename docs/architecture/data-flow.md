# Przepływy danych i kontrakt zdarzeń

W etapie 3 sprawdzono F01–F06. Etap 4 wdraża część regułową F07–F08. Etap 5 dodaje opcjonalną ocenę ML do F07. Etap 6 udostępnia F09–F10 w osobnym panelu na loopback.

```mermaid
flowchart TD
  USER["Użytkownik"] -->|"F01: dane logowania przez TLS"| AUTH["Edge: weryfikacja"]
  AUTH -->|"F02: konta i sesje"| ACC["Baza Edge"]
  AUTH -->|"F03: zdarzenie bez hasła"| OUT["Kolejka Edge"]
  PROXY["Proxy Edge"] -->|"F04: minimalny log HTTP"| OUT
  OUT -->|"F05: HTTPS i token źródła"| COL["Kolektor Cloud"]
  COL -->|"F06: zwalidowany zapis"| EVENTS["Baza zdarzeń"]
  EVENTS -->|"F07: okna ruchome"| ANALYSIS["Reguły"]
  EVENTS -->|"F07: zamknięte okna"| IF["Isolation Forest"]
  IF -->|"Agregat bez identyfikatorów"| LOCAL["Lokalna konsola Cloud"]
  ANALYSIS -->|"F08: alert i uzasadnienie"| ALERTS["Baza alertów"]
  EVENTS -->|"F09: autoryzowany odczyt"| PANEL["Panel"]
  ALERTS -->|"F09: autoryzowany odczyt"| PANEL
  PANEL -->|"Dziennik operacji"| AUDIT["Baza panelu"]
  ADMIN["Administrator"] -->|"F10: sesja admina przez TLS"| PANEL
```

| Przepływ | Dane | Kontrola projektowana | Dowód przyszłego testu |
|---|---|---|---|
| F01 | Login i hasło, żeton CSRF | TLS, limit prób, brak hasła w logach | T-AUTH-01, T-AUTH-03 |
| F02 | Hashe haseł, skróty sesji, role | Argon2id, parametry SQL, uprawnienia pliku | T-AUTH-02, T-AUTH-04 |
| F03 | Wynik logowania, pseudonim, czas UTC | Jawna lista pól, brak tokenów i treści żądania | T-LOG-01 |
| F04 | Metoda, znormalizowana trasa, status, czas, request_id | JSON, bez query string, Cookie i Authorization | T-LOG-01, T-LOG-02 |
| F05 | Paczka zdarzeń, tożsamość usługi | TLS z weryfikacją CA, osobny token na źródło, limit rozmiaru | T-API-01..04 |
| F06 | Zdarzenie z server-side `received_at` | Unikalność `(source_id,event_id)`, transakcja, odrzucenie nieznanych pól | T-API-02..03 |
| F07 | Liczniki z okien 5 minut | Brak haseł, stała definicja cech, oddzielenie danych oceny | T-ML-01..03 |
| F08 | Identyfikator alertu, reguła, priorytet, wersja reguł | Dane wejściowe traktowane jako niezaufany tekst | T-DET-01, T-UI-01 |
| F09–10 | Filtrowane zdarzenia/alerty i sesja administratora | RBAC po stronie serwera, kodowanie HTML, CSRF, limity zapytań | T-UI-01..03 |

## Minimalny kontrakt F05 (wersja 1)

| Pole | Typ / ograniczenie | Pochodzenie |
|---|---|---|
| `schema_version` | Stałe `1` | Schemat, nie dowolny obiekt |
| `event_id` | UUID, walidowany format | Źródło; stały podczas ponowienia |
| `source_id` | Do 64 znaków z listy zarejestrowanych źródeł | Musi odpowiadać tokenowi, nie samemu payloadowi |
| `source_type` | `edge_auth` albo `edge_proxy` | Rejestr kolektora |
| `occurred_at` | ISO 8601 UTC | Źródło; zakres względem zegara kolektora |
| `event_type` | Lista dozwolonych typów | Np. `login_success`, `login_failure`, `http_request` |
| `subject_id` | Pseudonim syntetycznego konta lub null | Nigdy hasło ani pełne dane osobowe |
| `request_id` | Do 64 znaków, bez znaków sterujących | Korelacja auth/proxy; nie identyfikator sesji |
| `attributes` | Zamknięty schemat zależny od typu | Np. status HTTP, kod wyniku; bez dowolnego tekstu |

Limity początkowe: 100 zdarzeń na paczkę, 64 KiB żądania, 2 KiB zdarzenia;
walidacja ma następować przed kosztownym przetwarzaniem. Odpowiedź potwierdza trwały
zapis paczki; błąd walidacji nie powoduje częściowego zapisu. Ponowienie tej samej
paczki jest idempotentne: zapisane identyfikatory nie tworzą kolejnych rekordów.

Zegar źródła: dopuszczalne do 60 s w przyszłości i 24 h opóźnienia; starsze zdarzenia
trafiają do kontrolowanego odrzucenia z licznikiem. `received_at` zawsze ustala Cloud.
Kolejka ma limit 10 000 zdarzeń; przepełnienie jest widocznym błędem telemetrycznym.
Po 24 h zdarzenie nie jest automatycznie odtwarzane jako nowe. Wartości obowiązują dla każdej kolejki oddzielnie. Przeterminowana paczka pozostaje u nadawcy.

## Unikanie podwójnego liczenia

Metryki logowania powstają wyłącznie z `edge_auth`. HTTP 401 z proxy nie jest drugim
nieudanym logowaniem tej samej próby. Proxy służy analizie ruchu i korelacji po request_id.
PoC od razu generuje zagregowane okna; jeszcze nie wykonuje agregacji surowych zdarzeń.


## Przyrost etapu 2
F01–F03: implementacja Edge, lokalna terminacja TLS, hashe i sesje w SQLite,
minimalny outbox zgodny z planowanym kontraktem. F04–F10 i deduplikacja odbiorcy
są planowane. Odrzucone żądania przed weryfikacją poświadczeń nie wchodzą do
kolejki; szczegóły w dokumentacji logging.md.

## Przepływ w wersji 0.1.0

Przeglądarka pobiera formularz i token CSRF. Po POST aplikacja sprawdza pochodzenie,
rozmiar, unikalność pól i token. SQLite rezerwuje próbę w ruchomym oknie 300 s.
Po sprawdzeniu Argon2id osobna transakcja potwierdza aktualność konta, zapisuje wynik
i przy sukcesie zastępuje poprzednią sesję. Błąd zapisu sesji wycofuje również zdarzenie.
Store.events sprawdza spójność kodu, UUID, UTC i rozmiar danych F05 przed wydaniem
paczki. Odbiorca będzie odpowiedzialny za autoryzację źródła i kontrolę świeżości.

## Wersja 0.2.0 · F04–F06

Nginx :8444 przekazuje żądanie do Edge :8443 po TLS. Odpowiedź dostarcza X-Request-ID.
Nginx zapisuje minimalne wiersze JSON. Eksporter wczytuje do 100 pełnych wierszy
i w jednej transakcji przesuwa pozycję pliku z zapisem do kolejki proxy. Oddzielnie
odczytuje kolejkę auth. Wysyła po jednej tablicy JSON na źródło do POST /v1/events
na :9443. HTTP 204 z X-Batch-SHA256 oznacza potwierdzenie dokładnie tych bajtów.
Przy błędzie transportu następuje jedno ponowienie. Brak potwierdzenia pozostawia dane.
Konflikt 409 lub przeterminowanie 422 wymagają analizy przed ponownym eksportem.
Każdy identyfikator jest kanonicznym UUID. Proxy używa request_id również jako event_id.
Czas to ISO 8601 z przesunięciem +00:00. received_at wyznacza wyłącznie kolektor.

## Wersja 0.2.1 · bieżący kontrakt F05

Źródło `edge-auth-local` tworzy v2. Wcześniejsze logowania v1 mogą nadal opuścić starą kolejkę. Źródło `edge-proxy-local` pozostaje v1. Każda paczka ma jedno źródło zgodne z tokenem. Pola i kody są zamknięte w `telemetry.py`.

| Typ | result_code lub pola | Tożsamość w zdarzeniu |
|---|---|---|
| login_success / login_failure / login_throttled | success / invalid_credentials / limited | subject_id, attributes.peer_id |
| backup_code_issued / backup_code_denied | issued / denied | subject_id, przy braku sesji pseudonim techniczny |
| password_reset_success / password_reset_failure / password_reset_throttled | changed / invalid / limited | subject_id |
| http_request | method, route, status | subject_id pusty, request_id z Edge lub z Nginx przy braku ID odpowiedzi |

Konto ma losowy UUID. Edge wyprowadza pseudonimy nieznanej nazwy i klienta z HMAC-SHA256 z różnymi prefiksami, formatując wynik jako UUID. Klucz należy do bazy Edge. Po zmianie bazy nie zakładamy ciągłości. Przechwycenie bazy oznacza dostęp także do tego klucza. Łączenie HTTP z decyzją odbywa się po request_id. Brak pary nie uzasadnia przypisania próby do użytkownika.

Eksporter wysyła do Nginx :9443. Dalej brama weryfikuje kolektor na :9445 i sama przedstawia certyfikat. Kolektor akceptuje atomowo pełną paczkę. Eksporter może podzielić odrzuconą paczkę bez zmiany pojedynczych zdarzeń. [Ponowienia i kwarantanna](../security/logging.md#monitorowanie-v021).

## Etap 4 · F07 i F08

F07 bierze wyłącznie nowo zapisane logowania F05 v2 ze źródła edge-auth-local. Wiersz pomocniczy zawiera ID zdarzenia, pseudonimy klienta i celu, znacznik UTC oraz rodzaj decyzji. Zdarzenia HTTP pozostają dowodem przebiegu żądania, a nie kolejnym logowaniem. Reset, brak dostępu do wydania kodu i v1 bez wiarygodnego identyfikatora klienta nie trafiają do tych liczników.

Okno ruchome to (t − 300 s, t]. Czas t pochodzi ze zdarzenia, nie z zegara odbioru. Każda nowa decyzja może też domknąć serię kończącą się na już odebranej decyzji. Kolektor przegląda sąsiadujące czasy tylko dla klientów z paczki. Współbieżne zapisy są serializowane w SQLite.

F08 tworzy UUID, wersję metody `rules-1`, kod reguły, priorytet 1–3, pseudonim klienta, opcjonalny pseudonim konta, pierwszy i ostatni czas dowodu, czas odebrania paczki wyzwalającej oraz listę 3–10 identyfikatorów źródłowych. Kod reguły i jej wersja określają uzasadnienie. Priorytet jest kolejnością przeglądu, nie prawdopodobieństwem. Zapisane czasy i dowody są migawką chwili wykrycia. Nie przeliczamy historii sprzed wdrożenia.

[Reguły, przykłady i ograniczenia](../security/audits/stage-04.md). Ruchome alerty operacyjne nie zastępują niepokrywających się okien oceny AG-082. Przed porównaniem metod w etapie 5 obie trzeba ocenić na tych samych oknach i danych dostępnych do chwili decyzji.

## Etap 5 · obserwacja F07

Złączenie `login_signals` z `events` po identyfikatorze i źródle umożliwia sprawdzenie czasu odbioru. Obserwator korzysta z widocznych decyzji jednego pseudonimu w zakończonym oknie UTC. Na wejściu modelu pozostają wyłącznie liczniki i czas. F08 obejmuje wyłącznie reguły. [Szczegóły](../machine-learning/shadow.md).

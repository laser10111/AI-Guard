# Wykaz komponentów

W wersji 0.1.0 wdrożono C02 i C03 w laboratorium, C09 działa jako osobny eksperyment, a C11 obejmuje testy i CI. Tabela opisuje rozmieszczenie docelowe. Obecnie C02 nasłuchuje na 127.0.0.1:8443.

| ID | Komponent / technologia | Odpowiedzialność i dane | Strefa / dostęp | Etap |
|---|---|---|---|---|
| C01 | Proxy Edge / Nginx | TLS, limity, minimalny log HTTP bez treści żądań | Edge; docelowo `127.0.0.1:8443` | 2–3, utwardzenie 7 |
| C02 | Edge / FastAPI, Jinja2 | Logowanie, role, sesje, zdarzenia uwierzytelniania | Prywatna sieć Edge; bez portu hosta | 2 |
| C03 | SQLite Edge | Hashe Argon2id, skróty tokenów sesji, role, kolejka zdarzeń | Tylko proces Edge; osobny wolumen testowy | 2 |
| C04 | Eksporter / Python | Odczyt oczyszczonych zdarzeń i logów proxy, ograniczone ponowienia | Edge; wyjście wyłącznie do kolektora | 3 |
| C05 | Proxy Cloud / Nginx | TLS, rozdzielenie tras kolektora i panelu | Cloud; docelowo `127.0.0.1:9443` | 3, 7 |
| C06 | Cloud / FastAPI | Walidacja, autoryzacja źródeł, deduplikacja, panel admina | Prywatna sieć Cloud | 3, 6 |
| C07 | SQLite Cloud | Zdarzenia, konta administratorów, alerty i audyt | Tylko proces Cloud; niezależny wolumen | 3 |
| C08 | Reguły / Python | Liczba nieudanych logowań, godzina i częstość | Cloud; okna czasowe, bez automatycznych blokad | 4 |
| C09 | Isolation Forest / scikit-learn | Ocena tych samych okien, porównanie metryk | Opcjonalna analiza zamkniętych okien w Cloud | 1, 5 |
| C10 | Panel / FastAPI, Jinja2, CSS, SVG | Zdarzenia, alerty, ML i raport dla admina | Osobny serwer TLS na loopback, zasoby lokalne | 6 |
| C11 | Docker Compose, Pytest, CI | Odtwarzanie labu i kontrole zmian | Osobny projekt testowy, bez socketu Docker w kontenerach | 1: testy PoC; 7: infrastruktura |

Porty to projekt, nie aktualnie uruchomione usługi. Bezpieczeństwo etapów 2–3 obejmuje
podstawowe TLS, IAM i izolację; etap 7 je automatyzuje i wzmacnia, a nie odkłada je na koniec.

## Dlaczego taki stos

Python jest wspólny dla API, analityki i testów; SQLite upraszcza uruchomienie na jednym
komputerze. Isolation Forest jest niewielkim modelem działającym na CPU. Kontenery
umożliwią oddzielenie stref bez płatnej chmury. Wersje kolejnych zależności zostaną
sprawdzone przy implementacji, nie są deklarowane jako zainstalowane.


## Aktualizacja etapu 2
C02 i C03: kod aplikacji, kont, sesji, ról, limitów i outbox znajduje się w edge/.
Bezpośredni Uvicorn TLS na 127.0.0.1:8443 zastępuje planowane proxy C01 wyłącznie
w tym etapie. C01, C04–C08 i C10 pozostają planowane; C09 pozostaje offline PoC.
Wyniki wykonania i audytu są raportowane osobno.

## Wdrożenie etapu 3.1

C01 to infrastructure/monitoring.conf w teście Linux oraz bramka DemoGateway w oknie.
C04 to edge/export.py i edge/proxy.py. C06 i C07 działają w cloud/main.py.
W laboratorium jeden Nginx realizuje C01 oraz część C05 odpowiedzialną za odbiór.
Port 9443 prowadzi do kolektora na 9445. Obie usługi wewnętrzne wymagają certyfikatu bramy.
C04 korzysta ze wspólnej obsługi kolejki w edge/queue.py. C10 pozostaje w planie. HTTPX 0.28.1 przeniesiono z zależności testowych do wykonawczych.

## Etap 4 · AG-035–038

C08 działa w `cloud/detection.py`. C07 przechowuje `events`, indeksowane dane wejściowe `login_signals` oraz `alerts`. C06 wywołuje reguły po sprawdzeniu spójności paczki. `Ledger.recent_alerts` zwraca do czterech par kod reguły i czas zdarzenia. Wybiera ostatnie według czasu detekcji, w razie remisu najpierw wyższy priorytet. Widok w `edge_demo.py` jest dostępny po autoryzacji administratora w pokazie. C09 opisano poniżej. C10 pozostaje w planie na etap 6.

## Etap 5 · AG-045

`cloud/shadow.py` realizuje C09, korzystając z generatora treningu i agregacji z `poc/windows.py`. C07 ma indeks czasu `by_signal_stamp`. C06 udostępnia wyłącznie dotychczasowe API zapisu. C09 podaje lokalną statystykę.

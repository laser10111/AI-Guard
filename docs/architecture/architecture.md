# Architektura AI Guard — M2

Status: **projekt docelowy, niewdrożony**. W etapie 1 działa wyłącznie eksperyment
offline w `poc/`. Diagram nie stanowi dowodu wdrożenia Edge, Cloud, TLS ani panelu.
Zadania: AG-007, AG-010. Decyzje: ADR-002, ADR-003 w [dzienniku](../management/decisions.md).

## Cel i zakres

Użytkownik loguje się w aplikacji Edge. Aplikacja i jej reverse proxy wytwarzają
dwa różne strumienie zdarzeń. Cloud przyjmuje zdarzenia, przechowuje je i porównuje
proste reguły z oceną anomalii. Administrator przegląda alerty; alert sam nie blokuje konta.
Cloud jest lokalną symulacją chmury, a nie usługą kupioną u dostawcy.

```mermaid
flowchart TD
  U["Użytkownik testowy"] -->|"HTTPS"| EP["Proxy Edge"]
  subgraph EDGE["Strefa Edge"]
    EP -->|"HTTP w prywatnej sieci"| EA["Aplikacja logowania"]
    EA --> UD["Baza kont i sesji"]
    EA --> Q["Kolejka zdarzeń"]
    EP --> PL["Logi proxy"]
    Q --> EX["Eksporter"]
    PL --> EX
  end
  EX -->|"HTTPS i token źródła"| CP["Proxy Cloud"]
  subgraph CLOUD["Strefa Cloud — symulacja"]
    CP --> API["Kolektor API"]
    API --> ED["Baza zdarzeń"]
    ED --> DET["Reguły i Isolation Forest"]
    DET --> AL["Alerty"]
    ED --> UI["Panel administratora"]
    AL --> UI
    CP --> UI
  end
  ADM["Administrator testowy"] -->|"HTTPS i sesja admina"| CP
```

To diagram odpowiedzialności, nie liczby kontenerów. Kolektor, panel i analiza mogą
stanowić jedną aplikację Cloud z oddzielnymi modułami. SQLite nie jest serwerem
sieciowym: pliki baz nie mają opublikowanych portów.

## Decyzje i ograniczenia

- Dwie logiczne strefy, własne bazy i odrębne tożsamości usług. Konto użytkownika Edge
  nie daje prawa do panelu Cloud. Eksporter może tylko wysyłać zdarzenia przypisanego źródła.
- W MVP dwa źródła: `edge_auth` oraz `edge_proxy`. Wspólny transport nie czyni z nich
  jednego źródła; pola `source_id` i `source_type` wskazują pochodzenie. Cloud ma własny
  audyt dostępu, ale nie liczymy go jako już zintegrowanego trzeciego źródła.
- Przeglądarka i połączenie między strefami korzystają z TLS. Krótki odcinek proxy–aplikacja
  może używać HTTP wyłącznie w prywatnej sieci danej strefy, bez portu hosta.
  To jawne ograniczenie: przy przeniesieniu na różne hosty potrzebny jest również TLS wewnętrzny.
- Jedna instancja SQLite na usługę wystarczy do demonstracji. Ograniczony zapis równoległy,
  pojedynczy host i brak wysokiej dostępności wykluczają traktowanie prototypu jako produkcji.
- Bootstrap i Chart.js dopiero w etapie panelu; lokalne pliki zamiast zależności od CDN.
  Nie instalujemy FastAPI, Nginx ani całego stosu przed rozpoczęciem właściwego etapu.

## Wykonalność a gotowość systemu

PoC sprawdza generowanie danych, działanie Isolation Forest i obliczanie metryk.
Nie dowodzi integracji sieciowej, jakości na prawdziwych logach ani bezpieczeństwa logowania.
Wymagania M2 i dowody zestawiono w [liście odbiorowej](../management/m2-checklist.md).


## Przyrost etapu 2
W edge/ znajduje się lokalna aplikacja HTTPS, SQLite kont/sesji i outbox.
Diagram powyżej nadal opisuje cel, nie uruchomiony Cloud. Na tym etapie TLS
terminuje Uvicorn bez proxy; brak eksportera i integracji sieciowej.

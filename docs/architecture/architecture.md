# Architektura AI Guard — M2

W wersji 0.1.0 działają Edge i eksperyment offline. Diagram obejmuje również docelowe proxy i Cloud. Bieżące połączenie prowadzi bezpośrednio przez TLS do Uvicorn.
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

## Wykonalność a gotowość systemu

PoC sprawdza generowanie danych, działanie Isolation Forest i obliczanie metryk.
Nie dowodzi integracji sieciowej, jakości na prawdziwych logach ani bezpieczeństwa logowania.
Wymagania M2 i dowody zestawiono w [liście odbiorowej](../management/m2-checklist.md).


## Przyrost etapu 2
W edge/ znajduje się lokalna aplikacja HTTPS, SQLite kont/sesji i outbox.
Diagram powyżej nadal opisuje cel, nie uruchomiony Cloud. Na tym etapie TLS
terminuje Uvicorn bez proxy; brak eksportera i integracji sieciowej.

## Etap 3.1 · dwa tryby v0.2.1

W pokazie okienkowym bramka ASGI obserwuje odpowiedzi Edge. Po odpowiedzi klient uruchamia
eksport do drugiej aplikacji FastAPI w tym samym procesie. Bazy Edge, proxy i Cloud są oddzielne.

W laboratorium Linux działają odrębne usługi na loopback. Weryfikacji podlega każdy odcinek HTTPS.

```mermaid
flowchart TD
  U["Klient laboratoryjny"] -->|"HTTPS 8444"| N["Nginx"]
  N -->|"mTLS 8443"| E["Edge"]
  E --> A["Kolejka wyników"]
  N --> P["Log HTTP"]
  P --> Q["Kolejka proxy"]
  A --> X["Eksporter"]
  Q --> X
  X -->|"HTTPS 9443"| G["Nginx · wejście Cloud"]
  G -->|"mTLS 9445"| C["Kolektor Cloud"]
  X -->|"Izolacja błędnego rekordu"| L["DLQ w bazie źródła"]
  C --> D["SQLite zdarzeń"]
```

[Kontrakt F05](data-flow.md) · [Dowód integracji](../evidence/stage-03-hardening/verification.md)

## Etap 4 · reguły v0.3.0

Kolektor stosuje reguły przy przyjęciu nowych zdarzeń. F07 i F08 pozostają wewnątrz jednego procesu Cloud i jednej transakcji SQLite. Wariant desktopowy udostępnia lokalny podgląd po sprawdzeniu roli. Nie powstało publiczne API alertów.

```mermaid
flowchart TD
  A["Paczka F05"] --> B{"Autoryzacja, walidacja i zgodność identyfikatorów"}
  B -->|"Błąd"| R["Odmowa bez zapisu paczki"]
  B -->|"Poprawna"| C["Zapis nowych zdarzeń"]
  C --> D{"Nowa decyzja logowania v2?"}
  D -->|"Tak"| E["F07 · okno klienta i reguły"]
  D -->|"Nie"| H["Zatwierdzenie transakcji"]
  E --> F{"Próg bez powtórzenia alertu?"}
  F -->|"Tak"| G["F08 · alert z odnośnikami do zdarzeń"]
  F -->|"Nie"| H
  G --> H
  H --> I["204 i skrót paczki"]
```

Błąd zapisu alertu wycofuje transakcję i daje 503. Dopiero po potwierdzeniu eksporter usuwa pozycje z kolejki.

## Etap 5 · analiza opcjonalna

`create_collector(..., shadow=True)` uruchamia pojedyncze zadanie powiązane z cyklem życia FastAPI. Po zapisie F05 niezależny obserwator czyta bazę tylko do odczytu. Przetwarzanie modelu odbywa się poza pętlą HTTP i poza transakcją. Nie zmieniono odpowiedzi 204 z potwierdzeniem skrótu ani schematu alertu. [Opis i ograniczenia](../machine-learning/shadow.md).

## Etap 6 · panel administratora Cloud

Panel działa w osobnym procesie FastAPI nasłuchującym na `127.0.0.2:9446` przez HTTPS. W laboratorium odczytuje bazę kolektora przez SQLite w trybie `mode=ro`. Własna baza mieści tożsamości i dziennik odczytów. Współdzielimy implementację uwierzytelniania z Edge. Konta, host, sesje i ciasteczka są rozdzielone.

```mermaid
flowchart TD
  B["Przeglądarka operatora"] -->|"F10 · HTTPS"| P["Panel Cloud"]
  P -->|"rola i wpis audytowy"| A["Baza panelu"]
  P -->|"F09 · po sprawdzeniu roli"| R["Odczyt ograniczony do okresu"]
  R -->|"tylko odczyt"| L["Zdarzenia i alerty Cloud"]
  L -->|"agregaty i bezpieczne pola"| R
  R --> V{"Sesja nadal aktywna?"}
  V -->|"Tak"| H["HTML lub raport JSON"]
  V -->|"Nie"| D["Odmowa"]
```

Odrębny certyfikat serwera panelu i powiązanie z adresem zwrotnym dotyczą laboratorium. Dla wdrożenia przez proxy trzeba osobno ocenić Host, adres klienta i zaufanie do bramy. Nie zmieniono kolektora F05 ani istniejącego pokazu Tk.

# Granice zaufania i izolacja

AG-009. Granica zaufania oznacza miejsce, w którym dane lub tożsamość wymagają ponownej
weryfikacji. Sam fakt, że aplikacje działają na jednym PC, nie czyni danych wiarygodnymi.

| ID | Granica | Co może zrobić strona niezaufana | Projektowane zabezpieczenie |
|---|---|---|---|
| TB01 | Przeglądarka → Edge | Podmienić formularz, ciasteczka i nagłówki, zgadywać hasła | TLS, CSRF, walidacja, bezpieczna sesja, limity prób |
| TB02 | Proxy → aplikacja | Przekazać fałszywy adres i nietypową trasę | Backend bez portu hosta; ufanie forwarded headers wyłącznie znanemu proxy |
| TB03 | Edge → Cloud | Sfałszować źródło, powtarzać i zalewać zdarzeniami | TLS/CA, token per źródło, zamknięty schemat, deduplikacja, limity |
| TB04 | Proces → plik SQLite / log / sekret | Odczytać albo zmienić plik przy nadmiernych uprawnieniach | Dedykowane wolumeny, odrębne konta, minimum praw, brak montowania katalogów użytkownika |
| TB05 | Dane → reguły i ML | Manipulować rozkładem lub etykietami | Wersjonowane syntetyczne dane, niezależne zbiory, brak automatycznego uczenia z niezweryfikowanych logów |
| TB06 | Administrator → Cloud | Wywołać API bez roli, wstrzyknąć HTML przez log | Oddzielna tożsamość admina, RBAC backendu, escape, CSRF |
| TB07 | Repozytorium / zależności → wykonanie | Dostarczyć sekret lub szkodliwą zależność | Przegląd diff, przypięte zależności, SCA/SAST, CI z minimalnymi prawami |

## Faktyczna izolacja M2

Dedykowana kopia `F:\workspace\AI-Guard-M2` i własne `.venv` z Python 3.13.15.
Nie otwieramy portów ani nie odczytujemy rzeczywistych logów i prywatnych danych.
Generator ma stały limit rozmiaru, ML używa jednego wątku, model nie jest zapisywany
w pickle/joblib ani ładowany z pliku. Zwykłe `.venv` izoluje zależności, **nie uprawnienia
procesu**. Ograniczenia Work nadal obowiązują. Weryfikacja zależna od niedostępnych
pakietów musi mieć osobny wynik, bez zastępowania jej deklaracją PASS.

GitHub Actions wykonuje testy na jednorazowym runnerze, bez sekretów projektu,
z `contents: read`, limitem 10 minut i wyłączonym zachowaniem poświadczeń checkout.
Nie używamy `pull_request_target` ani samodzielnie hostowanego runnera z dostępem do PC.

## Docelowe laboratorium wykonawcze — jeszcze nie uruchomione

`docker-compose.test.yml`, nazwa projektu `ai-guard-test`, oddzielne sieci Edge/Cloud
i wolumeny z prefiksem projektu. Publikacja wyłącznie na `127.0.0.1`, bez `0.0.0.0`;
brak uprzywilejowanych kontenerów, Docker socketu i montowania dysku hosta. Użytkownik
nie-root, `no-new-privileges`, usunięte zbędne capabilities, limity pamięci/CPU.
Sekrety testowe tworzone lokalnie, nigdy w obrazie lub historii Git.

Uruchomienie usług wymaga sprawdzenia tych właściwości i obecności silnika kontenerów.
Podczas M2 Docker nie został wykryty; nie przeprowadzono skanów sieci ani aktywnych ataków.


## Przyrost etapu 2
TB01 i TB04: bezpośredni TLS na loopback, weryfikacja Host/Origin, sesja opaque,
lokalny plik SQLite. Nie ufamy X-Forwarded-For; TB02 pozostaje do wdrożenia
z proxy. CI używa tymczasowych baz w testach ASGI i jednorazowego certyfikatu
w teście TLS. Izolacja kontenerowa i ACL na komputerze autora nie są potwierdzone.

## Testy na Windows i Linux

Opcja `--lab` kieruje bazę i certyfikaty do wybranego katalogu. Skrypt PowerShell
sprawdza listę uprawnień przed wygenerowaniem klucza. Zaufanie do certyfikatu testu Chrome
jest ograniczone do jednorazowego środowiska CI. Transport między strefami pozostaje w planie.

## Etap 3.1

TB02. Nginx ma stały adres Edge, sprawdza jego certyfikat i usuwa podany X-Request-ID.
W trybie bramy Edge wymaga mTLS i połączenia z 127.0.0.1. Nginx usuwa nagłówki
Forwarded i X-Forwarded-For, zastępuje X-Real-IP adresem połączenia. Edge sprawdza jego
format oraz Host i tworzy własny UUID. Samodzielny Edge ignoruje adresy z nagłówków.
TB03. Eksporter używa tylko 127.0.0.1:9443, jawnie wskazanego certyfikatu Cloud, bez przekierowań
i bez proxy środowiskowego. Nginx weryfikuje kolektor na 9445 i przedstawia certyfikat
klienta. Token rozróżnia źródła w kolektorze. Posiadacz katalogu laboratoryjnego może
czytać także klucze bramy. Separacja procesów według tożsamości pozostaje w AG-084.
TB04/TB06. Okno jest jednym procesem z syntetycznymi kontami i aktywną kontrolą roli.
Nie izoluje operatora systemu ani użytkownika z możliwością wybrania demonstracyjnej zakładki admina.

## TB05 · etap 4

Źródło uprawnione do wysyłania telemetrii nie uzyskuje prawa odczytu alertów. Kolektor sam wybiera regułę, priorytet i ID alertu. Proxy nie może wskazać docelowego konta. Podgląd administratora korzysta z lokalnej bazy wyłącznie w trybie demonstracyjnym. Ochrona komputera i bazy nadal należy do granicy zaufania. Posiadacz klucza źródła może dostarczyć fałszywe, poprawnie sformatowane sygnały.

## TB06 · wersja laboratoryjna etapu 6

Panel nie przyjmuje tokenów źródeł. Osobny adres, port i plik tożsamości ograniczają przenikanie sesji. Zasoby interfejsu pochodzą z lokalnych szablonów. Walidacja roli odbywa się przed odczytem i po nim. Operator systemu oraz zainstalowana kopia aplikacji pozostają zaufani. `mode=ro` ogranicza połączenie SQLite, bez gwarancji odrębnych praw systemowych procesu.

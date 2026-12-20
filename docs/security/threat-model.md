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
Dowody kontroli opisuje [raport](audits/stage-02.md). Ochrona proxy i Cloud pozostaje planowana.

| STRIDE | Przypadek | Kontrola w Edge |
|---|---|---|
| S/E | Sesja uzyskuje prawa po zmianie roli | Unieważnienie sesji i ponowna kontrola przed zapisem |
| T/R | Niespójny wynik albo częściowy zapis | Zamknięty kod wyniku i transakcja sesji ze zdarzeniem |
| I | Odczyt klucza TLS przez inne konto systemowe | Prywatny katalog i weryfikacja uprawnień |
| D | Powolny formularz i wyczerpanie miejsc weryfikacji | Limit czasu, dwa miejsca, zwolnienie w finally |

## STRIDE · etap 3

| Kategoria | Zagrożenie | Kontrola i ograniczenie |
|---|---|---|
| S | Podszycie się proxy pod Edge | Odrębne tokeny powiązane z kontraktem. Przejęcie wspólnego katalogu zagraża obu. |
| T | Zamiana wyniku lub potwierdzenia | TLS, suma paczki w potwierdzeniu, konflikt 409. Brak podpisu danych na dysku. |
| R | Zaprzeczenie i ponowne zgłoszenie wpisu | Identyfikatory źródła, zdarzenia i żądania oraz czas odbioru. Brak niezmiennego archiwum. |
| I | Ujawnienie formularza i sesji w logach | Lista pól, trasa bez parametrów, test znaczników. Ochrona dostępu do plików nadal wymagana. |
| D | Zapełnienie kolejki lub kolektora | Limity i odrzucanie całej paczki. Stary wpis wymaga interwencji. |
| E | Podgląd danych innej roli | Brak API odczytu. Lokalny podgląd sprawdza sesję i admina. Fizyczny dostęp do demonstracji pozwala wybrać rolę. |

## STRIDE · zmiana oceny w 3.1

| Typ | Scenariusz | Zabezpieczenie i ryzyko pozostałe |
|---|---|---|
| S | Podszycie się pod innego klienta | X-Real-IP z gniazda Nginx, mTLS usług, token per źródło. Proces właściciela może odczytać klucze. |
| T | Zamiana wpisu po wysłaniu | Weryfikacja skrótu odpowiedzi i porównanie rekordu w transakcji, DLQ. Brak niezależnego podpisu archiwum. |
| R | Brak śladu blokady lub resetu | F05 v2, własne ID proxy, diagnostyka i kwarantanna. Luki rotacji nie odtwarzają treści. |
| I | Ujawnienie loginu, adresu lub kodu | HMAC i zamknięty kontrakt, uprawnienia plików. Powiązania w ramach instancji pozostają możliwe. |
| D | Blokada innych kont, wadliwa paczka, powolny klient | Budżety, timeouty, podział odrzuceń i ponowienia. Pozostają wspólny NAT, zasoby dysku i globalna odmowa przy zapełnieniu. |
| E | Stara sesja po zmianie tożsamości | Sprawdzenie przed zatwierdzeniem i unieważnienie po zmianie loginu, roli albo hasła. GUI wyłącznie do pokazu. |

## STRIDE · etap 4

| Typ | Ryzyko | Odpowiedź |
|---|---|---|
| S | Podszycie się pod wiele osób | Tożsamość usługi i pseudonim klienta z F05. NAT nadal może łączyć kilka osób. |
| T | Wstrzyknięcie treści alarmu albo powtórka | Zamknięte typy, UUID, unikalność i stałe etykiety interfejsu. |
| R | Brak uzasadnienia sygnału | Wersja reguł, ID dowodów i czasy. Brak niezależnego archiwum. |
| I | Ujawnienie celu lub loginu | Brak odczytu z sieci, w oknie wyłącznie nazwa, czas UTC i opis progu. |
| D | Powielanie alarmów i koszt zapisów | Indeks zakresu czasu, ograniczone listy dowodów, wyciszenie dla tego samego zakresu. Chronić rozmiar bazy. |
| E | Dostęp po ustaniu sesji | Kontrola sesji i roli przed każdym odczytem, usunięcie listy po wylogowaniu. Alert nie nadaje uprawnień. |

## Etap 5 · analiza offline

Granica zaufania obejmuje sprawdzony kod generatora, lokalne zależności i protokół Git. S/T dotyczą podstawienia źródła lub modyfikacji danych. Brak zewnętrznego treningu, wersjonowanie oraz kontrola skrótów ograniczają ryzyko. R ograniczamy przez zapis konfiguracji przed testem. Dla I rozdzielamy etykiety od cech i publikujemy tylko agregaty. D ograniczają stałe rozmiary próby i liczby drzew. Dla E wykluczono import binarnych modeli oraz przyznawanie uprawnień na podstawie predykcji. Integracja API wymaga osobnego przeglądu.

## Etap 5 · obserwacja w Cloud

S i T ograniczają uwierzytelnienie F05, przekazywanie wyłącznie zatwierdzonych danych oraz kontrola pochodzenia modelu względem kodu w Git. R pozostaje ograniczeniem, bo nie utrwalamy predykcji. Dla I nie udostępniamy agregatów przez HTTP. D ograniczają stałe okna, indeks, limit odczytu oraz pomijanie nadmiarowych okien. E ogranicza brak funkcji decyzyjnych i brak deserializacji binarnych modeli. Proces nadal ma uprawnienia kolektora. Połączenie SQLite tylko do odczytu nie stanowi izolacji procesowej.

## STRIDE · panel administratora

| Kategoria | Ryzyko | Kontrola w wersji laboratoryjnej |
|---|---|---|
| S | Przejęcie roli przez sesję innego systemu | Oddzielny host, konto i baza panelu, sesja tylko przez HTTPS |
| T | Modyfikacja filtrów lub wymuszenie eksportu | Lista parametrów, brak duplikatów, POST, Origin i token związany z operacją |
| R | Brak śladu odczytu | Zapis wyniku operacji lokalnie, odmowa wydania danych przy błędzie dziennika |
| I | Odczyt cudzych rekordów, zapisany HTML | Brak tras obiektowych, RBAC, kodowanie szablonów, raport bez identyfikatorów |
| D | Koszt zapytań i współdzielony limit | Zakres czasu, indeksy, limity liczby rekordów i żądań. Możliwa czasowa niedostępność dla operatora |
| E | Zmiana roli podczas odczytu | Ponowne sprawdzenie sesji po zapytaniu. Dostęp do plików lokalnych pozostaje w granicy zaufania |

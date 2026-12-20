# Logi uwierzytelniania Edge — AG-022

Aktualne działanie opisuje sekcja [v0.2.1](#monitorowanie-v021). Wcześniejsze sekcje dokumentują historię.

## Wersja 0.1.0

Tabela outbox przechowuje tylko zdarzenia login_success i login_failure:
UUID event_id, occurred_at UTC, pseudonim (losowy UUID konta) lub null dla
nieznanego konta, request_id utworzony przez serwer i zamknięty kod wyniku.
Nie zapisujemy loginu wpisanego przez klienta, hasła, tokenu, IP, nagłówków,
treści żądania ani treści formularza w zdarzeniach. Log dostępu Uvicorn jest
wyłączony; nie uruchamiamy aplikacji w debug.

Store.events(max 100) zwraca zamknięty kontrakt F05 (schema_version=1,
source_id=edge-auth-local, source_type=edge_auth, attributes.result_code).
Kolejka jest trwała w SQLite i zdarzenie oraz utworzenie sesji są atomowe.
Gdy 10000 rekordów jest zajętych, nowa próba zakończy się 503; nie usuwamy
nieprzekazanych zdarzeń bez potwierdzenia. Żądania odrzucone przez
CSRF, walidację, limity lub przeciążenie nie są zdarzeniami login_failure;
metryki obejmują próby, które dotarły do weryfikacji hasła. Liczniki limitów
są przechowywane lokalnie (skróty kluczy) i czyszczone przy kolejnych próbach. Historyczna tabela limits z poprzedniej wersji pozostaje w starej bazie.


Używaj wyłącznie syntetycznych kont. Nie publikuj plików SQLite ani surowych logów.

Kontrola przy odczycie obejmuje kanoniczne UUID, czas UTC, zgodność kodu wyniku z typem
oraz limity 2 KiB na zdarzenie i 64 KiB na paczkę JSON. Niespójny rekord blokuje
odczyt paczki. Operator powinien zachować bazę do analizy. Posiadacz uprawnień
zapisu do SQLite może nadal podmienić poprawnie sformatowane dane.

## Monitorowanie w wersji 0.2.0

Źródło edge-proxy-local zawiera metodę GET, POST lub OTHER, trasę /, /login, /logout,
/admin lub other, kod odpowiedzi, czas i request_id odpowiedzi. Obejmuje również np.
HTTP 429 z Edge. Nginx zapisuje tylko odpowiedzi z identyfikatorem upstream.
Odrzucenie w samym Nginx może pozostać bez wpisu. W pokazie tę rolę pełni DemoGateway.
Nie są rejestrowane parametry zapytania. Lokalna historia przycisków różni się od zdarzeń
wysyłanych do kolektora. Wydanie kodu zapasowego nie jest żądaniem HTTP w tym oknie.

Każde źródło ma kolejkę do 10 000 pozycji. Po odebraniu prawidłowego potwierdzenia
eksporter usuwa tylko wysłane ID. W pokazie próba eksportu następuje po każdej odpowiedzi.
Przy niepotwierdzonej paczce lub utracie wpisu proxy interfejs sygnalizuje problem.
W laboratorium Linux jeden eksport obejmuje do 100 nowych wierszy access.log i po jednej
paczce z każdej kolejki. Nie podmieniaj pliku ani nie stosuj rotacji w trakcie tej próby.
Przy błędzie zatrzymaj dopływ, zachowaj prywatną kopię materiału laboratoryjnego
i sprawdź czas, kod odpowiedzi, format danych i stan dysku. Nie zmieniaj czasu zdarzeń.
Brak automatycznej archiwizacji. Katalog istnieje tylko na czas testu.

## Monitorowanie v0.2.1

Obowiązuje [F05](../architecture/data-flow.md). Widoczne są też limitowanie w Edge, operacje odzyskiwania oraz odpowiedzi HTTP bramy WWW bez ID upstream. Odrzucenie przed HTTP, np. błąd TLS, nie ma gwarantowanego wpisu. Podgląd sześciu decyzji w GUI pokazuje sukcesy i błędy logowania, nie wszystkie typy przechowywane przez kolektor.

- Import obejmuje do 10 porcji po 100 odczytów. Kursor i wpisy zmieniają się w jednej transakcji. Przy rotacji należy zachować poprzednią generację jako `access.log.1` do opróżnienia. Utrata generacji lub wykryte skrócenie oznacza ślad diagnostyczny. Nie ma gwarancji odtworzenia utraconych bajtów.
- Eksporter obsługuje maksymalnie 10 paczek po 100 rekordów na źródło i do 40 wysyłek podpaczek przed ponowieniami. Limit 64 KiB nadal obowiązuje. Błędy transportu i 408, 429, 500, 502, 503, 504 mają do trzech prób z odstępem 0,2 i 0,4 s. Krótki Retry-After może wydłużyć odstęp, dłuższy kończy bieżącą próbę cyklu. Tryb `watch` czeka 5 s po cyklu bez błędu wysyłki lub 30 s przy błędzie źródła. Nie jest usługą uruchamianą automatycznie.
- Dopiero 204 i pojedynczy zgodny X-Batch-SHA256 pozwalają potwierdzić niezmienione rekordy. Błąd lokalnego zapisu po 204 pozostawia je do ponownego potwierdzenia. Na 409/422 paczka jest dzielona aż do pojedynczego odrzucenia. Wadliwy rekord lokalny lub taki odrzucony element przechodzi atomowo do `dead_letter`. Pozostałe błędy nie powodują usunięcia ani kwarantanny całej paczki.
- W bazie źródła pozostają czas, powód, SHA-256 i treść rekordu kolejki w formie kanonicznej lub reprezentacji wiersza. Dla uszkodzonej linii logu zapisujemy pozycję i odcisk odczytanego fragmentu bez surowej treści. Chronić DLQ jak bazę kont. Nie publikować. Brak automatycznej reiniekcji i kasowania.
- Przy `pending`, `error` lub `log pending` sprawdzić dostępność, zaufany certyfikat, token źródła, miejsce na dysku i zegar. Przy `quarantined` przeanalizować przyczynę w prywatnym katalogu. Zatrzymać napływ przed przepełnieniem, zachować materiał przed zakończeniem jednorazowego laboratorium. Nie zmieniać czasu, ID ani treści w celu wymuszenia odbioru. Liczniki `diagnostics` i `errors` mierzą błędy operacji, nie unikalnych użytkowników.

## Alerty v0.3.0

Tabela `alerts` przechowuje powód jako kod i identyfikatory dowodów. W prywatnym laboratorium można dopasować je do event_id źródła edge-auth-local. W widoku Alerty godzina oznacza koniec serii w UTC. Zapisany próg wskazuje minimalną liczbę zdarzeń, a nie sumę w całym dzienniku. Surowe żądania, hasła i teksty loginów nie trafiają do alertu. Odświeżenie listy nie uruchamia detekcji ponownie. Retencję tabel `login_signals` oraz `alerts` należy uwzględnić razem ze zdarzeniami w AG-083.

## Dziennik panelu

`panel_audit` zapisuje UTC, pseudonim aktora lub brak przy nieznanej sesji, operację i kod odpowiedzi. Obejmuje wyniki uwierzytelnienia, odczyt panelu, eksport i udane wylogowanie. Nie kopiuje treści raportu, hasła ani wartości ciasteczka. Wczesne odrzucenia przed procedurą obsługi, np. niepoprawny Host lub globalny limit, pozostają poza dziennikiem. Błąd zapisu audytu odczytu uniemożliwia zwrócenie danych.

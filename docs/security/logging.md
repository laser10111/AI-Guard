# Logi uwierzytelniania Edge — AG-022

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

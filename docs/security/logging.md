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
nieprzekazanych zdarzeń bez potwierdzenia. Przed integracją nie ma eksportera,
ACK, retencji po dostarczeniu ani korelacji z proxy. Żądania odrzucone przez
CSRF, walidację, limity lub przeciążenie nie są zdarzeniami login_failure;
metryki obejmują próby, które dotarły do weryfikacji hasła. Liczniki limitów
są przechowywane lokalnie (skróty kluczy) i czyszczone przy kolejnych próbach. Historyczna tabela limits z poprzedniej wersji pozostaje w starej bazie.
W etapie 3 należy dodać ograniczoną telemetrię odmów i korelację z proxy.

Używaj wyłącznie syntetycznych kont. Nie publikuj plików SQLite ani surowych logów.

Kontrola przy odczycie obejmuje kanoniczne UUID, czas UTC, zgodność kodu wyniku z typem
oraz limity 2 KiB na zdarzenie i 64 KiB na paczkę JSON. Niespójny rekord blokuje
odczyt paczki. Operator powinien zachować bazę do analizy. Posiadacz uprawnień
zapisu do SQLite może nadal podmienić poprawnie sformatowane dane. Integralność
kryptograficzna i potwierdzanie odbioru pozostają poza zakresem Edge.

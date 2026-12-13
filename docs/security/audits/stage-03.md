# Etap 3 — audyt monitoringu Edge i Cloud

13.12.2026 · AG-026–034 · kod `15d98db` · [dowody](../../evidence/stage-03/verification.md)

**Security Gate PASS dla prototypu w laboratorium.** Weryfikacja obejmuje lokalny pokaz
oraz rzeczywisty przepływ HTTPS z Nginx na jednorazowym runnerze Linux. Na tym PC
test sieciowy Cloud pozostaje BLOCKED. W tej konfiguracji używaj pokazu okienkowego.

## Metoda

Przegląd kodu od formularza przez zapis i usuwanie z kolejki po transakcję Cloud.
Testy w tymczasowych katalogach, równoległe przesłanie tej samej paczki, wymuszenie
błędu dysku, brak poprawnego potwierdzenia po zapisie, restart kolektora, znacznik
prywatny w zapytaniu oraz próby z dwoma źródłami. Tylko fikcyjne dane.
Ten sam asystent przygotował implementację i testy. Brak niezależnego audytu zewnętrznego.

| Kontrola | Wynik i granice |
|---|---|
| Tożsamość usługi | PASS. Niepoprawny i powtórzony nagłówek odrzucone. Token proxy nie może zapisać wyniku logowania. |
| Walidacja | PASS. Zamknięte pola, typy, UUID, UTC, kontrola wieku, rozmiar i liczba rekordów, podwójne klucze i uszkodzony JSON. |
| Integralność i powtórzenia | PASS po C01. Transakcja całej paczki, sześć równoległych wysyłek i trwała deduplikacja po restarcie. Konflikt cofa również wcześniejsze rekordy paczki. |
| Niedostępność | PASS w testowanym zakresie. Błąd SQLite daje 503, zła suma potwierdzenia pozostawia wpisy. Limit 120 żądań na minutę na źródło sprawdzony. |
| Korelacja i minimalizacja | PASS. Edge generuje identyfikator, proxy zapisuje tylko pięć pól. Znaczniki hasła, konta, sesji i zapytania nie trafiły do badanych danych. |
| Sesja operatora | PASS w oknie. Odmowa zwykłej roli, wyczyszczenie po wylogowaniu i wygaśnięciu. Podgląd nie jest trasą publiczną. |
| TLS | PASS w CI Linux z Nginx, Uvicorn i klientem eksportu. Windows CI sprawdza Edge. Lokalny 9443 BLOCKED, lokalny Nginx NOT RUN. |
| Kod i pakiety | Ruff, pip check, Bandit od medium, pip-audit i skrypt repozytorium PASS. Jedno niskie B404 w skrypcie kontroli Git. Gitleaks, ZAP, Trivy i testy wydajnościowe NOT RUN. |

## Ustalenie C01 i poprawka

Średnie ryzyko integralności. Źródło z ważnym tokenem mogło drugi raz zgłosić tę samą
próbę z innym event_id. Test oczekiwał 409, dostał 204. Unikalny indeks obejmuje
request_id i source_id. Identyczny wpis nadal dostaje potwierdzenie. Zmieniona kopia
otrzymuje 409. Test regresji, pełna seria i przepływ z dwoma źródłami przeszły po poprawce.

## Pozostałe ryzyka

- Posiadacz klucza źródła może tworzyć nowe zdarzenia. TLS zabezpiecza transmisję.
  Potwierdzenie SHA-256 wiąże odpowiedź z paczką. Nie stanowi podpisu bazy.
- Lokalny użytkownik z prawem zapisu może zmieniać pliki. Wspólny proces pokazu i
  katalog laboratoryjny nie zapewniają niezależności uprawnień usług. Tylko dane fikcyjne.
- Zbyt stary lub uszkodzony wpis może wstrzymać źródło. Licznik czasu jest w pamięci.
  Log jest dopisywany w jednej sesji bez rotacji, baza Cloud bez automatycznej retencji.
  Używać jednorazowych katalogów i kontrolować miejsce. Brak gwarancji kompletności po awarii proxy.
- E11 pozostaje otwarte na PC. Nie rozszerzono zaufania systemowego. Nie ma decyzji
  o wdrożeniu produkcyjnym ani o wydaniu na main.

W wykonanych kontrolach nie pozostały znane ustalenia wysokie lub krytyczne ani wykryte
sekrety. Wymagania etapu 4 i późniejsze są poza zakresem tej decyzji.

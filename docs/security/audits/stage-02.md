# Audyt etapu 2 — Edge v0.1.0

12.12.2026. Baza b84608a, wersja kodu po korektach 04c59f6ba8375c9ab970c1477fa87c767b606ef6.
Zakres AG-016–025. Metoda obejmuje przegląd kodu aplikacji, szablonów, SQL,
ustawień TLS i CI oraz testy regresji w izolowanych bazach i na lokalnych serwerach CI.

| Obszar | Wynik i ograniczenia |
|---|---|
| SQLi, XSS, log injection | Parametry SQL, kodowanie w Jinja2, CSP, pola o zamkniętym formacie. Testy odrzucenia złego wejścia i walidacji rekordu zaliczone. |
| CSRF i działanie formularza | Wymagany Origin i token. Chrome wykazał problem funkcjonalny. Retest po zmianie polityki odsyłacza zaliczony. |
| Uwierzytelnianie i enumeracja | Argon2id, wspólne odpowiedzi 401 i zastępczy skrót dla nieznanego użytkownika. Statystyczny test czasu odpowiedzi NOT RUN. |
| RBAC, fixation i przejęcie sesji | Rotacja, wygaśnięcie, odwołanie, kontrola roli oraz zmiany konta przeszły testy. Kopia ważnego tokenu nadal jest poświadczeniem. |
| Brute force i współbieżność | Ruchome okna, równoległe rezerwacje i limit weryfikatorów sprawdzone. Długotrwały test obciążenia NOT RUN. |
| Odporność i integralność | Przetestowano pełną kolejkę, ograniczenia rozmiaru, wolny formularz i wycofanie transakcji. Ryzyka podmiany pliku i braku eksportera pozostają. |
| TLS i zależności | Zweryfikowany HTTPS na Linux i Windows, Chrome na Linux. Skan pakietów bez zgłoszonych znanych podatności. Pełny przegląd szyfrów NOT RUN. |
| Sekrety | Przegląd zmian i ograniczony skan wzorców. Gitleaks i OWASP ZAP NOT RUN. |

**Security Gate dla wersji laboratoryjnej w CI — PASS.** W sprawdzonym zakresie brak
otwartych usterek wysokich lub krytycznych oraz potwierdzonego ujawnienia poświadczeń.
Po integracji [CI na develop](https://github.com/laser10111/AI-Guard/actions/runs/48949212296) potwierdziło wynik.

## Retest w Work na Windows, 12.12.2026 — 9a47b60

**Instalacja i regresja PASS.** Odtworzono komplet testów pytest, sprawdzono zależności,
kod i historię Git. Bandit wskazał jedno ostrzeżenie niskiej wagi B404 w skrypcie kontroli Git.
Skrypt uruchamia Git z listą argumentów bez powłoki. Przejrzano też wyciszenia B603
dla tego wywołania oraz B311 dla generatora danych syntetycznych.
Audyt pakietów z weryfikacją TLS zakończył się bez zgłoszeń po dostosowaniu środowiska
samego procesu audytu. Szczegóły zawierają [dowody](../../evidence/stage-02/verification.md).

**Lokalna demonstracja sieciowa BLOCKED (E11).** Serwer Uvicorn wystartował na
`127.0.0.1:8443`. Certyfikat widoczny przez klienta miał innego wystawcę i odcisk SHA-256
niż certyfikat serwera. Zarówno przy certyfikacie samopodpisanym, jak i przy osobnym
laboratoryjnym urzędzie certyfikacji klient przerwał weryfikację przed wysłaniem formularza.
Nie rozszerzono zaufania systemu. Test Chrome na tym stanowisku **NOT RUN**.

Dodatkowa próba TLS 1.3 w pamięci potwierdziła poprawność obu ról i wylogowania.
Nie obejmuje ona gniazda TCP, filtra HTTPS ani przeglądarki. Warunkiem pokazu na PC jest
zweryfikowanie certyfikatu Edge i powtórzenie scenariusza dla obu ról w dopuszczonym środowisku.

[Usterki i retest](../../testing/findings.md) · [Dowody](../../evidence/stage-02/verification.md) · [Ryzyka](../risk-register.md)

## Uzupełnienie lokalne — odzyskiwanie hasła, 13.12.2026

Sprawdzono klienta desktopowego na bazie 2208c0c i moduł edge/recovery.py.
W przeglądzie uwzględniono związanie kodu z kontem, brak sekretów w historii,
czas od logowania, podwójne użycie i równoległą zmianę hasła. Pięć nowych
testów w tests/test_recovery.py zaliczonych. Pełny pytest zakończył się wynikiem
34 testy i 18 podprzypadków PASS. Ruff i Bandit od medium PASS.
W oknie sprawdzono obie role, błędne potwierdzenie, ponowne użycie kodu, zmianę
motywu i osiem rozmiarów okna. Pozostaje ryzyko odczytu kodu z ekranu oraz
zablokowania odzyskiwania na pięć minut w całej instancji.
Próby wykonano na fikcyjnych kontach bez ruchu sieciowego. E11 pozostaje otwarte.

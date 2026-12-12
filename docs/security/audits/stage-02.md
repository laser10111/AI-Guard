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
| Sekrety | Przegląd zmian i ograniczony skan wzorców. Gitleaks i OWASP ZAP NOT RUN. Lokalny start w Work BLOCKED przez DNS PyPI. |

**Security Gate dla wersji laboratoryjnej w CI — PASS.** W sprawdzonym zakresie brak
otwartych usterek wysokich lub krytycznych oraz potwierdzonego ujawnienia poświadczeń.
Lokalna demonstracja wymaga instalacji zależności w prywatnym środowisku użytkownika.
Ostateczna integracja wymaga też udanego CI dla PR do develop.

[Usterki i retest](../../testing/findings.md) · [Dowody](../../evidence/stage-02/verification.md) · [Ryzyka](../risk-register.md)

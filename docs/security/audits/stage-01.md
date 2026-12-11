# Audyt fundamentu — 11.12.2026

Zakres obejmuje projekt przepływów i STRIDE, dane PoC, zależności oraz higienę Git. Baza audytu 1f1d3e7. Wersja kodu po poprawce CI: 493ab624e3920744daaa8a08c8ad49e3050ca9f5. [Dowód uruchomienia](https://github.com/laser10111/AI-Guard/actions/runs/48859589142).

| Ustalenie | Działanie | Ponowna kontrola |
|---|---|---|
| Osiem próbnych ścieżek z danymi SQLite, logami i sekretami mogło trafić do Git | Rozszerzono .gitignore | 20 prywatnych i 5 publicznych ścieżek zgodnych z oczekiwaniem |
| Pierwszy workflow zakończył się przed uruchomieniem zadań | Poprawiono składnię YAML polecenia instalacji | Kolejne uruchomienie wykonało wszystkie kroki |
| Ryzyko przecieku etykiet | Model otrzymuje pięć cech. Próg pochodzi z 240 oddzielnych okien kalibracyjnych | Test zmiany zbioru oceny potwierdza stały próg |

Pytest: 11 testów zaliczonych, 18 podprzypadków. Ruff, pip check, Bandit z progiem medium oraz pip-audit zakończone poprawnie. Skan zależności zgłosił zero znanych podatności. Kontrola czterech wzorców sekretów objęła 21 historycznych obiektów plikowych w tym uruchomieniu. Zakres wzorców jest ograniczony. Gitleaks: NOT RUN. Audyt bezpieczeństwa przyszłych usług nastąpi po ich implementacji.

Security Gate dla kodu fundamentu: PASS w zakresie powyższych kontroli. Ryzyko błędów detekcji i brak ochrony main pozostają w rejestrze. Próba M2 i decyzja prowadzącego są osobnymi zdarzeniami.

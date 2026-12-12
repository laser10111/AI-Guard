# Dowody AG-024 i AG-025 — 12.12.2026

| Wersja i dowód | Wynik |
|---|---|
| [49a860b](https://github.com/laser10111/AI-Guard/actions/runs/48947022233) | Pierwszy przebieg zakończony błędem |
| [b84608a](https://github.com/laser10111/AI-Guard/actions/runs/48947086106) | Po poprawce Ruff zaliczono 20 testów i pobranie formularza HTTPS |
| [c1b7800](https://github.com/laser10111/AI-Guard/actions/runs/48948379369) | 27 testów PASS, ręcznie skonstruowane żądania HTTPS PASS, formularz Chrome FAIL |
| [f7408d6](https://github.com/laser10111/AI-Guard/actions/runs/48948504176) | Chrome PASS, Windows FAIL przy kilku programach OpenSSL |
| [04c59f6](https://github.com/laser10111/AI-Guard/actions/runs/48948625889) | Linux i Windows PASS. 29 testów i 18 podprzypadków. Chrome z weryfikacją TLS PASS |

W zadaniu 150550292702 sprawdzono 20 prywatnych i 5 publicznych ścieżek, 58 plików
oraz 79 historycznych obiektów. Włączono cztery wzorce sekretów. Ruff, pip check,
Bandit od medium, pip-audit --strict i ponowne wykonanie PoC M2 zakończyły się powodzeniem.
W zadaniach 150550292702 i 150550292891 zaobserwowano kolejno logowanie 303,
odczyt /admin 403 lub 200 zależnie od roli, wylogowanie 303 i ponowną odmowę 401.
Polecenia odtworzenia zawierają [README](../../../README.md) i [workflow](../../../.github/workflows/foundation.yml).

Lokalna kopia Work, Python 3.13.15 i OpenSSL 3.6.3. git fsck, kompilacja składni,
9 testów bez zewnętrznych bibliotek i sprawdzenie certyfikatu dla 127.0.0.1 przeszły.
OpenSSL wygenerował parę testową w katalogu tymczasowym izolowanej sesji.
Brak rozwiązywania nazwy pypi.org blokuje instalację pakietów i start aplikacji na PC.
Klucze, tokeny, logi żądań i bazy zostały wyłączone z materiałów dowodowych.

# AI Guard — stan po weryfikacji lokalnej, 12.12.2026

Próbny odbiór M2 przypada 13.12.2026 według autora. [Lista M2](docs/management/m2-checklist.md).
Edge v0.1.0 (AG-016–025) zintegrowano przez [PR #2](https://github.com/laser10111/AI-Guard/pull/2).
Punktem odniesienia jest `develop` na `9a47b60`. [CI](https://github.com/laser10111/AI-Guard/actions/runs/48949212296)
zaliczyło HTTPS na Linux i Windows oraz formularz Chrome na Linux.

## Stan kopii Work

- W `F:\workspace\AI-Guard-M2` działa `.venv` z Pythonem 3.13.15. PyPI i instalacja z requirements-dev.txt działają.
- Lokalnie zaliczono 29 testów i 18 podprzypadków, kontrole kodu, audyt 64 pakietów oraz odtworzenie wyników PoC M2.
- Na PC serwer Edge wystartował, ale pokaz HTTPS na porcie 8443 jest **BLOCKED**. Filtr HTTPS przedstawia inny certyfikat. Lokalny Chrome **NOT RUN**.
- Obie role sprawdzono dodatkowo przez TLS w pamięci. Serwer zakończono. Nie przygotowano trwałej bazy ani kont demonstracyjnych.
- Docker i Compose są niedostępne w tej sesji. [Audyt](docs/security/audits/stage-02.md) i [dowody](docs/evidence/stage-02/verification.md) opisują zakres prób i ograniczenia.

Przy wznowieniu sprawdź stan gałęzi i ponów próbę HTTPS w zatwierdzonym laboratorium z potwierdzoną tożsamością serwera.
Do tego czasu na M2 można pokazać testy lokalne i dowody CI. Etap 3 wymaga nowej dyspozycji.
Terminy M3/M4 wymagają potwierdzenia. Wydanie na main wymaga zgody autora.

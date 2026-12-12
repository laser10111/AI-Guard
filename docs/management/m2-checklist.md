# Próbny odbiór M2 — 13 grudnia

1. Otwórz [diagram](../architecture/architecture.md) i [wykaz komponentów](../architecture/components.md). Wskaż bazę kont Edge i bazę zdarzeń Cloud.
2. Prześledź jedno logowanie w [DFD](../architecture/data-flow.md). Wyjaśnij, gdzie dane przekraczają [granicę zaufania](../architecture/trust-boundaries.md).
3. Na przykładzie powtórzonego zdarzenia pokaż [model STRIDE](../security/threat-model.md), [ryzyko](../security/risk-register.md) i [oczekiwany wynik testu](../testing/test-plan.md).
4. Przedstaw [backlog](backlog.md) i różnicę między próbnym M2 a terminami grupowymi.
5. W PowerShell, w katalogu `F:\workspace\AI-Guard-M2` na `develop` z zainstalowanymi zależnościami requirements.txt, wykonaj `.\.venv\Scripts\python.exe -m poc.isolation_forest`. Wynikiem jest JSON z macierzą pomyłek i metrykami obu metod. Dowody i ograniczenia zawiera [raport audytu](../security/audits/stage-01.md).
6. Aby pokazać Edge w tym samym oknie i katalogu z zainstalowanymi zależnościami z requirements-dev.txt, wykonaj `.\.venv\Scripts\python.exe -E -m pytest -q`. Dla 9a47b60 oczekuj 29 testów i 18 podprzypadków. [Dowody](../evidence/stage-02/verification.md) pokazują różnicę między odpowiedzią 403 dla użytkownika a 200 dla administratora. Zaznacz, że próbę w przeglądarce zaliczono w CI na Linux, a lokalną demonstrację blokuje weryfikacja certyfikatu.

# Stan na 12.12.2026 — etap 2 Edge

M2: fundament pozostaje na main/develop; próbny odbiór 13.12.2026. Gałąź stage-02-auth od develop zawiera implementację Edge, testy, dokumentację i CI. Security Gate etapu 2: oczekuje na rzeczywiste wyniki kontroli; nie scalaj przed ich potwierdzeniem. Kolejny krok: weryfikacja CI, poprawki, retest, raport i dopiero integracja do develop. Cloud i Nginx pozostają planowane.

## Poprzedni stan

# Stan na 11.12.2026 po przygotowaniu M2

Pakiet na 13 grudnia: [lista odbiorowa](docs/management/m2-checklist.md). Architektura, STRIDE, rejestr ryzyka i PoC sa gotowe do proby. Testy i wyniki: [raport](docs/security/audits/stage-01.md). Utworzono develop od main. Kolejny krok po integracji: przeglad autora i proba M2. Daty M3/M4 do uzgodnienia.

## Archiwum przekazania sprzed prac M2

# PROJECT_STATE.md — stan projektu i przekazanie do Work

Data weryfikacji: 11.12.2026 (stan repozytorium przed dodaniem plików przekazania).
Repozytorium: https://github.com/laser10111/AI-Guard
Projekt indywidualny, WSTI, specjalność Cyberbezpieczeństwo i AI.
Próbny odbiór M2: **13.12.2026** (aktualizacja przekazana przez autora; pierwotny harmonogram w PDF zawiera inne daty).

## 1. Bieżący stan
- Aktywny etap: 1 — fundament projektu (v0.0.1); następny krok 1.7: architektura i wykaz komponentów.
- Zdalna gałąź robocza: stage-01-foundation. W chwili weryfikacji była o 2 commity przed main i o 0 za main, przed dodaniem niniejszych plików. Gałąź develop nie została jeszcze ustanowiona w uzgodnionym przepływie pracy.
- Potwierdzono w repozytorium: struktura edge/, cloud/, infrastructure/, tests/, docs/, .github/workflows/ (głównie .gitkeep), .gitignore, .env.example, requirements.txt, docs/management/project-card.md, backlog.md, schedule.md.
- Lokalnie 29.11.2026 autor potwierdził Python 3.13.15, środowisko .venv i ignorowanie .venv/pyvenv.cfg. Ponownie zweryfikuj stan lokalny. Pełne wyniki testów gitignore nie zostały potwierdzone.
- Nie potwierdzono implementacji aplikacji, ML, infrastruktury, PoC, pełnego audytu ani Security Gate. Nie oznaczaj ich jako wykonanych.
- Backlog ma AG-006 jako IN PROGRESS; pliki backlogu i harmonogramu istnieją, ale harmonogram wymaga aktualizacji i sprawdzenia przed oznaczeniem DONE.
- Repozytorium jest publiczne. Nie publikuj materiałów prywatnych. Sprawdź aktualny status, różnice i ewentualne zmiany niezacommitowane przed rozpoczęciem.

## 2. M2 — najbliższy cel
Zgodnie z planem PZBI: diagram architektury, przepływ danych, model zagrożeń, backlog i dowód wykonalności newralgicznego elementu. Dodatkowo projekt dokumentuje granice zaufania, wykaz komponentów, ryzyka, plan testów i audyt fundamentu. Nie trzeba na M2 budować całej aplikacji.
Materiały źródłowe do przekazania w Work (nie publikować automatycznie w repozytorium): WSTI_PZBI_plan_przedmiotu.pdf i WSTI_PZBI_katalog_8_projektow.pdf. Przeczytaj je i odróżniaj oryginalne wymagania od uzgodnień indywidualnych.
Wspólny standard techniczny: dwa logicznie oddzielone środowiska Edge/Cloud, zabezpieczenie transmisji, uwierzytelnianie, kontrola uprawnień, zarządzanie sekretami, logi i ryzyko; więcej niż jedno źródło telemetrii, status i incydent; uzasadniona metoda ML, dane treningowe/testowe, metryki i metoda bazowa; odtwarzalność, repozytorium, testy i ograniczenia.

## 3. Kolejność najbliższych prac
- [ ] Sprawdź lokalny/zdalny stan Git i zapoznaj się z PDF-ami oraz AGENTS.md. Zaktualizuj harmonogram, backlog i dziennik decyzji, zachowując historię i oznaczając terminy wymagające uzgodnienia.
- [ ] AG-007 / AG-010: docs/architecture/architecture.md i components.md. Diagram logiczny Mermaid, komponenty i role, rozmieszczenie, połączenia, uzasadnienie prostego MVP.
- [ ] AG-008 / AG-009: docs/architecture/data-flow.md i trust-boundaries.md. DFD, klasy danych, źródła telemetrii, granice zaufania, kanały i uwierzytelnianie; nie przesyłaj haseł ani tokenów w logach.
- [ ] AG-011 / AG-012: docs/security/threat-model.md (STRIDE) oraz risk-register.md. Powiąż zagrożenia z przepływami/komponentami, kontrolami i planem testów. Oznacz planowane zabezpieczenia.
- [ ] AG-013: docs/testing/test-plan.md. Zaplanuj testy funkcjonalne, integracyjne, bezpieczeństwa i ML; ustal identyfikatory i oczekiwane wyniki.
- [ ] Dowód wykonalności (dodaj zadanie do backlogu): niewielki, powtarzalny PoC Isolation Forest na syntetycznych zdarzeniach i porównanie z prostą regułą. Oddziel trening od testów, zapisz rzeczywiste metryki, wersje zależności i ograniczenia. PoC nie jest docelowym modelem ani wdrożonym systemem. Umieść w dedykowanym katalogu po uzasadnieniu.
- [ ] AG-004 / AG-014 / AG-015: audyt fundamentu (.gitignore, sekrety, zależności PoC, STRIDE, przepływy, testy), poprawki i retest. Raport docs/security/audits/stage-01.md, wyniki i dowody bez prywatnych danych.
- [ ] Zweryfikuj kompletność M2, zaktualizuj backlog, PROJECT_STATE.md i dokumentację. Po Security Gate można zintegrować do develop zgodnie z AGENTS.md; main pozostaje bez zmian do decyzji autora.

## 4. Terminy
13.12.2026 — próbny M2 według autora.
Pierwotny plan uczelni: M1 16.10.2026, M2 27.11.2026, M3 11.12.2026 (środowisko, end-to-end), M4 12.12.2026 (ML, alert, metryki), M5 15.01.2027 (testy), M6 16.01.2027 (audyt techniczny), M7 31.01.2027 (obrona).
Daty M3/M4 kolidują z nowym próbnym M2; nie zakładaj nowych terminów bez informacji od prowadzącego. Pierwotne daty etapów w schedule.md są już częściowo nieaktualne. Priorytet: M2 i późniejsza aktualizacja planu, bez fikcyjnego postępu. Formalna akceptacja indywidualnej realizacji oraz nowych terminów powinna być potwierdzona przez autora/prowadzącego; nie jest zweryfikowana w repozytorium.

## 5. Dalej po M2
Etapy 2–8 zgodnie z backlogiem i AGENTS.md: Edge, Cloud, reguły, ML, dashboard, infrastruktura/DevSecOps, finał. Każdy etap kończy się rzeczywistym audytem i dokumentacją.
Przed pracą z agentem skonfiguruj izolowane środowisko testowe i gałąź develop; nie utożsamiaj jej z izolacją wykonania. Nie udzielaj agentowi dostępu do realnych danych ani całego dysku. Autor zatwierdza main.

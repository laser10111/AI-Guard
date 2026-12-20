# Backlog projektu – AI Guard

## 1. Organizacja pracy

Projekt realizowany jest indywidualnie. Autor odpowiada za architekturę, implementację, infrastrukturę, cyberbezpieczeństwo, Machine Learning oraz dokumentację.

Każdy etap realizowany jest na osobnej gałęzi Git.

### Statusy zadań

- TODO – oczekuje na realizację.
- IN PROGRESS – w trakcie realizacji.
- AUDIT – w trakcie audytu bezpieczeństwa.
- FIX – wymaga poprawek.
- RETEST – ponowna weryfikacja.
- DONE – zakończone.

### Priorytety

- P0 – wymagane do ukończenia MVP.
- P1 – istotne rozszerzenie.
- P2 – funkcjonalność opcjonalna.

## 2. Etap 1 – Fundament projektu

Gałąź: `stage-01-foundation`

| ID | Zadanie | Priorytet | Status |
|---|---|---|---|
| AG-001 | Utworzenie repozytorium | P0 | DONE |
| AG-002 | Przygotowanie struktury katalogów | P0 | DONE |
| AG-003 | Konfiguracja środowiska Python | P0 | DONE |
| AG-004 | Konfiguracja .gitignore | P0 | DONE |
| AG-005 | Przygotowanie karty projektu | P0 | DONE |
| AG-006 | Przygotowanie backlogu i harmonogramu | P0 | DONE |
| AG-007 | Diagram architektury | P0 | DONE |
| AG-008 | Diagram przepływu danych | P0 | DONE |
| AG-009 | Określenie granic zaufania | P0 | DONE |
| AG-010 | Wykaz komponentów | P0 | DONE |
| AG-011 | Model zagrożeń STRIDE | P0 | DONE |
| AG-012 | Rejestr ryzyka | P0 | DONE |
| AG-013 | Plan testów | P0 | DONE |
| AG-014 | Audyt bezpieczeństwa | P0 | DONE |
| AG-015 | Poprawki i ponowny audyt | P0 | DONE |
| AG-077 | PoC Isolation Forest i porownanie z regulami | P0 | DONE |

## 3. Etap 2 – System logowania Edge

Gałąź: `stage-02-auth`

| ID | Zadanie | Priorytet | Status |
|---|---|---|---|
| AG-016 | Implementacja aplikacji FastAPI | P0 | DONE |
| AG-017 | Baza użytkowników SQLite | P0 | DONE |
| AG-018 | Formularz logowania | P0 | DONE |
| AG-019 | Hashowanie haseł Argon2id | P0 | DONE |
| AG-020 | Zarządzanie sesjami | P0 | DONE |
| AG-021 | Kontrola uprawnień RBAC | P0 | DONE |
| AG-022 | Rejestrowanie zdarzeń logowania | P0 | DONE |
| AG-023 | Ochrona przed brute force | P0 | DONE |
| AG-024 | Testy funkcjonalne | P0 | DONE |
| AG-025 | Audyt, poprawki i retest | P0 | DONE |

AG-024 i AG-025 zaliczono w CI na `develop`. Lokalnie odtworzono testy i audyt pakietów.
Do pokazu na PC pozostaje potwierdzenie certyfikatu HTTPS i próba w przeglądarce
([E11](../testing/findings.md), BLOCKED). [Porównanie z CI](../evidence/stage-02/verification.md).

## 4. Etap 3 – Centralny serwer Cloud

Gałąź: `stage-03-cloud`

| ID | Zadanie | Priorytet | Status |
|---|---|---|---|
| AG-026 | Implementacja centralnego API | P0 | DONE |
| AG-027 | Centralna baza zdarzeń | P0 | DONE |
| AG-028 | Uwierzytelnianie usług | P0 | DONE |
| AG-029 | Szyfrowanie transmisji | P0 | DONE |
| AG-030 | Walidacja zdarzeń | P0 | DONE |
| AG-031 | Integracja Edge–Cloud | P0 | DONE |
| AG-032 | Integracja logów reverse proxy | P0 | DONE |
| AG-033 | Testy integracyjne | P0 | DONE |
| AG-034 | Audyt, poprawki i retest | P0 | DONE |

[Weryfikacja AG-026–034](../evidence/stage-03/verification.md) obejmuje pokaz lokalny i TLS z Nginx na Linuxie.
Połączenie sieciowe na Windows Work pozostaje ograniczone przez błąd weryfikacji certyfikatu.

## Etap 3.1 – wzmocnienie monitoringu v0.2.1

Gałąź `stage-03-hardening`, baza 76a89f9. Zakres przed detekcją.

| ID | Zadanie | Priorytet | Status |
|---|---|---|---|
| AG-078 | Izolacja klienta za proxy i budżety prób | P0 | DONE |
| AG-079 | Kwarantanna, ponowienia i rotacja logu | P0 | DONE |
| AG-080 | Kontrakt telemetrii przed detekcją | P0 | DONE |
| AG-081 | Trwałość, konfiguracja, regresja, weryfikacja CI | P1 | DONE |
| AG-082 | Weryfikacja założeń i protokół przyszłego eksperymentu | P1 | DONE |

[Rejestr audytu 3.1](../security/audits/stage-03-hardening.md) · [dowody](../evidence/stage-03-hardening/verification.md). AG-082 kończy wyłącznie [plan eksperymentu](../machine-learning/experiment-plan.md). Wykonanie H37–40 należy do etapu 5.

## 5. Etap 4 – Klasyczna detekcja zagrożeń

Gałąź: `stage-04-detection`

| ID | Zadanie | Priorytet | Status |
|---|---|---|---|
| AG-035 | Detekcja wielokrotnych nieudanych logowań | P0 | DONE |
| AG-036 | Detekcja nietypowych godzin logowania | P0 | DONE |
| AG-037 | Detekcja nietypowej częstotliwości logowań | P0 | DONE |
| AG-038 | Generowanie alertów | P0 | DONE |
| AG-039 | Testy reguł detekcji | P0 | DONE |
| AG-040 | Audyt, poprawki i retest | P0 | DONE |

[Audyt AG-040](../security/audits/stage-04.md) · [Wyniki AG-039 i pokaz](../evidence/stage-04/verification.md). Wdrożono reguły bez automatycznych blokad.

## 6. Etap 5 – Machine Learning

Gałąź: `stage-05-ml`

| ID | Zadanie | Priorytet | Status |
|---|---|---|---|
| AG-041 | Generator danych syntetycznych | P0 | DONE |
| AG-042 | Przygotowanie cech wejściowych | P0 | DONE |
| AG-043 | Podział danych treningowych i testowych | P0 | DONE |
| AG-044 | Trening Isolation Forest | P0 | DONE |
| AG-045 | Integracja modelu z API | P0 | DONE |
| AG-046 | Pomiar metryk jakości | P0 | DONE |
| AG-047 | Porównanie ML z klasycznymi regułami | P0 | DONE |
| AG-048 | Dokumentacja danych i modelu | P0 | DONE |
| AG-049 | Audyt, poprawki i retest | P0 | DONE |

[Porównanie offline](../machine-learning/ml-evaluation.md) zakończono. [Obserwator AG-045](../machine-learning/shadow.md) i [audyt AG-049](../security/audits/stage-05.md) zakończone w zakresie laboratoryjnym.

## 7. Etap 6 – Dashboard administratora

Gałąź: `stage-06-dashboard`

| ID | Zadanie | Priorytet | Status |
|---|---|---|---|
| AG-050 | Panel administratora | P0 | IN PROGRESS |
| AG-051 | Lista zdarzeń logowania | P0 | IN PROGRESS |
| AG-052 | Lista alertów bezpieczeństwa | P0 | IN PROGRESS |
| AG-053 | Wizualizacja statystyk | P0 | IN PROGRESS |
| AG-054 | Prezentacja wyników ML | P0 | IN PROGRESS |
| AG-055 | Filtrowanie zdarzeń | P1 | IN PROGRESS |
| AG-056 | Eksport raportów | P2 | IN PROGRESS |
| AG-057 | Audyt, poprawki i retest | P0 | IN PROGRESS |

## 8. Etap 7 – Infrastruktura i DevSecOps

Gałąź: `stage-07-devsecops`

| ID | Zadanie | Priorytet | Status |
|---|---|---|---|
| AG-058 | Konteneryzacja aplikacji | P0 | TODO |
| AG-059 | Konfiguracja Docker Compose | P0 | TODO |
| AG-060 | Segmentacja sieci | P0 | TODO |
| AG-061 | Konfiguracja Nginx i TLS | P0 | TODO |
| AG-062 | Zarządzanie sekretami | P0 | TODO |
| AG-063 | Automatyzacja testów GitHub Actions | P0 | TODO |
| AG-064 | Automatyzacja SAST i SCA | P0 | TODO |
| AG-065 | Skanowanie obrazów kontenerów | P0 | TODO |
| AG-066 | Audyt, poprawki i retest | P0 | TODO |
| AG-083 | Retencja logów, sygnałów, alertów, Cloud i DLQ, alarm pojemności i luk rotacji, odtwarzanie i ochrona integralności archiwum | P1 | TODO |
| AG-084 | Oddzielne tożsamości usług i klucze, rotacja, test NAT, zegara, blokad SQLite oraz limitów wielu procesów | P1 | TODO |
| AG-085 | Zależności z hashami dla obu systemów, audyt wersji przechodnich oraz porównanie skanowania wsadowego historii | P1 | TODO |

## 9. Etap 8 – Audyt końcowy i wydanie

Gałąź: `stage-08-final`

| ID | Zadanie | Priorytet | Status |
|---|---|---|---|
| AG-067 | Pełny audyt bezpieczeństwa | P0 | TODO |
| AG-068 | Testy end-to-end | P0 | TODO |
| AG-069 | Testy regresji | P0 | TODO |
| AG-070 | Usunięcie wykrytych podatności | P0 | TODO |
| AG-071 | Ponowny audyt | P0 | TODO |
| AG-072 | Weryfikacja kompletności dokumentacji | P0 | TODO |
| AG-073 | Instrukcja odtworzenia środowiska | P0 | TODO |
| AG-074 | Deklaracja indywidualnego wkładu | P0 | TODO |
| AG-075 | Przygotowanie prezentacji | P0 | TODO |
| AG-076 | Wydanie v1.0.0 | P0 | TODO |

## 10. Definition of Done

Warunki zakończenia każdego etapu:

- [ ] Zrealizowano wymagane zadania.
- [ ] Przeprowadzono testy funkcjonalne.
- [ ] Przeprowadzono audyt bezpieczeństwa.
- [ ] Udokumentowano wykryte podatności.
- [ ] Usunięto podatności wysokie i krytyczne.
- [ ] Przeprowadzono ponowny audyt.
- [ ] Zaktualizowano model zagrożeń i rejestr ryzyka.
- [ ] Zapisano materiały dowodowe.
- [ ] Zaktualizowano dokumentację techniczną.
- [ ] Zaktualizowano backlog.
- [ ] Zweryfikowano zmiany przed scaleniem z main.

## 11. Zarządzanie zmianami

Backlog jest dokumentem aktualizowanym podczas realizacji projektu. Nowe zadania otrzymują unikalne identyfikatory. Podatności wykryte podczas audytów są rejestrowane w dokumentacji bezpieczeństwa i powiązane z odpowiednimi zadaniami oraz commitami.

Podstawowe zabezpieczenia są implementowane od początku projektu. Etap infrastrukturalny służy ich rozszerzeniu, integracji i automatyzacji.

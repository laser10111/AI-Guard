# Harmonogram projektu – AI Guard

## 1. Informacje podstawowe

- Rozpoczęcie realizacji: 29.11.2026
- Planowane zakończenie: 31.01.2027
- Tryb realizacji: indywidualny
- Odpowiedzialność za wszystkie etapy: autor projektu

12.12.2026 — weryfikacja Edge v0.1.0 i retest AG-025. Próbny M2 do 13.12.2026. Daty M3/M4 wymagają potwierdzenia. Poniżej zachowano pierwotny harmonogram.

## 2. Harmonogram etapów

| Etap | Rozpoczęcie | Zakończenie | Wersja |
|---|---|---|---|
| 1. Fundament projektu | 29.11.2026 | 01.12.2026 | v0.0.1 |
| 2. System logowania Edge | 02.12.2026 | 05.12.2026 | v0.1.0 |
| 3. Centralny serwer Cloud | 06.12.2026 | 09.12.2026 | v0.2.0 |
| 4. Klasyczna detekcja | 10.12.2026 | 10.12.2026 | v0.3.0 |
| 5. Machine Learning | 11.12.2026 | 12.12.2026 | v0.4.0 |
| 6. Dashboard administratora | 12.12.2026 | 19.12.2026 | v0.5.0 |
| 7. Infrastruktura i DevSecOps | 20.12.2026 | 12.01.2027 | v0.9.0 |
| 8. Audyt końcowy i wydanie | 13.01.2027 | 29.01.2027 | v1.0.0 |

## 3. Kamienie milowe przedmiotu

| ID | Termin | Oczekiwany rezultat |
|---|---|---|
| M1 | 16.10.2026 | Organizacja projektu i repozytorium |
| M2 | 27.11.2026 | Architektura, model zagrożeń i backlog |
| M3 | 11.12.2026 | Działające środowisko i przepływ end-to-end |
| M4 | 12.12.2026 | Działająca analityka AI/ML, alerty i metryki |
| M5 | 15.01.2027 | Wyniki testów i lista poprawek |
| M6 | 16.01.2027 | Audyt techniczny i odbiór prototypu |
| M7 | 31.01.2027 | Finalne repozytorium, dokumentacja i obrona |

Terminy M1 i M2 poprzedzają rozpoczęcie indywidualnej realizacji projektu AI Guard. Pakiet M2 przygotowano 11.12.2026. Indywidualny harmonogram wymaga uzgodnienia z prowadzącym.

## 4. Cykl realizacji etapu

1. Planowanie.
2. Implementacja.
3. Testy funkcjonalne.
4. Audyt bezpieczeństwa.
5. Działania korygujące.
6. Ponowny audyt.
7. Aktualizacja dokumentacji.
8. Weryfikacja Security Gate.
9. Integracja do develop po audycie. Wydanie na main wymaga zgody autora.

## 5. Zarządzanie harmonogramem

Harmonogram może być aktualizowany w przypadku wykrycia podatności, problemów integracyjnych lub konieczności rozszerzenia testów.

Priorytetem jest poprawność i bezpieczeństwo działającego MVP. Funkcjonalności opcjonalne mogą zostać pominięte w przypadku ograniczeń czasowych.

Dokumentacja i materiały dowodowe są przygotowywane równolegle z implementacją.

## Wykonanie 13.12.2026

Etap 3 v0.2.0 zrealizowano i sprawdzono 13 grudnia. Integracja laboratoryjna obejmuje
przepływ Edge–Nginx–Cloud. To dowód techniczny do M3. Formalny odbiór i indywidualne
terminy M3/M4 wymagają potwierdzenia. Daty w tabeli pozostają planem pierwotnym.
Etap 4 oczekuje na decyzję autora.

## Aktualizacja 15.12.2026

14–15.12.2026 · etap 3.1 v0.2.1 między monitoringiem a detekcją. Zakres AG-078–082 obejmuje poprawki, retest i protokół przyszłej oceny ML. Prezentacja etapów 4–5 przypada 16.01.2027 według autora. Proponowane punkty kontroli po osobnej decyzji o starcie to scenariusze i wyniki reguł do 29.12, zamrożenie eksperymentu do 07.01, niezależna ocena i próba prezentacji do 14.01. Daty robocze nie zmieniają terminów prowadzącego. AG-083–085 zaplanowano na etap 7 przed stałym uruchomieniem.

## Etap 4 · 15.12.2026

Rozpoczęto AG-035–040 od develop dfad51b. Wersja v0.3.0 obejmuje reguły, zapis i lokalny pokaz alertów, testy oraz audyt. Prezentacja etapów 4–5 przypada 16.01.2027. Odrębna decyzja autora uruchomi etap 5.

## Etap 5 · 15.12.2026

Przeprowadzono niezależny test syntetyczny po zamrożeniu protokołu. [Wynik do prezentacji 16.01.2027](../machine-learning/ml-evaluation.md). Otwarte pozostają decyzja o roli modelu w API oraz audyt integracji. Nie zmieniono daty prezentacji.

## 17.12.2026 · AG-045, AG-049

Zintegrowano opcjonalną ocenę modelu w tle. [Pokaz](../machine-learning/shadow.md) i wyniki porównania są gotowe do przećwiczenia przed 16.01.2027. Etap 6 pozostaje poza zakresem.

## 20.12.2026 · etap 6

Przygotowano wersję do przeglądu z gałęzi stage-06-dashboard i zestaw danych kontrolnych. Kolejny krok to konsolidacja uwag audytorów, poprawki i ponowna weryfikacja przed integracją. Data prezentacji etapów 4–5 pozostaje 16.01.2027.

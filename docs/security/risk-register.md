# Rejestr ryzyka — AG-012

Ocena wstępna to iloczyn prawdopodobieństwa i wpływu w skali 1–3. Wyniki 1–2 są niskie, 3–4 średnie, 6–9 wysokie. Autor aktualizuje ocenę po teście kontroli.

| Ryzyko | P × W | Ograniczenie i dowód | Stan |
|---|---|---|---|
| Kradzież sesji lub odczyt cudzych alertów | 2 × 3 | Oddzielne tożsamości, TLS i sprawdzanie roli, testy AUTH i UI | Etapy 2, 6 |
| Fałszywe lub powtórzone logi | 2 × 3 | Token przypisany do źródła i deduplikacja, testy API | Etap 3 |
| Dane robocze w publicznym Git | 2 × 3 | Reguły ignorowania plików SQLite i sekretów, przegląd zmian | Retest reguł zaliczony, pozostaje ryzyko ręcznego dodania |
| Przeciek informacji z testu do modelu | 2 × 3 | Rozłączne zbiory i próg kalibrowany oddzielnie | Test podziału wykonany, test modelu w CI |
| Fałszywe alarmy na zmianie nocnej | 3 × 2 | Pomiar FPR oraz wyniki dla legalnych nocnych logowań | PoC, dalsza ocena w etapie 5 |
| Zapis bezpośrednio na main | 2 × 3 | Przegląd przed integracją, decyzja autora o ochronie gałęzi | Brak technicznej ochrony podczas przeglądu |
| Brak zgodności terminów z planem grupowym | 2 × 2 | Autor potwierdza indywidualny zakres i daty M3/M4 z prowadzącym | Otwarte |


## Ryzyka pozostałe etapu 2
| Ryzyko | P × W | Ograniczenie | Stan |
|---|---|---|---|
| Lokalny użytkownik systemu ma dostęp do bazy | 2 × 3 | Dedykowany katalog, uprawnienia pliku, ACL Windows do sprawdzenia | Ograniczenie lab |
| Stałe okno limitu / blokowanie konta przez inne osoby | 2 × 2 | Limity globalne i peer; dalsza ewaluacja z proxy | Otwarte |
| Zapełnienie kolejki bez eksportera | 2 × 2 | Odmowa 503 bez cichej utraty, ACK i retencja w etapie 3 | Otwarte |
| Niewidoczne próby odrzucone przed weryfikacją | 2 × 2 | Udokumentowany zakres telemetrii, liczniki i proxy w etapie 3 | Otwarte |
| Certyfikat samopodpisany | 2 × 2 | Jawna weryfikacja konkretnego certyfikatu, loopback | Lab |

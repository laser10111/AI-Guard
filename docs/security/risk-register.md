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
| Lokalny użytkownik systemu ma dostęp do bazy | 2 × 3 | Prywatny --lab i kontrola ACL przed generowaniem klucza | Wymagany prywatny katalog na PC |
| Czasowe blokowanie konta przez inne osoby | 2 × 2 | Ruchome limity konta, adresu i całej aplikacji | Otwarte |
| Zapełnienie kolejki bez eksportera | 2 × 2 | Odmowa 503 bez cichej utraty, ACK i retencja w etapie 3 | Otwarte |
| Niewidoczne próby odrzucone przed weryfikacją | 2 × 2 | Udokumentowany zakres telemetrii, liczniki i proxy w etapie 3 | Otwarte |
| Certyfikat samopodpisany | 2 × 2 | Jawna weryfikacja konkretnego certyfikatu, loopback | Lab |
| Przejęcie aktywnego ciasteczka | 1 × 3 | TLS, 30 min, unieważnienie po zmianie roli i hasła | Pozostaje ryzyko na przejętym urządzeniu |
| Poprawna składniowo podmiana wpisu SQLite | 1 × 3 | Kontrola dostępu do pliku, walidacja F05 | Brak podpisu zdarzeń |
| Powolne połączenie przed dotarciem do formularza | 1 × 2 | Loopback, limit połączeń Uvicorn | Brak testu długotrwałego obciążenia |

## Etap 3 · ponowna ocena

| Ryzyko | P × W | Ograniczenie | Stan |
|---|---|---|---|
| C01 · powtórzenie z innym ID | 1 × 2 | Unikalność w bazie i retest 409 | Poprawione |
| Przejęcie tokenów lub plików | 2 × 3 | Prywatny katalog i krótki czas życia, plan rozdzielenia uprawnień | Otwarte w laboratorium |
| Uszkodzona lub stara paczka blokuje źródło | 2 × 2 | Widoczny błąd, ręczna analiza, niezależne kolejki | Otwarte |
| Zapełnienie dysku lub pominięcie wpisu HTTP | 2 × 2 | Jednorazowe środowisko, ograniczone kolejki. Brak rotacji i retencji Cloud | Otwarte |
| E11 · TLS na PC | 2 × 2 | Połączenie przerwane, dowód TLS na Linuxie, lokalne ASGI | BLOCKED na PC |

## Ocena po 3.1 · 15.12.2026

Poniższe wpisy aktualizują ocenę etapu 3 dla laboratoryjnego MVP. Właścicielem ryzyk jest autor projektu.

| Obszar | P × W | Stan i dalsze działanie |
|---|---|---|
| Pojedynczy błędny rekord H17–19 | 1 × 2 | Naprawiono dla sprawdzonych klas. Uszkodzenie całej bazy wymaga odtworzenia. |
| Dysk, długi brak dostępu, rotacja H20–23, H27, H35 | 2 × 2 | Ograniczony bufor i trwała kwarantanna. AG-083 przed trwałym wdrożeniem. |
| NAT, globalny budżet, zegar, wiele procesów H01–04, H08, H11 | 2 × 2 | Jeden proces na usługę, ograniczenia ruchu. AG-084 przed skalowaniem. |
| Przejęcie katalogu, tokenów i klucza pseudonimów H25 | 1 × 3 | Prywatne ACL i krótka sesja laboratorium. Rozdzielić właścicieli i rotację w AG-084. |
| Zależności i wzrost historii H32–33 | 2 × 1 | CI i jawne wersje. AG-085 obejmuje hashe i kontrolę czasu skanowania. |
| Stronnicze dane PoC H37–40 | 2 × 2 | Wyniki historyczne, nowy protokół AG-082 przed etapem 5. |
| E11 Windows Work | 2 × 2 | Lokalny HTTPS nadal BLOCKED na podstawie wcześniejszej próby. Pokaz ASGI i osobne testy CI. |

## Ocena etapu 4

| Ryzyko resztkowe | P × W | Właściciel i decyzja |
|---|---|---|
| Wspólny NAT lub praca na nocnej zmianie zawyża liczbę sygnałów | 2 × 2 | Autor, etapy 5 i 7. Brak automatycznej blokady, kalibracja na osobnych danych. |
| Ciche lub rozproszone anomalie nie przekraczają progu | 2 × 2 | Autor, etap 5. Zmierzyć Recall z uwzględnieniem braków telemetrii. |
| Wysoki napływ z jednego klienta wydłuża transakcję i zwiększa bazę | 2 × 2 | Autor, AG-083–084. Limity wejścia i indeksy, retencja i pomiary przed trwałym wdrożeniem. |
| Wiele sygnałów w jednym incydencie | 2 × 1 | Autor, etap 6. Wyciszenie na regułę i zakres, widok nie określa liczby napastników. |

## Pomiar offline · 15.12.2026

| Ryzyko | Ocena | Postępowanie |
|---|---|---|
| ML-01. Niska wykrywalność krótkich serii i brak ciągłości klienta | 3 × 2 | Autor, etap 5. Ograniczyć wnioski do eksperymentu, zbadać historię z minimalizacją danych w nowym teście. |
| ML-02. Nadmiar alarmów przy NAT oraz różnice rozkładu danych | 2 × 2 | Autor, AG-045. Zachować rozdzielenie alarmów i blokad, oceniać podgrupy. |
| ML-03. Zmienione dane lub model | 1 × 3 | Autor, AG-049. Brak importu modelu. Przed API zweryfikować pochodzenie artefaktu, koszty obliczeń i zachowanie w razie awarii. |

## 17.12.2026 · pozostałe ryzyko po AG-045

ML-01 i ML-02 pozostają ograniczeniami jakości. ML-03 ograniczono przez kontrolę protokołu, źródeł, wersji i treningu oraz brak importu modelu. Ryzyko pominięcia okna po przeciążeniu, restarcie, rozbieżności zegarów lub w trakcie zapisu wynosi 2 × 2. W labie akceptujemy niepełną statystykę przy zachowaniu niezależnych alertów reguł. Autor sprawdzi retencję, izolację usług, opóźnienia i odtwarzanie w AG-083–085 przed trwałym wdrożeniem.

## 20.12.2026 · etap 6

| ID | Ryzyko | Ocena | Właściciel i postępowanie |
|---|---|---|---|
| UI-01 | Wspólny limit pojedynczego panelu może powodować 429 dla innego operatora | 2 × 2 | Autor, etap 7. Zachować loopback i ograniczyć dostęp do hosta. Osobne limity przed rozszerzeniem dostępu. |
| UI-02 | Dziennik audytu rośnie i może być zmieniony przez operatora systemu | 2 × 2 | Autor, AG-083–084. Retencja, uprawnienia procesów i ochrona archiwum. |
| UI-03 | Przypisanie historii ML do aktualnego ruchu i ujawnienie statystyki przy pojedynczym kliencie | 2 × 1 | Autor, panel tylko dla administratora, jawne etykiety, brak wskazań per osoba. |
| UI-04 | Lokalna weryfikacja certyfikatu niedostępna | 2 × 2 | Autor, E11. Nie używać wyjątku TLS. Test sieci w izolowanym CI, lokalne testy w pamięci. |

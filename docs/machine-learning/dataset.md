# Dane porównania AG-041–043

15.12.2026 · Zamrożenie przed testem. [Plan AG-082](experiment-plan.md) · [Parametry i skróty](../evidence/stage-05/protocol.json)

Jednostką jest jedna niezależna syntetyczna sesja klienta w pięciominutowym przedziale UTC. Plan obejmuje 288 okien na dobę. Każde ma odrębne pseudonimy. Jedna etykieta dodatnia oznacza jeden incydent w tym oknie. Nie próbujemy odtworzyć ciągłego ruchu konkretnego serwera.

| Zbiór | Początek w 2025 r. | Dni | Okna | Ziarno | Zastosowanie |
|---|---|---:|---:|---:|---|
| Trening | 1 stycznia | 42 | 12 096 | 381527 | Tylko normalny ruch z co najmniej jedną obserwacją |
| Kalibracja | 1 kwietnia | 28 | 8 064 | 520139 | Wybór progów, 413 incydentów |
| Test | 1 sierpnia | 56 | 16 128 | 917633 | Wyłącznie pomiar po zamrożeniu |

W kalibracji i teście prawdopodobieństwo incydentu wynosi 5% niezależnie od godziny. Wśród incydentów zakładamy 40% powtarzanych błędów wobec jednego celu, 35% serii dotyczących wielu kont i 25% krótkich, niejednoznacznych serii. Nazwy scenariuszy i etykiety są dostępne do oceny, nigdy jako cechy. Próby dotyczą wyłącznie fikcyjnych indeksów kont i decyzji, bez poświadczeń ani ruchu sieciowego.

Zwykły ruch obejmuje pomyłki, zapomnienie hasła, rezygnację i sukcesy, także nocą. Szansa na wspólny adres to 22% w dni robocze od 07 do 19 UTC i 5,5% w pozostałe godziny. W scenariuszu wielu celów przypada jedna lub dwie próby na cel, z prawdopodobieństwem sukcesu 2,5% przed ograniczeniami. Dane zawierają nieznane cele jako nierozróżnialne pseudonimy. Jest to założenie symulacji, nie pomiar rozkładu ruchu użytkowników.

## Od zamiaru do obserwacji

- 2,5% prób losowo pozostaje tylko po stronie proxy. To uproszczona utrata widoczności konta, a nie symulacja dokładnego algorytmu Nginx. Dla jednego adresu i sekwencyjnych operacji Edge modelujemy limity 5 błędów dla pary i 10 dla adresu. Limit globalny nie jest tu osiągalny. Sukces nie zużywa budżetu.
- Zdarzenia spełniają kontrakt F05 v2. Modelujemy 0,3% kwarantanny, 1,5% ponownych dostaw, 1,2% niedostępnych okien oraz pozostałe opóźnienia 2, 12 lub 150 s z wagami 94/5/1. Znane duplikaty nie zwiększają liczników. Obserwacja po końcu okna nie jest dostępna przy decyzji. Nie przypisujemy proxy celu na podstawie samego HTTP.
- Pełny wynik zachowuje wszystkie incydenty w mianowniku. Gdy nie widać żadnego ich zdarzenia, liczymy brak wykrycia, nawet jeśli zostało tło z tego samego adresu. Raport osobno pokazuje wyniki dla widocznych okien oraz liczbę niezwiązanych alarmów. Do kosztu dziennego wchodzą wszystkie alarmy.
- Testy obejmują porównanie symulowanych ograniczeń z Edge, eksport do Cloud, brak podwójnego liczenia, opóźnienie i kwarantannę. Pierwszą dobę kalibracji odtworzono w Ledger i porównano liczbę klientów z alertem z progami v0.3.0. Nie jest to walidacja całej topologii sieciowej.

Wnioski będą zależeć od założonych proporcji. Nie modelujemy długich kampanii, trwałej historii klienta, grup zależnych między oknami ani awarii całej sieci. Równe profile liczbowe w różnych częściach danych są naturalne. Rozdzielone są tożsamości, zdarzenia i okresy.

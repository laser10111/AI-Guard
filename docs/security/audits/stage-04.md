# Audyt etapu 4 · klasyczna detekcja v0.3.0

15.12.2026 · AG-035–040 · od `develop` dfad51b do kodu [82a7cca](https://github.com/laser10111/AI-Guard/commit/82a7cca9063e7080ad286ad799929459ddca31d7). [Pomiary i scenariusz](../../evidence/stage-04/verification.md) · [wcześniejszy audyt](stage-03-hardening.md).

## Założenia i progi rules-1

Przyjęto jawne progi laboratoryjne przed oceną ML. Wspólny zakres to pojedynczy pseudonim klienta i ruchome pięć minut według czasu wystąpienia. Wartość priorytetu 3 oznacza pierwszeństwo sprawdzenia. Alert nie rozstrzyga intencji i nie wywołuje blokady.

| Kod i etykieta | Minimalny warunek | Priorytet | Interpretacja |
|---|---|---|---|
| repeated · Jedno konto | 5 błędów hasła dotyczących tego samego pseudonimu celu | 3 | Powtarzanie prób lub problem właściciela z dostępem. Próg osiągalny przed blokadą pary przez Edge. |
| spread · Wiele kont | Błędy dla 5 różnych pseudonimów celów | 3 | Wzorzec zgodny m.in. z password spraying. Nie wiemy, czy hasło było wspólne. |
| night · Nocna seria | 3 błędy w przedziale od 00 włącznie do 06 wyłącznie UTC | 2 | Sama noc ani pojedyncze poprawne logowanie nie są przesłanką alarmu. |
| volume · Duży ruch | 10 decyzji logowania, w tym sukcesy, błędy i ograniczenia Edge | 1 | Wzrost ruchu wymaga kontekstu. Blokada nie świadczy o weryfikacji błędnego hasła. |

## Kontrole i retest

| Obszar | Metoda i wynik |
|---|---|
| Wstrzyknięcie treści | F05 wymaga kanonicznych UUID i zamkniętego zestawu wartości. Zmienione pola z dodatkową linią dały 400. Brak znacznika w pliku bazy. Widok generuje opis ze słownika i czasu UTC. |
| Wiarygodność liczenia | Decyzje Edge v2 są jedynym wejściem. HTTP jest dowodem towarzyszącym. Sprawdzono mieszanie klientów, powtarzające się cele, pominięcie v1 i odzyskiwania oraz oddzielenie 429. |
| Czas i opóźnienie | Testy obejmują granicę co do mikrosekundy i spóźniony środkowy rekord. Kolektor tworzy alert dopiero po przyjęciu wszystkich dowodów. Poza oknem świeżości nadal obowiązuje 422. |
| Powtórzenie i przeciążenie | Równoległe duplikaty oraz ponowienie po otwarciu bazy nie zwiększają liczników. W 1000 wpisach jednej nocnej serii powstały trzy alarmy różnych reguł. Jeden alert mieści do dziesięciu ID. Osobno pozostaje koszt skanowania gęstych przedziałów. |
| Poufność | Brak publicznego odczytu alertów. Dostęp w oknie po autoryzacji i sprawdzeniu roli. Podgląd nie zwraca pseudonimów ani surowych zdarzeń. |
| Integralność | D4-01, ryzyko średnie. W pierwszej wersji sztuczny błąd zapisu alertu zwrócił 409. Przeniesienie prawidłowej decyzji do DLQ mogło przerwać detekcję. Po zawężeniu 409 do konfliktu identyfikatorów test potwierdza 503, brak ACK, wycofanie całej paczki i pojedynczy wynik po ponowieniu. |

Weryfikacja obejmowała przegląd zmian w Cloud, Tkinter i obsłudze błędów eksportu, testy celowane, regresję oraz CI. Nie prowadzono prób na obcych systemach. Nie zmieniano globalnego zaufania TLS ani ochrony hosta.

## Granice oceny

- Wyciszenie sprawdza istniejący alert tej samej wersji, reguły i klienta, a przy repeated także celu. Jeśli końce dowodów dzieli mniej niż 300 sekund, następny sygnał tej reguły nie tworzy duplikatu. Pozostają wszystkie zdarzenia. Inne reguły mogą sygnalizować tę samą serię. Kolejność dostaw może wpłynąć na skład pierwszego utrwalonego dowodu.
- Starsze dane z bazy v0.2.1 są czytelne i nie są przeliczane automatycznie. Po aktualizacji pierwsze okno może być niepełne. Błędy proxy bez decyzji Edge nie identyfikują konta. Pseudonim klienta może obejmować wiele osób korzystających z jednego adresu.
- Wymagany jest wiarygodny zegar i kontrola dostępu do plików. Powiększanie tabel i długość transakcji przy ciągłym obciążeniu obejmują AG-083–084. Nie badano ruchu produkcyjnego ani nie oszacowano Precision, Recall, F1 lub FPR na końcowym teście. To odrębne zadanie etapu 5.

## Security Gate

**PASS dla laboratoryjnego kodu 82a7cca.** Oba zadania CI zaliczone. D4-01 poprawiono i zweryfikowano. W zakresie kontroli nie stwierdzono nierozwiązanych ustaleń wysokich lub krytycznych ani ujawnienia sekretów. Lokalna pełna regresja i pip-audit pozostają BLOCKED. Ocena dotyczy zestawów sprawdzonych w CI. Przed integracją wymagane są zielone kontrole dla końcowego PR do develop.

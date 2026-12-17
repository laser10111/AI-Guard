# Tryb obserwacyjny Cloud · AG-045

**Co daje ta funkcja?** Operator może sprawdzić, ile okien logowania model uznał za nietypowe, bez zmiany uprawnień użytkowników i bez nowych alarmów. [Porównanie](ml-evaluation.md) nie wykazało przewagi lasu nad skalibrowanymi regułami. Przyjęliśmy niezależną obserwację jako zakres integracji z API. Okno aplikacji Edge nadal pokazuje alerty reguł.

## Krótki pokaz na zajęciach

W PowerShell w przygotowanej kopii Work na Windows, na gałęzi `stage-05-ml` lub po integracji na `develop`, wykonaj dwa polecenia. Wymagane są Python 3.13 i [lokalne środowisko projektu](../evidence/stage-05/verification.md).

```powershell
Set-Location -LiteralPath 'F:\workspace\AI-Guard-M2'
.\.venv\Scripts\python.exe -E -X utf8 -m scripts.demo_shadow
```

Pierwsze wybiera katalog. Drugie uruchamia pokaz bez serwera sieciowego. Po kilku sekundach oczekuj `status=ok`, `clients=2`, `unusual=1` i jednego alarmu reguł. Skrypt sam kończy pracę. Nie używa kont użytkownika ani nie zmienia zegara Windows.

1. Jeden fikcyjny klient loguje się poprawnie. Drugi ma pięć odmów i trzy kolejne próby ograniczone przez Edge. To gotowe, syntetyczne zdarzenia. W tym pokazie nie sprawdzamy haseł.
2. Transport ASGI wywołuje w pamięci uwierzytelniony `POST /v1/events`. Zegar demonstracji pozwala pokazać zamknięcie okna bez pięciu minut oczekiwania. To odrębna próba od pomiaru TLS w CI.
3. Reguła reaguje na serię błędów. Las ocenia, jak nietypowy jest zestaw liczników na tle wyuczonych normalnych sesji. Nietypowość nie oznacza potwierdzonego ataku. Zbieżność liczby wskazań w tym pokazie nie rozstrzyga o skuteczności.
4. Na prezentacji warto pokazać [tabelę wyników](ml-evaluation.md). Przy prostym dodaniu sygnałów lasu do skalibrowanych reguł jedno dodatkowe wykrycie kosztowało 74 dodatkowe fałszywe alarmy. Dlatego nie generujemy operacyjnych alertów ML.

## Praca kolektora

Dla operatora już przygotowanego laboratorium z Nginx, mTLS i prywatną bazą, w tym samym katalogu i na tej samej gałęzi opcja `--shadow` dołączona do polecenia `serve` uruchamia obserwatora razem z FastAPI. Nie uruchamiaj drugiego kolektora na tym samym porcie. Zwykłe `serve` nie ładuje modelu. Żaden nadawca HTTP nie może zmienić trybu, parametrów ani odczytać predykcji. Nie potrzeba dodatkowego portu ani tokenu.

- Po starcie jeden wątek roboczy odtwarza las ze stałych danych treningowych. Sprawdzamy skrót [protokołu](../evidence/stage-05/protocol.json), źródeł, wersje trzech bibliotek i zgodność inwentarza treningu. W czasie działania nie generujemy testu końcowego, nie trenujemy na użytkownikach i nie importujemy gotowych modeli.
- Po upływie co najmniej 5 s od granicy okna obserwator pobiera ostatnie zamknięte pięć minut UTC. Bierze wyłącznie zatwierdzone decyzje F05 v2. Koniec okna jest wyłączny dla czasu zdarzenia i odbioru. Odbiór przed zdarzeniem jest pomijany. Na czas oceny połączenie SQLite jest już zamknięte.
- Wykorzystujemy [te same cechy i próg](ml-model.md). Do konsoli trafiają czas końca, wersja, status i zagregowane liczby. Pole `late` liczy spóźnienia już zapisane w chwili odczytu, `skew` dotyczy rozbieżności zegarów. Obserwator nie uzupełnia historii po restarcie i nie utrwala predykcji. Reguły etapu 4 nadal działają w oknach ruchomych.
- Limit na całe okno wynosi 4096 sygnałów przed odrzuceniem spóźnień i 512 widocznych klientów. `signal_limit` i `peer_limit` oznaczają pominięcie całego pomiaru. `model_unavailable` oznacza konieczność sprawdzenia wersji i źródeł przed restartem. `evaluation_failed` pomija jeden pomiar. Żadnego z tych stanów nie interpretuj jako braku anomalii. Wynik `ok` z zerem klientów oznacza brak widocznych decyzji.

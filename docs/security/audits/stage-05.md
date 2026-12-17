# Audyt etapu 5 · porównanie offline

15.12.2026 · AG-049 · częściowy · baza 42389df, kod d4f96d3 · [dowody](../../evidence/stage-05/verification.md)

Zakres obejmuje generator, agregację F05 v2, trening, kalibrację i raport. Przejrzano przepływ danych i warunki decyzji. Po przeglądzie wykonano pełną regresję z dodatkowymi testami integralności. Nie stwierdzono ustalenia wysokiego ani krytycznego w badanym zakresie. Nie dodano zależności ani nowych punktów dostępu.

| Ryzyko | Weryfikacja i wynik | Ograniczenie |
|---|---|---|
| Przeciek informacji | Odrębne okresy, ziarna i klienci. Podmiana etykiet, NAT i widoczności nie zmienia predykcji. Ocena uwzględnia brak obserwacji. Odrębna kalibracja obu metod. | Ta sama rodzina symulacji w trzech częściach. Próg wymaga etykiet kalibracyjnych. |
| Zatrucie danych | Stały generator, brak zewnętrznego źródła, odrzucenie incydentu w treningu. | Fałszywych etykiet dostarczonych przez nieufne źródło mechanizm nie wykrywa. Nie uczyć online. |
| Pominięcia i nadmiar alarmów | Przeanalizowano krótkie sekwencje, NAT i opóźnienie. ML-01 i ML-02 pozostają otwarte. | Brak uzasadnienia do automatycznej reakcji. Wymagana nowa próba dla nowej hipotezy. |
| Powtórzenia i integralność | Walidacja v2, deduplikacja, test konfliktu, test błędnego protokołu i naruszenia wyniku. | Zaufanie do Git i zależności nadal wymagane. Skróty nie uwierzytelniają autora. |
| Serializacja i zasoby | Model w pamięci, brak importu pickle lub joblib, ograniczone rozmiary danych, pojedynczy wątek lasu. | Praca wsadowa. Testy przeciążenia i kontrola dostępu API ML NOT RUN, funkcja nie istnieje. |

**Retest** obejmował także dwa nowe testy dowodów i CLI oraz pełną regresję. Brak zmian progów po teście. Lokalny pip-audit BLOCKED, audyty zależności w CI PASS. Pozostawiono historyczny eksperyment bez zmian.

**Security Gate etapu 5 pozostaje otwarta.** Zakończono pomiar offline. AG-045 i audyt ewentualnego użycia w API pozostają otwarte. Nie zmieniono logowania, uprawnień, mechanizmu alarmów ani zachowania interfejsu.

## Integracja ML z kolektorem · 17.12.2026

[Zmiana 9dbae23](https://github.com/laser10111/AI-Guard/commit/9dbae231c4de07b939c141e79b35aecf27da5e1a) · [testy i odtworzenie](../../evidence/stage-05/verification.md) · [CI](https://github.com/laser10111/AI-Guard/actions/runs/50102333586)

Przegląd kodu objął utworzenie i zatrzymywanie obserwatora, limitowanie pracy w oknie, odczyt SQLite, pochodzenie modelu, wpływ wyjątku na API, powtórzenia dostaw oraz minimalizację danych w konsoli. Testy wykonano na fikcyjnych danych. Użyto tych samych bibliotek co w badaniu, przypinając również wersje NumPy i SciPy.

| Zagrożenie | Weryfikacja | Pozostałe ograniczenie |
|---|---|---|
| Podstawienie modelu i zatrucie danych | Odrzucono zmieniony protokół przed generowaniem danych. Brak wejścia modelu przez HTTP. Trening tylko na zbiorze train, kontrola skrótów i wersji | Zaufanie do samej instalacji i wersji repozytorium pozostaje wymagane |
| Wyciek i rozszerzenie uprawnień | Test anonimowej dostawy i próby odczytu wyniku. 401 i 404. Brak identyfikatorów w podsumowaniu i treści wyjątku w komunikatach | Operator z dostępem do konsoli widzi statystyki. Przy małym ruchu nawet agregat może dotyczyć pojedynczego klienta |
| Zakłócenie zapisu | Przy awarii treningu lub oceny cztery równoległe wysyłki otrzymały 204 z poprawnym skrótem. Jedna kopia danych i jeden alert. Połączenie odczytu zamykane przed predykcją | Wspólny proces i dysk. Awaria całego procesu wpływa na API |
| Obciążenie i pominięcia | Sprawdzono limity sygnałów i klientów, spóźnienia oraz rozbieżności zegara. Utrzymano niezależny tor reguł | Przekroczenie budżetu, opóźnienie transakcji i restart mogą tworzyć luki obserwacji. Brak symulacji wielodniowego przeciążenia |
| Niedostępna konsola | D5-01, niskie. Odtworzono BrokenPipeError. Przeniesiono publikację poza pętlę API i obsłużono wyjątki wejścia i wyjścia. Test regresyjny i pełna regresja PASS | Długotrwałe oczekiwanie na wyjście może opóźnić samą obserwację |

**Ponowny przegląd.** Zweryfikowano obsługę błędu publikacji oraz brak modyfikacji odpowiedzi i alarmów. Nie zidentyfikowano otwartego problemu wysokiego lub krytycznego w badanym zakresie. Nie dodano dostępu sieciowego do wyników ani automatycznych blokad. ML-01 i ML-02 nadal opisują ograniczenia badanej metody. Ograniczenia infrastruktury przypisano do AG-083–085.

## Decyzja Security Gate · 17.12.2026

**PASS dla laboratoryjnego kodu 9dbae23.** Lokalna regresja i obie kontrole CI zaliczone. W badanym zakresie nie stwierdzono ujawnienia sekretów. Lokalny pip-audit pozostaje BLOCKED, audyty zależności w CI na obu platformach PASS. Zgoda techniczna dotyczy opcjonalnego trybu obserwacji. Wynik badania skuteczności nie uzasadnia automatycznego wykorzystywania modelu do decyzji o dostępie. Integracja do develop po przejściu końcowego CI dla PR.

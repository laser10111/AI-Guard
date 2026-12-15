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

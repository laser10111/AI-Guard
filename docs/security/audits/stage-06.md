# Etap 6 · przegląd własny przed audytem niezależnym

20.12.2026 · AG-050–057 · wersja badana [d8c0a4f](https://github.com/laser10111/AI-Guard/commit/d8c0a4f182048f08e172cc13fe4cc5bebe56dc81) · [dane i macierz audytu](../../evidence/stage-06/review.md) · [wyniki](../../evidence/stage-06/verification.md).

## Zakres i metoda

Przegląd kodu panelu, wydzielenia uwierzytelniania, modelu danych, szablonów, eksportu, uprawnień, dostępności i prywatności. Wykonano testy regresji w izolowanych kopiach z fikcyjnymi kontami. Ocena dotyczy jednego operatora i serwera na loopback. Poniżej zapisano wyniki wykonawcy zmian. Nie uzyskano jeszcze niezależnej opinii.

| Obszar | Wynik przeglądu |
|---|---|
| Kontrola dostępu i IDOR | Brak odczytu po identyfikatorze. Wymagana aktywna sesja Cloud i rola admin. Test obejmuje również utratę roli w trakcie odczytu. Zmiany po wydaniu odpowiedzi nie cofają już pobranego raportu. |
| Stored XSS i wstrzykiwanie treści | Brak surowych danych z payload w widoku, dopuszczalne nazwy reguł i kody wyników, Jinja z automatycznym kodowaniem, polityka bez skryptów. Raport JSON ma stałą nazwę i zestaw pól. |
| CSRF i sesje | Oddzielne ciasteczka i baza panelu, kontrola hosta i Origin, osobne tokeny eksportu i wylogowania. Sesje przechowywane jako skróty. |
| Dostępność | Ograniczony rozmiar strony, dozwolone okresy i liczba wpisów. Przekroczenie budżetu oznacza odmowę. Zapytania do SQLite są wykonywane poza pętlą HTTP. Pełny test wielodniowego obciążenia NOT RUN. |
| ML | Liczniki z zamkniętego okna są oddzielone od historycznej oceny detekcji. Panel z opcją `--shadow` uruchamia własną obserwację tych samych danych. Nie pobiera pamięci procesu kolektora. Brak trwałego archiwum wyników modelu. |
| Logi | Własny dziennik pod pseudonimem, bez zapisywania tokenów. Zakres wczesnych odrzuceń i ograniczenia retencji opisano w [dokumentacji](../logging.md). |

## Poprawki i ponowna ocena

D6-01 dotyczyło brakującego zapisu audytowego odpowiedzi 400 dla błędnego formularza eksportu. D6-02 dotyczyło nieprawidłowej paginacji. Obie poprawki opisano w [rejestrze](../../testing/findings.md). Ponownie sprawdzono obsługę wyjątków i granice danych po zmianach. Zaliczone testy dotyczą odtworzonych przypadków, nie stanowią dowodu braku innych podatności.

## Decyzja

**AUDIT · Security Gate otwarta.** Przegląd wewnętrzny nie wykazał otwartych problemów wysokich ani krytycznych w swoim zakresie. Zachowano ograniczenia UI-01–04 w [rejestrze ryzyka](../risk-register.md). Lokalny HTTPS i audyt zależności na stanowisku są BLOCKED. Wersja pozostaje oddzielona od develop na czas recenzji. Po otrzymaniu uwag należy przypisać źródła, sprawdzić trafność, dodać testy dla potwierdzonych ustaleń, poprawić i ponowić ocenę.

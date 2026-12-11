# Plan testów — AG-013

Autor uruchamia testy na fikcyjnych danych. Przed integracją zachowuje identyfikator wersji, wynik, opis poprawki i wynik powtórzenia. Testy usług czekają na izolowane środowisko.

| ID | Etap i przypadek | Oczekiwany wynik |
|---|---|---|
| T-ML-01/02/03 | M2: podział danych, zmiana etykiety, ponowienie eksperymentu | Brak wspólnych identyfikatorów i czasów, cechy niezależne od etykiety, identyczny wynik dla tego samego ziarna |
| T-AUTH-01/02 | Edge: poprawne i błędne logowanie, kontrola danych w bazie | Sesja tylko po sukcesie, w bazie skrót hasła i sesji |
| T-AUTH-03/04 | Edge: brak CSRF, wylogowanie i ponowne użycie wygasłej sesji | Odmowa operacji lub ponowne żądanie logowania |
| T-LOG-01/02 | Logowanie z oznaczonymi fikcyjnymi wartościami i korelacja proxy | Brak wartości poufnych w obu logach, wspólny request_id, jedna próba w liczniku |
| T-API-01 | Kolektor: fikcyjny token innego źródła | Odmowa, liczba rekordów bez zmian |
| T-API-02/03 | Powtórzenie poprawnej paczki, potem paczka z błędnym rekordem | Jedna kopia każdego zdarzenia, brak częściowego zapisu |
| T-API-04 | Paczka przekraczająca limit o jeden bajt | Odrzucenie przed zapisem |
| T-DET-01 | Reguły: sekwencje tuż poniżej i na progu | Alert zgodny z regułą, identyfikatory źródłowych zdarzeń |
| T-UI-01/02/03 | Panel: konto zwykłe, konto admina, zapis operacji | Odmowa dla zwykłego konta, bezpieczne wyświetlenie danych adminowi i wpis audytowy |

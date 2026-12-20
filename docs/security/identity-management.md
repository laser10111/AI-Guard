# Zarządzanie tożsamością — etap 2

AG-017, AG-019–021. Konto tworzy wyłącznie lokalny operator poleceniem
python -m edge create-user. Nie ma publicznej rejestracji, domyślnych kont ani
hasła w repozytorium. Login ma 3–32 znaki ASCII, jest normalizowany do małych liter;
hasło 12–128 znaków (maks. 512 bajtów) przy tworzeniu. Role user i admin są
ograniczone przez bazę. Konto admin Edge nie jest kontem przyszłego Cloud.

Argon2id: 64 MiB, 3 iteracje, równoległość 1, losowa sól 16 B, skrót 32 B.
Brak konta również powoduje weryfikację Argon2id na skrócie zastępczym. Komunikat
o błędnych poświadczeniach jest wspólny; nie deklarujemy pełnej stałoczasowości.

Sesja to 256-bitowy losowy token opaque, nie JWT. W SQLite przechowywany jest
tylko SHA-256 tokenu, identyfikator konta i czas wygaśnięcia (30 min, bez odnawiania).
Nowe logowanie rotuje sesję i unieważnia poprzedni token z ciasteczka. Wylogowanie
POST usuwa sesję z bazy. Ciasteczko __Host-edge-session ma Secure, HttpOnly,
SameSite=Strict, Path=/, bez Domain. Uprawnienie admin jest sprawdzane po stronie
serwera przy każdym odczycie /admin, nie na podstawie danych z formularza.

Ograniczenia: jedno urządzenie lab, brak MFA, resetowania haseł, samodzielnego
zarządzania kontami i federacji. Uprawnienia do pliku bazy na Windows zależą
od ACL katalogu użytkownika; nie deklarujemy produkcyjnego IAM.

Po zmianie loginu, roli lub skrótu hasła wyzwalacz SQLite usuwa sesje konta. Zmiana
w czasie weryfikacji hasła powoduje odmowę utworzenia sesji, jeśli stan konta
różni się przy zatwierdzeniu. Każde urządzenie ma własną sesję. Wylogowanie usuwa
tylko bieżącą. Konta tworzy operator w terminalu, a zmiany roli w testach symulujemy
w tymczasowej bazie.

## Odzyskiwanie dostępu w kliencie okienkowym (AG-017, AG-024)

Powyższe ograniczenia dotyczą serwera WWW. Osobny klient okienkowy z tymczasową
bazą pozwala wygenerować kod tylko w pierwszych 5 minutach aktywnej sesji.
Użytkownik wynika z sesji w bazie. Kod ma 16 losowych znaków z 32-znakowego
alfabetu. W SQLite przechowywany jest skrót Argon2id. Okno ukrywa kod
po minucie lub po ręcznym zamknięciu widoku. Wydanie nowego zastępuje poprzedni.
Kod jest ważny do użycia, zmiany tożsamości, zastąpienia lub zamknięcia aplikacji.

Od v0.2.1 reset ma limit 5 prób na cel i 30 na instancję w ciągu 300 sekund. Po weryfikacji
skrótu aplikacja usuwa dokładnie ten sam rekord kodu i aktualizuje hasło w jednej
transakcji. Wyzwalacz unieważnia sesje. Nowe hasło nie jest automatycznie wpisywane.
Dziennik pokazuje tylko czas, operację i jej wynik. Nie pokazuj kodu publicznie.
Dostęp do okna umożliwia użycie wstępnie wypełnionych kont laboratoryjnych.
Funkcja służy wyłącznie do prezentacji na danych fikcyjnych.

## Tożsamość źródeł · etap 3

W pokazie dwa losowe tokeny żyją w pamięci procesu. Test Linux wywołuje init tylko w nowym
katalogu prywatnym. secrets/sources.json powstaje bez nadpisywania, z trybem 0600 na Linux.
Kolektor i eksporter w laboratorium czytają ten sam plik. Token auth i token proxy są różne.
Nie przekazuj ich w argumentach, zrzutach ani logach. Zmiana kluczy w tym jednorazowym
laboratorium wymaga nowej instancji testu. Rotacja w działającej usłudze pozostaje w planie.

## Administrator Cloud · etap 6

Osobne konto, host `127.0.0.2` i baza `runtime/panel/identity.sqlite3`. Operator tworzy administratora interaktywnie. Brak kont domyślnych i rejestracji. Obowiązują zasady hasła, sesji oraz limity prób z mechanizmu Edge. Panel używa `__Host-cloud-session` i `__Host-cloud-csrf`. Dostęp wymaga roli admin w aktualnej sesji. Uprawnienie administratora okienka Edge nie przenosi się do panelu Cloud.

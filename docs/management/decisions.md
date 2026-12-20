# Dziennik decyzji — 11.12.2026

- ADR-001. Termin próby M2 to 13 grudnia według autora. Oryginalny plan przedmiotu przewidywał M2 na 27 listopada. Terminy M3/M4 wymagają potwierdzenia.
- ADR-002. Edge oraz Cloud mają oddzielne bazy. Ułatwia to pokazanie, gdzie kończą się uprawnienia użytkownika Edge.
- ADR-003. Aplikacja i proxy dostarczą osobne zdarzenia. Wspólny identyfikator żądania pozwoli połączyć ich historię bez podwójnego liczenia logowań.
- ADR-004. PoC w poc/ sprawdza wykonalność ML przed budową usług. Zbiór kalibracyjny służy wyłącznie do wyboru progu. Obie metody dostają identyczny zbiór testowy.


## Decyzje etapu 2
- ADR-005: sesje opaque po stronie serwera zamiast JWT, aby umożliwić natychmiastową revokację i prostą kontrolę ról.
- ADR-006: bezpośrednie HTTPS Uvicorn wyłącznie na loopback w etapie 2; Nginx i zaufane nagłówki po zaprojektowaniu integracji. Brak automatycznej rejestracji kont.
- ADR-007: ograniczona kolejka zdarzeń w bazie Edge, atomowo z sesją; pełna kolejka blokuje nowe uwierzytelnienie. Ograniczona współbieżność.

- ADR-008 (12.12.2026). Ruchome okno 300 sekund usuwa skok liczby dopuszczonych prób na granicy przedziału.
- ADR-009. Dla Windows dodano opcję --lab i oddzielny prywatny katalog ze względu na szerokie odziedziczone uprawnienia katalogu roboczego.
- ADR-010. Test Chrome uzupełnia testy HTTP o rzeczywiste zachowanie formularza i polityki odsyłacza.

## Etap 3 · 13.12.2026

- ADR-011. Kontynuacja od develop cb09c21 z zachowaniem klienta demonstracyjnego. Desktop wywołuje kolektor ASGI bez sieci. Osobny test Linux wymusza sprawdzenie realnych certyfikatów.
- ADR-012. Każde źródło ma własny token i kolejkę. Potwierdzenie po zatwierdzeniu transakcji zawiera SHA-256 paczki. Dostarczenie może się powtórzyć, efekt zapisu jest jednokrotny.
- ADR-013. Jeden request_id z Edge łączy odpowiedź HTTP z decyzją. Serwer ignoruje identyfikator klienta. Nginx zapisuje ID z odpowiedzi. Każde źródło ma najwyżej jeden wpis dla żądania.
- ADR-014. Podgląd sześciu ostatnich decyzji jest częścią pokazu w lokalnym oknie. Odczyt wymaga aktywnej sesji admina. Osobny panel i tożsamość Cloud pozostają w etapie 6.

## Etap 3.1 · 15.12.2026

- ADR-015. W integracji oba porty wewnętrzne wymagają certyfikatu bramy. Adres klienta z nagłówka akceptuje tylko Edge za bramą. Własny budżet błędów ma para konto–adres. Sukces zwraca swoją rezerwację.
- ADR-016. F05 zachowuje zgodność z v1 i dodaje v2 dla uwierzytelniania. Limitowanie i reset są odrębnymi wynikami. Nieznane konta i klientów korelujemy w granicach jednej bazy.
- ADR-017. Potwierdzenie wymaga zgodności treści. Izolujemy błędny rekord przy zachowaniu transakcji kolektora. Dla uszkodzonej linii logu wystarcza odcisk i pozycja. Priorytet ma minimalizacja danych.
- ADR-018. Pozostawiono domyślny dziennik SQLite. Test 20 paczek i równoległych odczytów nie uzasadnił dodania plików WAL i SHM. Ponowić pomiar dla trwałych wolumenów w AG-084.
- ADR-019. Wynik AG-077 pozostaje historyczny. [Nowy protokół](../machine-learning/experiment-plan.md) obowiązuje przed generowaniem kolejnego testu.

## Etap 4 · 15.12.2026

- ADR-020. Ruchome okno pięciu minut liczymy z czasu UTC zdarzeń. Próg nocny wymaga serii błędów. Blokada w Edge jest próbą w regule natężenia, bez założenia o haśle.
- ADR-021. Przetwarzamy wyłącznie nowe logowania v2. Indeks klienta i czasu oraz zapis w tej samej transakcji upraszczają obsługę opóźnień i ponowień. Modernizacja nie tworzy alarmów ze starych zdarzeń.
- ADR-022. Priorytet i wyjaśnienie pochodzą z wersjonowanej reguły. Widok administratora pozostaje lokalny. Progi są założeniami laboratoryjnymi przed kalibracją. Nie wykorzystano testu końcowego do ich doboru.

## 15.12.2026 · eksperyment offline

- ADR-023. Porównujemy oddzielnie obecne reguły, reguły po kalibracji, Isolation Forest oraz ich połączenie. [Pomiar](../machine-learning/ml-evaluation.md) nie uzasadnia automatycznego dodawania alarmów lasu. Zachowujemy aktualną konfigurację Cloud. Ewentualna ocena modelu w tle wymaga odrębnej integracji, kontroli zasobów i niezależnej walidacji.

## 17.12.2026 · AG-045

- ADR-024. Model ocenia w tle wyłącznie zapisane decyzje. Zachowano dotychczasowy kontrakt API oraz działanie reguł. Wynik dostępny lokalnie w zagregowanej postaci, bez blokad, z opcją wyłączenia przez powrót do zwykłego uruchomienia kolektora. Dodatkowe 74 fałszywe alarmy na 1 nowe wykrycie w teście nie uzasadniają prostego złączenia metod.
- ADR-025. Stały protokół i syntetyczny trening w pamięci na starcie zastępują dystrybucję binarnego modelu. Koszt ponownego przygotowania lasu akceptujemy w laboratorium. Uruchomienie obserwacji jest opcjonalne.

## 20.12.2026 · AG-050–057

- ADR-026. Panel używa osobnego nasłuchu HTTPS na loopback i odrębnej bazy tożsamości. Wykorzystano mechanizm sesji Edge. Nie otwarto odczytów na porcie kolektora. Dodatkowe rozdzielenie uprawnień systemowych należy do etapu 7.
- ADR-027. HTML jest renderowany przez Jinja2. Wykresy korzystają z lokalnego SVG i CSS. Unikamy zewnętrznych usług i nowych bibliotek. Raport JSON zawiera wyłącznie statystyki. Aktualna ocena ML w procesie panelu jest opcjonalna. Wyniki testu syntetycznego są opisane osobno.

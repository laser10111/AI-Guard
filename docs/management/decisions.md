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

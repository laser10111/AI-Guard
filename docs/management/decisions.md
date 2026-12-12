# Dziennik decyzji — 11.12.2026

- ADR-001. Termin próby M2 to 13 grudnia według autora. Oryginalny plan przedmiotu przewidywał M2 na 27 listopada. Terminy M3/M4 wymagają potwierdzenia.
- ADR-002. Edge oraz Cloud mają oddzielne bazy. Ułatwia to pokazanie, gdzie kończą się uprawnienia użytkownika Edge.
- ADR-003. Aplikacja i proxy dostarczą osobne zdarzenia. Wspólny identyfikator żądania pozwoli połączyć ich historię bez podwójnego liczenia logowań.
- ADR-004. PoC w poc/ sprawdza wykonalność ML przed budową usług. Zbiór kalibracyjny służy wyłącznie do wyboru progu. Obie metody dostają identyczny zbiór testowy.


## Decyzje etapu 2
- ADR-004: sesje opaque po stronie serwera zamiast JWT, aby umożliwić natychmiastową revokację i prostą kontrolę ról.
- ADR-005: bezpośrednie HTTPS Uvicorn wyłącznie na loopback w etapie 2; Nginx i zaufane nagłówki po zaprojektowaniu integracji. Brak automatycznej rejestracji kont.
- ADR-006: ograniczona kolejka zdarzeń w bazie Edge, atomowo z sesją; pełna kolejka blokuje nowe uwierzytelnienie. Limity stałookresowe i ograniczona współbieżność.

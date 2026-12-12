# Mechanizmy bezpieczeństwa — etap 2 (Edge)

| Kontrola | Implementacja | Test / ograniczenie |
|---|---|---|
| TLS | Uvicorn, pętla zwrotna 127.0.0.1, certyfikat obowiązkowy, proxy_headers=False | ASGI wymaga HTTPS; smoke test TLS w CI; Nginx w etapie 3 |
| SQLi | Parametry zapytań SQLite i ograniczony format loginu | test_injection_and_form_limits |
| CSRF | Ścisły Origin + losowy token w formularzu i ciasteczku logowania; wylogowanie z tokenem wyprowadzonym z sesji | test_csrf_origin_and_logout |
| XSS | Automatyczne escape Jinja2, CSP bez skryptów, brak odbijania wejścia | test_injection_and_form_limits, test_https_host_and_security_headers |
| RBAC i sesja | Sesje po stronie serwera, rotacja, wygasanie i usuwanie | test_rbac_and_anonymous, test_rotation_and_expiry |
| Brute force | Atomowy licznik SQLite, 5 prób na konto, 10 na peer, 60 globalnie na 5 min; maks. 2 weryfikacje jednocześnie | test_brute_force_budget_and_forwarded_header |
| Ograniczenia wejścia | Formularz URL-encoded max 4096 B, jawna lista pól, odrzucanie duplikatów | test_injection_and_form_limits |
| Sekrety i logi | Brak haseł w kodzie; runtime/, certs/ i klucze ignorowane | kontrola higieny repozytorium |
| Pełna kolejka | Brak cichej utraty zdarzeń, odmowa nowego logowania 503 | test_full_outbox_fails_closed |

Limity obejmują prawidłowo sformowane próby logowania (także sukcesy), są
stałookresowe, mogą dopuścić skok na granicy okna i umożliwić czasowe blokowanie
konta; to kompromis lab. Nie ufamy nagłówkom forwarded. Przed wprowadzeniem proxy
w etapie 3 trzeba zaprojektować zaufaną identyfikację peer, limity na proxy oraz
przeprowadzić audyt konfiguracji. Współbieżność Uvicorn jest ograniczona do 20.

HTTPS jest bezpośrednio terminowany w procesie w etapie 2; brak drugiego hosta,
DAST aktywnej sieci i Docker Compose na tym etapie. Serwer nie obsługuje zwykłego HTTP.
Nie wyłączaj ochrony hosta ani weryfikacji certyfikatów. Security Gate dotyczy
zakresu wykonanych testów, nie bezpieczeństwa produkcyjnego.

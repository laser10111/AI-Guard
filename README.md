# AI-Guard
Secure hybrid authentication monitoring and anomaly detection system using Machine Learning.

## Etap 2 — lokalny Edge (laboratorium)

System działa wyłącznie na adresie 127.0.0.1:8443 przez HTTPS. Nie wystawia portów
publicznych, nie używa prawdziwych danych i nie wysyła jeszcze zdarzeń do Cloud.
Baza SQLite, certyfikat i klucz są ignorowane przez Git. Windows: przechowuj katalog
roboczy w miejscu, do którego dostęp ma tylko użytkownik; .venv nie jest sandboxem.

### Uruchomienie na Windows (PowerShell w katalogu głównym repozytorium)

Po pobraniu gałęzi stage-02-auth:
```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force certs
```

Potrzebny jest OpenSSL (np. dostarczany z Git for Windows). Jeśli jest dostępny
jako polecenie openssl, wygeneruj lokalny certyfikat demonstracyjny:
```
openssl req -x509 -newkey rsa:2048 -nodes -days 7 -keyout certs/edge-key.pem -out certs/edge-cert.pem -subj '/CN=localhost' -addext 'subjectAltName=IP:127.0.0.1,DNS:localhost'
```

Jeśli PowerShell nie rozpoznaje openssl, sprawdź instalację Git for Windows;
typowa ścieżka to C:\Program Files\Git\usr\bin\openssl.exe. Nie wyłączaj weryfikacji
TLS. Certyfikat jest samopodpisany: klient musi jawnie zaufać temu konkretnemu
certyfikatowi (np. curl.exe --cacert certs/edge-cert.pem https://127.0.0.1:8443/login).
Nie instaluj go jako globalnego zaufanego CA. W przeglądarce używaj dedykowanego
profilu laboratoryjnego z zaufaniem do tego certyfikatu lub kontrolowanego wyjątku
wyłącznie dla tej lokalnej usługi po zweryfikowaniu odcisku.

Utwórz dwa fikcyjne konta; polecenia poproszą o hasła bez wyświetlania:
```
.\.venv\Scripts\python.exe -m edge create-user test-user --role user
.\.venv\Scripts\python.exe -m edge create-user test-admin --role admin
.\.venv\Scripts\python.exe -m edge serve
```

Otwórz https://127.0.0.1:8443/login. Konto admin może wejść na /admin,
konto user dostaje 403. Ctrl+C zatrzymuje usługę. Nie używaj prawdziwych haseł.
Nie usuwaj istniejących baz lub certyfikatów bez sprawdzenia zawartości.

### Testy

W oddzielnej kopii repozytorium, z własnym .venv:
```
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check edge poc tests scripts
.\.venv\Scripts\python.exe -m bandit -r edge poc scripts -ll
.\.venv\Scripts\python.exe -m pip_audit --strict
```

Testy HTTP używają transportu ASGI bez sieci, tymczasowych baz i fikcyjnych kont.
Osobna kontrola CI uruchamia rzeczywisty lokalny serwer TLS.
PoC ML: python -m poc.isolation_forest.

Dokumentacja: [tożsamość](docs/security/identity-management.md),
[mechanizmy bezpieczeństwa](docs/security/security-controls.md),
[telemetria](docs/security/logging.md). Cloud, proxy Nginx i integracja są kolejnym etapem.

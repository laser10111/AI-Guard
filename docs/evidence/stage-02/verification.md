# Dowody AG-024 i AG-025 — 12.12.2026

| Wersja i dowód | Wynik |
|---|---|
| [49a860b](https://github.com/laser10111/AI-Guard/actions/runs/48947022233) | Pierwszy przebieg zakończony błędem |
| [b84608a](https://github.com/laser10111/AI-Guard/actions/runs/48947086106) | Po poprawce Ruff zaliczono 20 testów i pobranie formularza HTTPS |
| [c1b7800](https://github.com/laser10111/AI-Guard/actions/runs/48948379369) | 27 testów PASS, ręcznie skonstruowane żądania HTTPS PASS, formularz Chrome FAIL |
| [f7408d6](https://github.com/laser10111/AI-Guard/actions/runs/48948504176) | Chrome PASS, Windows FAIL przy kilku programach OpenSSL |
| [04c59f6](https://github.com/laser10111/AI-Guard/actions/runs/48948625889) | Linux i Windows PASS. 29 testów i 18 podprzypadków. Chrome z weryfikacją TLS PASS |

W zadaniu 150550292702 sprawdzono 20 prywatnych i 5 publicznych ścieżek, 58 plików
oraz 79 historycznych obiektów. Włączono cztery wzorce sekretów. Ruff, pip check,
Bandit od medium, pip-audit --strict i ponowne wykonanie PoC M2 zakończyły się powodzeniem.
W zadaniach 150550292702 i 150550292891 zaobserwowano kolejno logowanie 303,
odczyt /admin 403 lub 200 zależnie od roli, wylogowanie 303 i ponowną odmowę 401.
Polecenia odtworzenia zawierają [README](../../../README.md) i [workflow](../../../.github/workflows/foundation.yml).

Lokalna kopia Work, Python 3.13.15 i OpenSSL 3.6.3. git fsck, kompilacja składni,
9 testów bez zewnętrznych bibliotek i sprawdzenie certyfikatu dla 127.0.0.1 przeszły.
OpenSSL wygenerował parę testową w katalogu tymczasowym izolowanej sesji.
W pierwszej sesji brak rozwiązywania nazwy pypi.org zablokował instalację. Wyniki ponownej próby podano niżej.
Klucze, tokeny, logi żądań i bazy zostały wyłączone z materiałów dowodowych.

## Work po przywróceniu dostępu do sieci, 12.12.2026

Porównano `develop` na `9a47b603282fc7a874547a6c763c36a14af5eabe` z
[przebiegiem 48949212296](https://github.com/laser10111/AI-Guard/actions/runs/48949212296).
Lokalnie użyto Windows, Pythona 3.13.15, pip 26.2.1, SQLite 3.50.4 i OpenSSL CLI 3.6.3.
Python korzystał z biblioteki OpenSSL 3.0.21. W zadaniu Linux CI Python miał wersję 3.13.18.

| Kontrola | Work | CI na tym samym kodzie |
|---|---|---|
| Instalacja | PASS. Indeks PyPI i plik FastAPI 0.167.0 na files.pythonhosted.org zwróciły HTTP 200. Porównano SHA-256 tego pliku z metadanymi PyPI. Zainstalowano requirements-dev.txt wyłącznie w .venv. | PASS |
| Spójność pakietów, Ruff, Bandit od medium | PASS. Bandit przeanalizował 666 linii, 0 high, 0 medium, 1 low (B404). | PASS |
| pytest | PASS. 29 testów i 18 podprzypadków w 12,34 s. Osobno 9 testów unittest stanowiących część zestawu. | PASS. 29 i 18 |
| Repozytorium | PASS. 20 ścieżek prywatnych i 5 publicznych, 60 plików, 102 obiekty historyczne. Ograniczony skan wzorców. | PASS. Te same liczby |
| pip-audit --strict | PASS po ponowieniu. 64 z 64 zainstalowanych dystrybucji, 0 pominiętych, 0 zgłoszeń. | PASS |
| PoC M2 | PASS. Identyczne SHA-256 trzech zbiorów, macierze pomyłek i metryki obu metod. | PASS |
| Sieciowy HTTPS | BLOCKED po starcie serwera. Python zwrócił kod weryfikacji 20, OpenSSL 21. | PASS na Windows i Linux |
| Formularz w Chrome | NOT RUN. Nie potwierdzono tożsamości serwera, brak ChromeDriver w PATH. | PASS na Linux |

### Scenariusz dla dwóch ról

Jednorazowa próba w pamięci połączyła klienta HTTPX z protokołem HTTP/1.1 Uvicorn
przez obiekty ssl.MemoryBIO. Sprawdzono adres IP i zgodność całego certyfikatu z plikiem
laboratorium. Każda rola miała osobne ciasteczka i losowe hasło. Obsłużono prawdziwe
formularze aplikacji z Origin i tokenem CSRF w tym samym procesie, bez portu TCP.

| Konto | /admin przed | Logowanie | /admin po | Wylogowanie | /admin ponownie |
|---|---:|---:|---:|---:|---:|
| user | 401 | 303 | 403 | 303 | 401 |
| admin | 401 | 303 | 200 | 303 | 401 |

Kody zgadzają się z próbą sieciową w CI. Po próbie SQLite zwróciło `integrity_check = ok`,
dwa konta, dwa zdarzenia login_success i zero sesji. W próbie na porcie 8443 zaobserwowano
certyfikat filtra HTTPS, więc przerwano ją przed przesłaniem danych logowania.
W obu wariantach sieciowych zatrzymano własny serwer. Nie zmieniano magazynu certyfikatów.

### Powtórzenie kontroli w Work

W PowerShell w `F:\workspace\AI-Guard-M2` na `develop`, z istniejącą .venv i zainstalowanymi
zależnościami, wykonuj polecenia pojedynczo. Oczekuj kodu 0 po każdym poleceniu.
Kolejno sprawdzają spójność bibliotek, styl, testy, pliki i historię, ryzyka w kodzie i metryki M2.

```powershell
.\.venv\Scripts\python.exe -E -m pip check
.\.venv\Scripts\python.exe -E -m ruff check edge poc tests scripts
.\.venv\Scripts\python.exe -E -m pytest -q
.\.venv\Scripts\python.exe -E scripts/check_foundation.py
.\.venv\Scripts\python.exe -E -m bandit -r edge poc scripts -ll
.\.venv\Scripts\python.exe -m poc.isolation_forest
```

W tej sesji urllib3 próbował otworzyć niedostępne miejsce zapisu kluczy TLS
(`PermissionError 13`). Bez tej opcji zestaw certyfikatów samego klienta nie rozpoznał
wystawcy PyPI. W tym samym PowerShellu poniższy blok uruchamia skaner w procesie
bez zapisywania kluczy TLS, z tymczasową kopią publicznych certyfikatów zaufanych przez
system. Nie zmienia ustawień nadrzędnej sesji ani systemu. Oczekiwany komunikat przy
braku zgłoszeń to `No known vulnerabilities found`. Wyniki mogą się zmienić wraz z bazą zgłoszeń.

```powershell
@'
import os,subprocess,sys,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as cache:
    env={k:v for k,v in os.environ.items() if k.upper()!="SSLKEYLOGFILE"}
    import ssl
    bundle=Path(cache)/"system.pem"
    roots=ssl.create_default_context().get_ca_certs(binary_form=True)
    bundle.write_text(''.join(map(ssl.DER_cert_to_PEM_cert,roots)),encoding="ascii")
    env['REQUESTS_CA_BUNDLE']=str(bundle)
    result=subprocess.run([sys.executable,'-E','-m','pip_audit','--strict','--progress-spinner','off','--cache-dir',cache,'--path',str(Path(sys.prefix)/'Lib/site-packages')],env=env)
    sys.exit(result.returncode)
'@ | .\.venv\Scripts\python.exe -E -
```

Procedurę sieciową opisują [README](../../../README.md) i [test CI](../../../tests/edge_https.py).
Nie traktuj niezgodnego certyfikatu jako potwierdzenia tożsamości serwera.

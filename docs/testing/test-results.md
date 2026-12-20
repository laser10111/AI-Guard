# Wyniki M2

[Raport audytu](../security/audits/stage-01.md) zawiera wersję i przebieg CI. [Surowe wyniki](../evidence/stage-01/metrics.json) obejmują wersje bibliotek, ziarno, odciski zbiorów i macierze pomyłek.

| Metoda | Precision | Recall | F1 | Odsetek fałszywych alarmów |
|---|---:|---:|---:|---:|
| Reguły | 39,22% | 33,33% | 0,360 | 12,92% |
| Isolation Forest | 80,61% | 65,83% | 0,725 | 3,96% |

Obie metody oceniono na tych samych 600 oknach, w tym 120 anomaliach. ML poprawnie rozpoznał 39 z 40 okien typu password_spray. Żadna metoda nie wykryła 40 ataków przypominających normalny ruch. Generator z jednym ziarnem i rozkładami wybranymi przez autora kodu ogranicza możliwość uogólnienia wyników.

## Edge v0.1.0 — 12.12.2026

T-AUTH-01–14, T-LOG-01 w zakresie Edge i T-LOG-03 przeszły kontrole laboratoryjne.
W przebiegu 48948625889 pytest zaliczył 29 testów całego projektu, w tym 18 testów
Edge i 11 testów fundamentu. Próby przez HTTPS i Chrome uruchomiono osobno.
T-LOG-02 z proxy oraz przyszłe testy Cloud pozostają NOT RUN.
[Dowody](../evidence/stage-02/verification.md) i [ograniczenia](../security/audits/stage-02.md).

W Work na `9a47b60` odtworzono wynik 29 testów i 18 podprzypadków.
TLS w pamięci potwierdził role i wylogowanie. Połączenie TCP z weryfikacją
certyfikatu na PC pozostaje BLOCKED (E11), lokalny Chrome NOT RUN.
[Porównanie z CI](../evidence/stage-02/verification.md).

## Etap 3 · 13.12.2026

15d98db · 55 testów i 18 podprzypadków PASS po poprawce C01. T-API-01–06 oraz
T-LOG-01/02/04 PASS, integracja HTTPS z Nginx na Linuxie PASS. T-MON-01 PASS na Windows
w oknie. TLS Cloud na PC BLOCKED. [Wyniki i polecenia](../evidence/stage-03/verification.md).

## Etap 3.1 · 15.12.2026 · 7351d2d

Windows Work 84 testy i 18 podprzypadków PASS, 87% instrukcji. CI Windows 84 + 18 PASS. Linux 83 + 18 PASS, jeden test GUI pominięty, 65% instrukcji. Dwa systemy przeszły pip-audit w CI. Lokalna kontrola zależności online BLOCKED. Nginx i mTLS Linux PASS. Ograniczenia E11 pozostają. [Pomiar i procedura](../evidence/stage-03-hardening/verification.md) · [rejestr](../security/audits/stage-03-hardening.md).

## Etap 4 · AG-035–040 · 15.12.2026

[CI 82a7cca](https://github.com/laser10111/AI-Guard/actions/runs/49590981798) PASS. Windows 102 + 18, Linux 101 + 18 z jednym pominięciem Tk na Linux. Pokrycie instrukcji w Linux 66%, moduł reguł 100%. Pełna lokalna seria BLOCKED po utracie połączenia. [Pomiary i scenariusz](../evidence/stage-04/verification.md) · [audyt](../security/audits/stage-04.md).

## T-ML · 15.12.2026

Lokalnie 111 testów i 18 podprzypadków PASS na Windows, w tym 9 testów porównania i dowodów. Pokrycie instrukcji 89%. [Dowody](../evidence/stage-05/verification.md) i [wynik porównania](../machine-learning/ml-evaluation.md). Hipoteza korzyści z ML względem skalibrowanych reguł nie uzyskała potwierdzenia.

## T-ML-API · 17.12.2026

[Dowody](../evidence/stage-05/verification.md) · [CI 9dbae23](https://github.com/laser10111/AI-Guard/actions/runs/50102333586). Windows lokalnie i w CI 120 testów i 18 podprzypadków PASS. Linux 119 i 18 PASS, 1 pominięty. Pokrycie instrukcji Windows 89%, Linux 72%. Przepływ danych po HTTPS sprawdzony w CI Linux. D5-01 zamknięte po ponownym teście.

## T-UI-01–03 · 20.12.2026

[Wyniki i zakres](../evidence/stage-06/verification.md) · [CI d8c0a4f](https://github.com/laser10111/AI-Guard/actions/runs/50660750042). 8/8 testów panelu, 128 testów na Windows i 127 na Linux z jednym pominięciem. Na obu platformach zaliczono 18 podprzypadków. Chrome i test sieciowy panelu w CI Linux PASS. Lokalny klient HTTPS i lokalny pip-audit BLOCKED.

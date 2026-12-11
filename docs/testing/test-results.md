# Wyniki M2

[Raport audytu](../security/audits/stage-01.md) zawiera wersję i przebieg CI. [Surowe wyniki](../evidence/stage-01/metrics.json) obejmują wersje bibliotek, ziarno, odciski zbiorów i macierze pomyłek.

| Metoda | Precision | Recall | F1 | Odsetek fałszywych alarmów |
|---|---:|---:|---:|---:|
| Reguły | 39,22% | 33,33% | 0,360 | 12,92% |
| Isolation Forest | 80,61% | 65,83% | 0,725 | 3,96% |

Obie metody oceniono na tych samych 600 oknach, w tym 120 anomaliach. ML poprawnie rozpoznał 39 z 40 okien typu password_spray. Żadna metoda nie wykryła 40 ataków przypominających normalny ruch. Generator z jednym ziarnem i rozkładami wybranymi przez autora kodu ogranicza możliwość uogólnienia wyników.

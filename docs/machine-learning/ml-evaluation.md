# Czy Isolation Forest pomaga w AI Guard?

15.12.2026 · AG-046–047 · [Dane](dataset.md) · [Metoda](ml-model.md) · [Odtworzenie](../evidence/stage-05/verification.md) · [Wyniki JSON](../evidence/stage-05/results.json)

**W tym eksperymencie nie uzyskaliśmy poprawy względem skalibrowanych reguł.** Gdyby do ich alarmów dopisać każdy alarm Isolation Forest, na 56 syntetycznych dób przypadłoby jedno nowe trafienie i 74 nowe fałszywe alarmy. Pozostałe 523 trafienia lasu reguły już wykryły. Samym regułom udało się wykryć jeszcze 38 incydentów, które pominął las.

## Jak mierzyliśmy efekt

W teście znalazło się 16 128 pięciominutowych okien, w tym 787 incydentów i 15 341 zwykłych sesji. Każda metoda widziała ten sam ruch do końca danego okna. Jedno okno może dać najwyżej jeden alarm w tym porównaniu. Dane są syntetyczne. Trening, kalibrację i test rozdzieliliśmy według czasu, klientów i ziarna generatora. Progi i kod [zapisaliśmy przed testem](https://github.com/laser10111/AI-Guard/commit/d4f96d3bf7048933dbf38c05c659e20af980e7ca).

Na kalibracji maksymalizowaliśmy wykrywalność przy limicie 2% zwykłych okien błędnie oznaczonych jako alarm. Uzyskaliśmy 1,97% dla reguł i 1,93% dla lasu. Na teście obie główne metody nieznacznie przekroczyły cel. Zachowaliśmy progi. Aktualne reguły etapu 4 stanowią osobny pomiar bez strojenia.

| Metoda | Trafienia TP | Pominięcia FN | Fałszywe alarmy FP | Poprawna cisza TN | Precision | Recall | F1 | FPR | Alarmy/dobę |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Obecny etap 4 | 553 | 234 | 935 | 14 406 | 37,16% | 70,27% | 0,486 | 6,09% | 26,57 |
| **Reguły po kalibracji** | **561** | **226** | **311** | **15 030** | **64,33%** | **71,28%** | **0,676** | **2,03%** | **15,57** |
| Isolation Forest | 524 | 263 | 337 | 15 004 | 60,86% | 66,58% | 0,636 | 2,20% | 15,38 |
| Wspólnie kalibrowana hybryda | 561 | 226 | 311 | 15 030 | 64,33% | 71,28% | 0,676 | 2,03% | 15,57 |
| Alarm którejkolwiek metody | 562 | 225 | 385 | 14 956 | 59,35% | 71,41% | 0,648 | 2,51% | 16,91 |
| Reguły bez godziny | 554 | 233 | 282 | 15 059 | 66,27% | 70,39% | 0,683 | 1,84% | 14,93 |
| Las bez godziny | 533 | 254 | 316 | 15 025 | 62,78% | 67,73% | 0,652 | 2,06% | 15,16 |

Recall mówi, jaki odsetek incydentów zauważyliśmy. Precision pokazuje, ile alarmów odpowiadało incydentom. F1 jest średnią harmoniczną tych dwóch miar. FPR to odsetek normalnych okien z fałszywym alarmem. Przykładowo 311 błędnych alarmów na 15 341 normalnych okien daje 2,03% FPR, a 561 trafień na 872 alarmy daje 64,33% Precision. Przy rzadszych incydentach udział trafnych alarmów może być dużo niższy.

## Co zmienia wybór punktu odniesienia

- Względem obecnej aplikacji las zmniejszył liczbę błędnych alarmów o 598 kosztem 29 trafień. Skalibrowane reguły zmniejszyły tę liczbę o 624 i wykryły o 8 incydentów więcej. Zysk 8 trafień jest niepewny. Przedział 95% zmiany Recall reguł wobec etapu 4 obejmuje zero (od −0,64 do +2,91 pkt proc.).
- Względem skalibrowanych reguł las stracił 4,70 pkt proc. Recall (przedział 95% od −6,25 do −3,22), zwiększył FPR o 0,17 pkt proc. (od +0,03 do +0,31) i obniżył F1 o 0,040 (od −0,053 do −0,028). Oszacowanie opiera się na 2000 wspólnych losowaniach dni. Obejmuje zmienność testu przy stałym generatorze i wytrenowanym modelu.
- Wspólna kalibracja hybrydy wybrała same reguły. Prosta suma alarmów zwiększyła Recall o 0,13 pkt proc. (przedział 95% od 0 do +0,40). Nie wykazała wiarygodnej poprawy. Warianty bez godziny są zaplanowanym porównaniem pomocniczym. Nie wybieramy zwycięzcy na tej podstawie po otwarciu testu.

## Gdzie system się myli

| Scenariusz | Incydenty | Etap 4 | Reguły po kalibracji | Las |
|---|---:|---:|---:|---:|
| Wiele prób wobec jednego konta | 318 | 286 | 286 | 263 |
| Próby wobec wielu kont | 281 | 251 | 272 | 261 |
| Krótkie, niejednoznaczne serie | 188 | 16 | 3 | 0 |

| Przekrój | Incydenty / zwykłe okna | Trafienia reguł / lasu | Fałszywe alarmy reguł / lasu |
|---|---:|---:|---:|
| Dzień UTC | 603 / 11 493 | 426 / 403 | 223 / 268 |
| Noc UTC | 184 / 3 848 | 135 / 121 | 88 / 69 |
| Wspólny adres (NAT) | 84 / 1 762 | 55 / 55 | 95 / 160 |
| Pozostałe adresy | 703 / 13 579 | 506 / 469 | 216 / 177 |

Dzień i noc oraz rodzaj adresu to dwa osobne podziały tej samej próby. Nocą obecne reguły wykryły 152 incydenty przy 182 fałszywych alarmach. To ważny koszt przejścia na bardziej zachowawcze progi. Przy wspólnym adresie oba detektory po kalibracji znalazły tyle samo incydentów, a las częściej alarmował przy zwykłym ruchu. Rzadki wzorzec aktywności może wynikać z zachowania kilku osób za jednym adresem.

Z 41 375 prób widoczne na czas były 39 195. Pozostałe 1107 uwzględniono tylko przy proxy, 922 dotarły za późno i 151 objęła kwarantanna. W 582 oknach zabrakło odpowiedniej obserwacji, w tym w 7 incydentach. Wśród 780 widocznych incydentów Recall reguł wyniósł 71,92%, a lasu 67,18%. Brak widoczności nie tłumaczy większości pominięć.

## Decyzja dla projektu

Pozostawiamy obecne alerty bez zmian. Największą korzyść w tej próbie dała kalibracja reguł z uwzględnieniem blokad Edge i wspólnych adresów w danych. Krótka seria błędów wygląda podobnie do zwykłej pomyłki, a las uczy się nietypowości bez znajomości intencji użytkownika. Na tym zestawie cech nie uzasadnia to dodatkowych alarmów ani automatycznych blokad.

[Historyczny PoC](../evidence/stage-01/metrics.json) używał innego rozkładu ruchu i bardzo prostej reguły nocnej. Nie należy przenosić jego wyniku na obecny system. Tutaj każde okno ma osobnego klienta, dane pochodzą z jednego generatora i nie ma historii między oknami. Następna hipoteza do niezależnego sprawdzenia to użyteczność zagregowanej historii poprzednich okien. Wymaga nowej symulacji powracających klientów, oceny prywatności i świeżego testu. Obecnego testu nie wolno używać do dostrajania.

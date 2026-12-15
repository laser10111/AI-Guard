# Isolation Forest i porównanie bazowe · AG-044, AG-047

## Zasady przed otwarciem testu

Obie metody dostają te same zliczenia w oknie UTC. Są to sukcesy, błędne hasła, blokady Edge, liczba celów, liczba celów z błędem oraz największa liczba błędów dla jednego celu. Warianty czasowe mają też godzinę UTC, dla lasu zakodowaną przez sinus i cosinus. Identyfikatory służą wyłącznie grupowaniu. Przy braku obserwacji nie ma alarmu. Oceniany jest jeden sygnał na okno. Jest to wspólny pomiar na odrębnych sesjach, bez porównywania liczby komunikatów w interfejsie.

1. **stage4** sprawdza istniejące progi v0.3.0 bez strojenia. Suma logiczna reguł obejmuje 5 błędów na cel, 5 różnych celów z błędem, 3 błędy nocą lub 10 decyzji. Każdy klient występuje w jednym oknie, więc w tym eksperymencie próg ruchomy i próg w pięciominutowym oknie mają taki sam wynik binarny.
2. **rules** wybiera na kalibracji progi kolejno z 3/4/5 błędów na cel, 3/4/5/6 błędnych celów, 2/3/4 błędów nocą lub wyłączenie, 8/10/12/16 decyzji lub wyłączenie oraz 1/2 blokad lub wyłączenie. 99 jest nieosiągalne w generatorze i oznacza wyłączenie. Warunki łączy alternatywa. **rules_no_time** wyłącza warunek nocny.
3. **iforest** dopasowuje 200 drzew na normalnych widocznych oknach. Każde drzewo losuje 256 obserwacji. Krótsza izolacja obserwacji daje większą nietypowość. Używamy ujemnej wartości score_samples zaokrąglonej do 10 miejsc i odrębnego progu. Ustawienia są w protocol.json. **iforest_no_time** powtarza dopasowanie bez obu cech godziny.
4. **hybrid** wspólnie przeszukuje progi reguł i dodatkowy próg lasu, dopuszczając brak dodatkowych alarmów ML. **union** to prosta suma alarmów wcześniej dobranych reguł oraz lasu, bez gwarancji budżetu po złączeniu.

Porównanie główne to iforest i hybrid względem rules. Obecne stage4 oraz prosta suma union są punktami odniesienia bez limitu. Dla dostrajanych metod maksymalizujemy Recall przy FPR ≤ 2% na kalibracji. Remis rozstrzyga mniejszy FPR, następnie pierwsza kombinacja w ustalonej kolejności. Jednakowe oceny lasu rozpatrujemy łącznie. Automatyczny próg scikit-learn nie służy do decyzji.

W kalibracji wybrano dla rules oraz hybrid [5, 4, 4, 99, 2]. Wspólna kalibracja hybrydy nie wybrała dodatkowego progu lasu. Dla lasu samodzielnego wybrano 0,6842807047. Zestaw testowy nie był jeszcze otwierany przy zapisie tego protokołu. Nie zmieniamy konfiguracji po jego obejrzeniu.

## Mierzenie korzyści

Raportujemy macierz pomyłek, Precision, Recall, F1, FPR, koszt dzienny oraz okna wykryte tylko przez jedną metodę. Porównujemy zmiany Recall, FPR i F1 względem rules na tych samych dniach. Przedziały 95% wyznaczamy z 2000 losowań całych dni ze zwracaniem, wspólnych dla metod. Mierzą wahania w tym generatorze przy ustalonym treningu. Nie pokrywają różnic między generatorami ani niepewności co do rzeczywistego ruchu. Przy braku mianownika miara jest niezdefiniowana.

Oceny mają charakter eksperymentalny. Żaden wynik nie zmienia automatycznie reguł, API ani blokowania kont. Modele powstają w pamięci, bez pickle i joblib. Porównanie sprawdza zgodność konfiguracji i skrótów z zamrożonym protokołem. Skróty nie zastępują zaufania do wersji Git.

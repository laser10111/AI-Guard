# AG-082 · protokół eksperymentu na etap 5

15.12.2026 · Plan przed generowaniem nowych zbiorów. Nie uruchomiono detekcji ani nowego uczenia.

## Dlaczego potrzebny jest nowy eksperyment

[Wyniki AG-077](../evidence/stage-01/metrics.json) i generator PoC pozostają historyczne. Przy ziarnie 20261211 zbiór testowy ma 600 okien, z czego 120 zawiera atak. Wszystkie ataki przypadają na 07–21 UTC. Sam warunek godziny przed 06 dał 0 trafień i 42 z 62 fałszywych alarmów (67,7%). W 40 oknach spraying z 619 prób tylko 139 zakończyło się niepowodzeniem. Wygenerowane 480 sukcesów utrudnia interpretację takiego porównania. Po obejrzeniu tych wyników dotychczasowy test nie może być ponownie niezależnym sprawdzianem.

## Dane i jednostka pomiaru

1. Generować wyłącznie fikcyjne sekwencje operacji. Uwzględnić wszystkie godziny, zmiany nocne, weekendy, wspólne adresy, poprawianie literówek i okresy zwiększonego ruchu. Umieścić obie klasy w dzień i noc. Nie generować klasy na podstawie godziny ani kolejności wiersza.
2. Rozdzielić powtarzanie prób wobec jednego konta od rozproszonych prób wobec wielu kont. W spraying planować zwykle jedną lub dwie próby na konto, przewagę niepowodzeń i osobny wariant sporadycznego sukcesu. Uwzględnić różny odstęp czasowy i nieznane konta. Zachować osobną tabelę scenariuszy, poza wejściem dla metod.
3. Porównać intencję generatora z tym, co rzeczywiście dotarło do kolektora. Na próbie kalibracyjnej potwierdzić zgodność symulacji z F05 w laboratorium, także po limitowaniu, opóźnieniu, retransmisji i kwarantannie. Zapisać wersję kontraktu i konfiguracji. Niezgodność liczebności wyjaśnić przed zamrożeniem eksperymentu.
4. Podstawowa jednostka to niepokrywające się okno 5 minut UTC dla pseudonimu klienta w danej instancji. Użyć tylko danych odebranych do chwili decyzji. Obie metody dostają te same liczby sukcesów, błędów, blokad i różnych pseudonimów kont oraz cechy cykliczne czasu. Identyfikatory służą wyłącznie grupowaniu. Oznaczyć brakujące pola v1. Wykluczyć jawne nazwy, etykiety, numer sekwencji i informacje z przyszłości.
5. Jedna decyzja Edge to jedna próba. Powiązać wpis HTTP przez request_id, bez podwójnego liczenia. 429 to ograniczenie, nie wynik sprawdzenia hasła. Samodzielne odrzucenia proxy mierzyć osobno na poziomie usługi, bez przypisywania im osoby. Odzyskiwanie analizować oddzielnie. Raportować udział incydentów bez obserwacji, kompletność i opóźnienia. Podać wyniki dla widocznych okien oraz skuteczność od początku do końca, z brakami jako niewykrytymi incydentami.

## Porównanie przed otwarciem testu

- Utworzyć trzy rozłączne okresy z niezależnymi ziarnami, kontami, adresami i całymi sesjami. Zostawić odstęp na granicach dłuższy niż okno i historia cech. Normalny trening służy dopasowaniu Isolation Forest i przekształceń. Oddzielna kalibracja ma zawierać obie klasy. Nowy test powstaje z odrębnego, wcześniej nieużywanego ziarna po zamknięciu konfiguracji. Sprawdzić duplikaty oraz brak przecieku między częściami.
- Z góry ustalić bazę reguł obejmującą częstość błędów, liczbę celów i blokady. Noc ma stanowić kontekst. Pokazać osobny wariant bez czasu. Dla obu metod przyjąć ten sam cel FPR ≤ 2% na kalibracji, w jego ramach wybrać najwyższy Recall, przy remisie niższy FPR. Jeśli metody nie spełniają celu, zgłosić to bez zmiany celu po fakcie.
- Przed oceną utrwalić commit, wersje pakietów, rozkłady scenariuszy, definicję incydentu, ziarna, progi, zbiór cech i skróty SHA-256 artefaktów. Dopiero wtedy odblokować etykiety testowe. Żadnego doboru progów, reguł, cech czy hiperparametrów na końcowym teście. Kolejna korekta wymaga nowego testu.
- Pokazać TP, FP, TN, FN, Precision, Recall, F1, FPR i liczby alarmów na dobę. Podać liczebności oraz wyniki dla dnia, nocy, NAT i typów incydentów, niepewność oszacować przez losowanie całych dni. Dla zerowego mianownika oznaczyć brak miary. Wnioski ograniczyć do danych syntetycznych.

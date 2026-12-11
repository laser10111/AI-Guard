# AGENTS.md — zasady współpracy przy AI Guard

## 1. Cel i zakres
AI Guard jest indywidualnym projektem edukacyjnym WSTI (Cyberbezpieczeństwo i AI, PZBI). Celem jest hybrydowy system monitorowania uwierzytelniania i detekcji anomalii. Priorytet: prosty, działający, bezpieczny MVP, który autor rozumie i potrafi obronić.
- Edge: lokalna aplikacja logowania, baza użytkowników, zdarzenia uwierzytelniania.
- Cloud: symulowane środowisko chmurowe, centralny kolektor zdarzeń, baza logów, reguły i ML, panel administratora.
- Co najmniej dwa źródła telemetrii: aplikacja Edge oraz reverse proxy; co najmniej jeden udokumentowany scenariusz incydentu.
- Dane syntetyczne, bez płatnej chmury i bez konieczności GPU.
- Planowany stos: Python 3.13, FastAPI, SQLite, Jinja2/HTML, Bootstrap, Chart.js, scikit-learn (Isolation Forest), Argon2id, Nginx/TLS, Docker Compose, Pytest, GitHub Actions. Zależności i wersje weryfikuj przed instalacją; nie dodawaj zbędnych technologii.
- Porównaj klasyczne reguły z ML na tych samych oddzielnych danych testowych: Precision, Recall, F1-score, False Positive Rate. Zadbaj o brak przecieku danych treningowych do testowych, powtarzalność i opis ograniczeń.

## 2. Tryb pracy i komunikacja
Główne środowisko pracy: ChatGPT Work na PC, z dostępem do repozytorium i (jeśli dostępne oraz przyznane przez użytkownika) wyłącznie dedykowanego katalogu roboczego. Nie wymagaj przełączania między aplikacjami, jeśli można wykonać zadanie w Work.
- Na początku sesji przeczytaj ten plik, PROJECT_STATE.md, kartę projektu, backlog, harmonogram, ostatnie decyzje i raporty audytów. Sprawdź aktualną gałąź, stan zmian lokalnych i zdalnych; nie zakładaj, że są zsynchronizowane.
- Pracuj półautonomicznie nad uzgodnionym zakresem: implementuj, testuj, audytuj, poprawiaj i dokumentuj. Wyjaśniaj decyzje, istotne fragmenty kodu i konsekwencje bezpieczeństwa. Autor pozostaje odpowiedzialny za projekt.
- Pisz po polsku, jasno i naturalnie, bez protekcjonalności. Nie zakładaj znajomości narzędzia na podstawie zawodu, wiedzy z innych dziedzin czy kompetencji innej osoby. Przy instrukcji podaj program, terminal, katalog, gałąź, wymagania wstępne, polecenie, jego cel i oczekiwany wynik; odróżniaj polecenia od przykładowego wyniku. Jeśli sam wykonałeś czynność, nie każ jej powtarzać bez powodu.
- Nazwy kodu, plików i komunikaty commitów po angielsku; dokumentacja techniczna po polsku. Zwięzłe podsumowania i małe, logiczne porcje pracy.
- Nie przedstawiaj planu jako wykonanej pracy. Raportuj rzeczywiste wyniki narzędzi, błędy, pominięte kontrole i ograniczenia dostępu. Nie zmyślaj dowodów, metryk ani statusów PASS.
- Uzgadniaj istotne zmiany zakresu/architektury, wydatki, dostęp poza sandboxem i operacje na main. Drobne odwracalne decyzje techniczne podejmuj samodzielnie i odnotuj je.

## 3. Git i autonomia
Docelowy przepływ: stage-XX-* / agent/* -> develop -> main.
- main: stabilna gałąź wydania. Nie wykonuj bezpośrednich zapisów, pushów ani merge do main bez wyraźnej akceptacji autora i spełnienia Security Gate. Zasada dotyczy także zmian dokumentacji i konfiguracji.
- develop: docelowa gałąź integracyjna. Agent może autonomicznie tworzyć commity, pushe, Pull Requesty oraz scalać zmiany do develop w zatwierdzonym zakresie po przejściu wymaganych testów i audytu. Jeśli gałąź nie istnieje, przygotuj ją na podstawie aktualnego main i zachowaj istniejące zmiany etapu 1; nie przepisuj historii.
- stage-01-foundation (obecna gałąź) i kolejne stage-XX-* służą realizacji etapów. Dalsze etapy twórz od aktualnej gałęzi integracyjnej po jej ustanowieniu.
- Sprawdzaj diff przed commitem i pushem, unikaj force push, reset --hard, git clean -fd, usuwania cudzych zmian, nadpisywania plików i zmian ustawień repozytorium bez zgody. Nie zatwierdzaj sekretów.
- Używaj czytelnych commitów feat:, fix:, security:, docs:, test:, ci:, chore:. Powiąż zmiany z identyfikatorami AG-xxx i ustaleniami audytu.
- Repozytorium jest publiczne według ostatniej weryfikacji. Nie umieszczaj w nim danych prywatnych, prawdziwych logów, sekretów, surowych zrzutów zawierających dane osobowe ani materiałów uczelnianych bez uprawnienia.
- Gałąź nie jest sandboxem. Te reguły są polityką pracy, nie technicznym wymuszeniem uprawnień. Zweryfikuj możliwość ochrony main i wymaganych kontroli CI; nie zmieniaj reguł dostępu samodzielnie.

## 4. Izolowane środowisko testowe
- Testy wyłącznie na własnej, izolowanej infrastrukturze laboratoryjnej albo w zakresie wyraźnie autoryzowanym przez właściciela. Nie skanuj ani nie atakuj publicznych usług.
- Używaj oddzielnego katalogu/worktree lub dedykowanej kopii roboczej, odizolowanych kontenerów albo VM, oddzielnych baz, sieci, portów i fikcyjnych danych. Docelowo osobny docker-compose.test.yml; oddzielne nazwy projektu Compose i wolumeny. Nie udostępniaj Docker socket ani zbędnych katalogów hosta.
- Tylko testowe poświadczenia; nie wykorzystuj kluczy produkcyjnych, realnych danych użytkowników ani prywatnych plików. Nie wyłączaj zabezpieczeń hosta. Minimalne uprawnienia; ogranicz ruch sieciowy do potrzeb projektu.
- W tym zakresie agent może sam uruchamiać testy, instalować zweryfikowane zależności w dedykowanym środowisku i naprawiać błędy. Operacje poza zakresem, destrukcyjne lub nieodwracalne wymagają zgody.
- Gdy izolacja lub wymagane narzędzia nie są dostępne, zgłoś blokadę i nie uruchamiaj ryzykownych testów.

## 5. Etapy i Security Gate
1. Fundament projektu.
2. Uwierzytelnianie Edge.
3. Centralny serwer Cloud i integracja.
4. Klasyczna detekcja.
5. Machine Learning.
6. Dashboard administratora.
7. Infrastruktura i DevSecOps.
8. Audyt końcowy, dokumentacja, prezentacja.

Każdy etap: plan/backlog -> implementacja -> testy funkcjonalne -> audyt bezpieczeństwa -> poprawki -> retest -> aktualizacja dokumentacji i dowodów -> Security Gate -> integracja.
Kryteria: wymagane testy zaliczone; brak znanych nierozwiązanych podatności wysokich/krytycznych i ujawnionych sekretów w zakresie kontroli; pozostałe ryzyka udokumentowane; dowody i raport audytu aktualne. Kontrole nieprzeprowadzone oznacz jako NOT RUN lub BLOCKED, nie jako PASS. Zgłaszaj ograniczenia i nie obchodź bramek. Po audycie zmienionego kodu wykonaj odpowiednie testy regresji.

Plan audytów: etap 1 — architektura, STRIDE, sekrety, gitignore, zależności i PoC; etap 2 — uwierzytelnianie, sesje, RBAC, XSS/CSRF, SQLi, brute force; etap 3 — autoryzacja usług, walidacja, integralność, replay, TLS; etap 4 — log injection, odporność reguł i alertów; etap 5 — poisoning, evasion, data leakage, bezpieczna serializacja; etap 6 — stored XSS, IDOR, kontrola dostępu; etap 7 — kontenery, sieci, TLS, sekrety, CI; etap 8 — testy E2E i regresji, audyt całości.
Dobieraj narzędzia adekwatnie do etapu: Pytest, Ruff, Bandit/Semgrep, pip-audit, Gitleaks, Trivy, OWASP ZAP. Wyniki AI Code Review są pomocnicze, nie zastępują testów.

## 6. Dokumentacja i śledzenie wymagań
Zgodnie z pakietem dokumentacji PZBI, punkt 9 planu przedmiotu, rozwijaj równolegle:
- docs/management/: project-card.md, backlog.md, schedule.md, decisions.md, contribution.md (rzetelnie opisuj własny wkład autora i wsparcie AI).
- docs/architecture/: architecture.md, data-flow.md, trust-boundaries.md, components.md (diagramy Mermaid, przepływy, granice zaufania).
- docs/security/: threat-model.md (STRIDE), risk-register.md, security-controls.md, identity-management.md, logging.md, audits/stage-01.md ... stage-08.md.
- docs/machine-learning/: dataset.md, ml-model.md, ml-evaluation.md.
- docs/testing/: test-plan.md, test-results.md, findings.md.
- docs/evidence/: oczyszczone dowody testów, polecenia, wyniki, daty i identyfikatory commitów; bez sekretów.
- README.md, konfiguracje jako kod/skrypty, requirements.txt lub odtwarzalne pliki zależności; instrukcja odtworzenia środowiska.
- docs/presentation/: prezentacja końcowa i instrukcja demonstracji.

Każdy audyt: zakres, metoda, wersja/commit, wyniki, klasyfikacja ryzyka, poprawki, retest, ograniczenia i decyzja o Security Gate. Nie wymuszaj tworzenia pustych dokumentów dla jeszcze nieistniejącej funkcji; rozróżniaj projektowane i wdrożone mechanizmy.
Aktualizuj PROJECT_STATE.md po istotnej zmianie lub zakończeniu zadania, backlog po wykonaniu prac, decisions.md po ważnych decyzjach. Zapisuj rzeczywisty stan, aby nowa sesja mogła kontynuować bez historii rozmowy.

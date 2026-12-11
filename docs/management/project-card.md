# Karta projektu – AI Guard

## 1. Informacje podstawowe

- **Nazwa:** AI Guard
- **Temat:** Hybrydowy system monitorowania logowań i wykrywania anomalii z wykorzystaniem Machine Learning.
- **Uczelnia:** WSTI w Katowicach
- **Specjalność:** Cyberbezpieczeństwo i AI
- **Tryb realizacji:** Indywidualny
- **Autor:** Piotr Ordys
- **Data rozpoczęcia:** 29.11.2026
- **Planowana data zakończenia:** 31.01.2027

## 2. Problem

Tradycyjne systemy monitorowania logowań wykorzystują często statyczne reguły wykrywania zagrożeń. Mogą mieć trudności z identyfikacją nietypowych zachowań użytkowników, które nie przekraczają wcześniej zdefiniowanych progów.

## 3. Cel projektu

Celem projektu jest stworzenie bezpiecznego systemu monitorowania zdarzeń uwierzytelniania, wykorzystującego klasyczne reguły oraz algorytm Machine Learning do wykrywania potencjalnych zagrożeń.

Projekt będzie realizowany zgodnie z zasadami Secure by Design, Shift Left Security oraz DevSecOps.

## 4. Odbiorcy systemu

- Administratorzy systemów informatycznych.
- Specjaliści cyberbezpieczeństwa.
- Małe i średnie przedsiębiorstwa.

## 5. Zakres MVP

- Lokalna aplikacja z systemem uwierzytelniania użytkowników.
- Centralny serwer zbierający zdarzenia bezpieczeństwa.
- Bezpieczna komunikacja pomiędzy komponentami.
- Zbieranie logów z aplikacji i reverse proxy.
- Klasyczne reguły wykrywania podejrzanych logowań.
- Detekcja anomalii za pomocą Isolation Forest.
- Panel administratora prezentujący zdarzenia i alerty.
- Porównanie skuteczności klasycznych reguł z modelem ML.
- Testy funkcjonalne i bezpieczeństwa.
- Dokumentacja techniczna.

## 6. Planowane technologie

| Technologia | Zastosowanie |
|---|---|
| Python 3.13 | Główny język programowania |
| FastAPI | Backend aplikacji i API |
| SQLite | Przechowywanie danych |
| HTML, Bootstrap | Interfejs użytkownika |
| Chart.js | Wizualizacja danych |
| Scikit-learn | Machine Learning |
| Isolation Forest | Detekcja anomalii |
| Argon2id | Hashowanie haseł |
| Nginx | Reverse proxy i TLS |
| Docker Compose | Konteneryzacja i symulacja infrastruktury hybrydowej |
| Pytest | Testy automatyczne |
| Git i GitHub | Kontrola wersji |
| GitHub Actions | Automatyzacja testów i audytów |

## 7. Architektura

System będzie składał się z dwóch logicznie oddzielonych środowisk:

### Edge

Lokalna aplikacja odpowiedzialna za uwierzytelnianie użytkowników i generowanie zdarzeń bezpieczeństwa.

### Cloud

Symulowane środowisko chmurowe odpowiedzialne za odbieranie, przechowywanie i analizowanie zdarzeń oraz prezentowanie wyników administratorowi.

## 8. Bezpieczeństwo

Planowane mechanizmy bezpieczeństwa:

- Szyfrowanie transmisji.
- Bezpieczne przechowywanie haseł.
- Kontrola uprawnień RBAC.
- Uwierzytelnianie komunikacji między usługami.
- Walidacja danych wejściowych.
- Rate limiting.
- Zarządzanie sekretami.
- Segmentacja sieci.
- Rejestrowanie zdarzeń bezpieczeństwa.

Każdy etap projektu będzie zakończony audytem bezpieczeństwa, poprawą wykrytych podatności oraz ponowną weryfikacją.

## 9. Główne ryzyka

| Ryzyko | Działanie ograniczające |
|---|---|
| Nieautoryzowany dostęp do systemu | Uwierzytelnianie i RBAC |
| Ujawnienie sekretów | Zarządzanie sekretami i skanowanie repozytorium |
| Fałszowanie zdarzeń | Uwierzytelnianie źródeł i walidacja danych |
| Niska skuteczność modelu ML | Ewaluacja i porównanie z metodą bazową |
| Nadmierna złożoność projektu | Ograniczenie zakresu MVP |

## 10. Ewaluacja Machine Learning

Do treningu i testowania modelu zostaną wykorzystane dane syntetyczne.

Planowane metryki:

- Precision.
- Recall.
- F1-score.
- False Positive Rate.

Wyniki zostaną porównane ze skutecznością klasycznych reguł detekcji na oddzielnym zbiorze testowym.

## 11. Metodyka realizacji

Projekt zostanie podzielony na osiem etapów:

1. Przygotowanie fundamentu projektu.
2. Implementacja systemu logowania Edge.
3. Implementacja centralnego serwera Cloud.
4. Implementacja klasycznych reguł detekcji.
5. Implementacja Machine Learning.
6. Implementacja panelu administratora.
7. Infrastruktura i DevSecOps.
8. Audyt końcowy, dokumentacja i prezentacja.

Każdy etap obejmuje implementację, testy funkcjonalne, audyt bezpieczeństwa, działania korygujące, ponowny audyt i aktualizację dokumentacji.

## 12. Ograniczenia projektu

- Wykorzystanie symulowanego środowiska chmurowego.
- Wykorzystanie danych syntetycznych.
- Realizacja indywidualna.
- Ograniczony czas realizacji.
- System ma charakter prototypu edukacyjnego, a nie rozwiązania produkcyjnego.

Testy bezpieczeństwa będą wykonywane wyłącznie w kontrolowanym środowisku laboratoryjnym.
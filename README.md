# EuroRadar

EuroRadar porównuje gospodarki 27 państw Unii Europejskiej. Możesz zestawić na mapie i interaktywnym wykresie **dowolne dwa kraje** albo kraj i agregat UE-27. Dane pochodzą z Eurostatu.

**Projekt powstał z wykorzystaniem AI.** AI pomagała w projektowaniu, pisaniu kodu, testach i dokumentacji. W samej aplikacji nie działa model AI: wykresy i porównania powstają z danych Eurostatu według jawnych reguł.

[Otwórz demo EuroRadar](https://euroradar.movingagave16.chatgpt.site)

## Zrzuty ekranu

**Mapa i porównanie PKB: Polska–Czechy**

![Mapa gospodarcza UE, realny PKB Polski i Czech oraz wykres kwartalny](docs/screenshots/mapa-pkb.webp)

**Inflacja: porównanie Polski i Niemiec na wykresie i w tabeli**

![Miesięczny trend inflacji HICP Polski i Niemiec z tabelą wartości](docs/screenshots/inflacja-trend.webp)

## Uruchom lokalnie

Potrzebujesz **Pythona 3.10+** i [uv](https://docs.astral.sh/uv/). Nie potrzebujesz konta, kluczy API, Node.js, Dockera ani osobnego serwera bazy danych.

```sh
git clone https://github.com/grzesiokk/EuroRadar.git
cd EuroRadar
uv run --locked app.py
```

Otwórz **[http://127.0.0.1:8000](http://127.0.0.1:8000)**. Pierwsze uruchomienie tworzy plik `euroradar.sqlite3` i ładuje publiczną migawkę Eurostatu dołączoną do repozytorium. Mapa, wykres, eksport CSV i archiwum działają również offline. Serwer przyjmuje połączenia tylko z tego komputera. Zatrzymasz go przez Ctrl+C.

### Odświeżanie danych

```sh
uv run --locked app.py refresh
```

Polecenie pobiera cztery szeregi z publicznego API Eurostatu i zapisuje je w SQLite. Jeśli któreś źródło nie odpowie lub zwróci niepełny szereg, aplikacja zachowa poprzedni odczyt tego wskaźnika. Nowe dane zobaczysz po przeładowaniu strony. Archiwum rewizji obejmuje **tylko HICP i bezrobocie dla Polski i UE-27** i aktualizuje się po poprawnym pobraniu obu serii. Rozróżnia nowy okres, korektę wartości, uzupełnienie i zmianę flagi jakości. Nie rekonstruuje rewizji sprzed pierwszej lokalnej migawki.

`uv run --locked app.py --port 8080` zmienia port. Aby zapisać bazę w innym miejscu, użyj `--db ścieżka.sqlite3` zarówno przy uruchamianiu, jak i odświeżaniu.

## Wskaźniki

| Wskaźnik | Miara | Częstotliwość |
|---|---|---|
| [Inflacja HICP](https://ec.europa.eu/eurostat/databrowser/product/view/prc_hicp_minr) | Zmiana cen konsumpcyjnych r/r | Miesięczna |
| [Bezrobocie](https://ec.europa.eu/eurostat/databrowser/product/view/une_rt_m) | Udział bezrobotnych w sile roboczej, sezonowo wyrównany | Miesięczna |
| [Realny PKB](https://ec.europa.eu/eurostat/databrowser/product/view/namq_10_gdp) | Zmiana kw./kw., sezonowo i kalendarzowo wyrównana | Kwartalna |
| [Wynagrodzenia godzinowe](https://ec.europa.eu/eurostat/databrowser/product/view/lc_lci_r2_q) | Zmiana nominalnych wynagrodzeń brutto r/r, NACE B–S, po korekcie kalendarzowej | Kwartalna |

Kliknij kraj, aby zmienić porównanie. Najedź na wykres, by odczytać wartości; kliknij go lub użyj strzałek, żeby zmienić okres jednocześnie na wykresie, mapie i w tabeli. Różnice pokazujemy w punktach procentowych. Dane nie są prognozą; kolory na mapie przedstawiają wartość wskaźnika, nie ocenę gospodarki.

## Rozwój i testy

- `app.py`: lokalny serwer HTTP, baza SQLite, archiwum.
- `eurostat.py`: pobieranie i odczyt publicznych danych.
- `europe/`: interfejs, geometria mapy i publiczna migawka startowa.

```sh
uv run --locked python -m unittest discover -s tests -v
node tests/test_europe_ui.cjs  # opcjonalny test interfejsu
```

Kod jest dostępny na licencji [MIT](LICENSE). Zasady ponownego użycia danych i mapy: [DATA-SOURCES.md](DATA-SOURCES.md).

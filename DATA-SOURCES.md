# Źródła i warunki ponownego użycia danych

Licencja MIT projektu dotyczy jego kodu i autorskiej dokumentacji. Nie zastępuje warunków ponownego wykorzystania danych i map źródłowych.

## Komisja Europejska — Eurostat

Źródło danych statystycznych i fizycznych migawek: **Komisja Europejska, Eurostat**. Zob. [warunki ponownego wykorzystania danych Eurostatu](https://ec.europa.eu/eurostat/help/copyright-notice) i [dokumentację API](https://ec.europa.eu/eurostat/en/web/user-guides/data-browser/api-data-access/api-introduction). Warunki zezwalają na ponowne wykorzystanie danych statystycznych w celach komercyjnych i niekomercyjnych z uznaniem źródła; zastosowanie mają ewentualne wyjątki przewidziane dla konkretnego materiału.

| Zbiór | Selekcja i prezentacja |
|---|---|
| [`prc_hicp_minr`](https://ec.europa.eu/eurostat/databrowser/product/view/prc_hicp_minr) | Miesięczny HICP, ogółem, zmiana r/r. |
| [`une_rt_m`](https://ec.europa.eu/eurostat/databrowser/product/view/une_rt_m) | Miesięczne bezrobocie, ogółem, szeregi wyrównane sezonowo. |
| [`namq_10_gdp`](https://ec.europa.eu/eurostat/databrowser/product/view/namq_10_gdp) | PKB realny kw./kw., sezonowo i kalendarzowo wyrównany. |
| [`lc_lci_r2_q`](https://ec.europa.eu/eurostat/databrowser/product/view/lc_lci_r2_q) | Nominalne wynagrodzenia godzinowe brutto r/r po korekcie kalendarzowej; D11, NACE B–S. |

EuroRadar wybiera geografię, okno okresów i podzbiory parametrów API, następnie przekształca dane JSON-stat w szeregi i wizualizacje. Różnice par w punktach procentowych, kolory oraz sposób prezentacji są opracowaniem projektu, nie wskaźnikami publikowanymi przez Eurostat. Adres zapytania i czas pobrania są w plikach migawki.

## Natural Earth

Źródło geometrii: **Made with Natural Earth**, [Admin 0 – Countries, skala 1:50m](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/). Zgodnie z [warunkami Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) dane mapowe Natural Earth są w domenie publicznej. Projekt wybrał obszary i przekształcił wielokąty w uproszczone ścieżki SVG; wynik i skrót SHA-256 źródła znajdują się w `europe/map.json`. Granice mają charakter orientacyjny i nie stanowią stanowiska projektu w sporach.

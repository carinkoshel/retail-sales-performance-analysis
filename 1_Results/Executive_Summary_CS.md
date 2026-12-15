# Pokles tržeb a výkonnost prodejen: shrnutí pro vedení

V zaznamenaných částkách klesly tržby mezi lety 2010 a 2021 o 9,6 %, tedy zhruba stejně jako počet transakcí (−9,5 %); průměrná hodnota transakce (ATV) byla stabilní. Pokud jsou částky v běžných cenách (pracovní předpoklad, nepotvrzený; otázka 1), klesly tržby v cenách roku 2010 o 27,5 %: zhruba z jedné třetiny připadá pokles na nižší počet transakcí a ze dvou třetin na ATV, které nedrželo krok s cenami (−19,9 % v reálném vyjádření). 29 ze 174 prodejen bylo označeno k posouzení a všechny byly personálně pod plánem.

## Zadání a data

Úkolem bylo zjistit, kde řetězec ztrácel tržby a které prodejny vyžadovaly pozornost jako první. Bylo analyzováno 9 souborů CSV: 787 422 řádků souboru transakcí, z nichž 4 řádky z let 2023–2024 byly vyřazeny, tedy 787 418 transakcí (souvislá data od 1. 1. 2010 do 9. 10. 2022; poslední úplný měsíc září 2022; srovnání za celé roky 2010–2021), 174 provozovaných prodejen, 1 730 zaměstnanců a 18 283 zákazníků. Data o produktech, nákladech a marži nebyla k dispozici.

## Postup

Zdroje byly zinventarizovány a načteny s českým národním nastavením, každá tabulka byla profilována a bylo provedeno 51 kontrol kvality. Bylo zaznamenáno 38 problémů s kvalitou dat s řešením každého z nich a byl spočítán index kvality dat 94,8 % (32 pravidel v 7 dimenzích; nejnižší je přesnost, 78,4 %). Region devíti prodejen, který tabulka měst přiřadila chybně, byl opraven podle souřadnic. Model byl přestavěn na hvězdicové schéma a byl navržen model zabezpečení na úrovni řádků.

## Hlavní zjištění

- **Pokles měl dvě části.** Počet transakcí klesl o 9,5 % (63 969 na 57 915). V zaznamenaných částkách se ATV nezměnilo (3 159 na 3 156), ale spotřebitelské ceny vzrostly o 24,7 % (průměrná roční míra inflace, ČSÚ), takže jsou-li částky v běžných cenách, v cenách roku 2010 kleslo reálné ATV o 19,9 % a reálné tržby o 27,5 %. Počet transakcí byl stabilní do roku 2014 a od roku 2015 klesal každý rok.
- **Výkonnost prodejen se lišila 21×.** Tržby na m² se v roce 2021 pohybovaly od 527 do 11 058 a tržby prodejny nesouvisely s její plochou (r = −0,06), takže tržby na m² z velké části odrážejí plochu (log plochy a log tržeb na m²: r = −0,77). 136 ze 174 prodejen mělo tržby nižší než v roce 2010 v běžných cenách (medián −9,7 %), v cenách roku 2010 dokonce 173 ze 174; pořadí prodejen je v obou pohledech stejné.
- **Označené prodejny byly pod personálním plánem.** 29 prodejen splnilo kritéria pro posouzení (spodní kvartil tržeb na m² a růst nejvýše na úrovni mediánu). Označení vybírá prodejny k posouzení podle kritérií stanovených analytikem; neprokazuje provozní nevýkonnost. Všechny byly k 31. 12. 2021, tedy poslednímu dni období tržeb, pod personálním plánem (v průměru o 5,0 osoby, celkem o 144), oproti 43 ze 145 ostatních prodejen (stav k 30. 9. 2022: 33 ze 145). Plán sleduje plochu prodejny, skutečný počet zaměstnanců sleduje tržby (r = +0,95), proto se rozdíl nevykládá jako podobsazení, které způsobilo pokles. 7 prodejen bylo statistickými extrémy.
- **Regiony se podobaly.** Tržby na prodejnu byly od 0,96 do 1,23 mil. Personální plán nesledoval tržby (r = −0,09), zatímco skutečný počet zaměstnanců k 31. 12. 2021 ano (r = +0,95).
- **Zákazníci.** 40,3 % transakcí bylo anonymních; transakce s ID zákazníka měly o 17 % vyšší ATV (3 350 oproti 2 868), což pravděpodobně odráží výběrové zkreslení a nelze to číst jako kauzální efekt.

## Testované faktory

Každý potenciální faktor poklesu byl formulován jako hypotéza, otestován na datech a vyhodnocen (13 hypotéz, strom faktorů na str. 3 dokumentu `Business_Case.pdf`). **Daty nebylo podpořeno:** regionální koncentrace (propadlo všech 14 krajů), velikost prodejny, sezónnost a den v týdnu, delší otevírací doba a rozdíly podle věku, pohlaví či domovského regionu zákazníka. **Asociace, nikoli příčina:** personální obsazení a identifikace zákazníků. **Nelze testovat:** ceny a slevy, sortiment, konkurence, změny prodejen a marketing, protože data o nich chybí. Právě tam leží větší část poklesu (zhruba 69 %).

## Doporučení

1. Posoudit 29 označených prodejen společně s jejich personálním obsazením.
2. Posoudit personální plán podle pracovní zátěže. Zjištění: plán sleduje plochu prodejny (r = +0,96), ne tržby (r = −0,09). Možné vysvětlení: plán se odvozuje od plochy nebo formátu záměrně. Hypotéza: plán podle zátěže (transakce, otevírací doba, formát, doba obsluhy, návštěvnost) by lépe odpovídal potřebě. Doba obsluhy a návštěvnost ve výpisu nejsou, proto se plán do jejich získání nemění; jednotka plánu (osoby nebo FTE) zůstává pracovním předpokladem.
3. Otestovat identifikaci zákazníků v kontrolovaném experimentu s testovacími a odpovídajícími kontrolními prodejnami a porovnat reálné ATV.
4. Vysvětlit, proč reálné ATV nedrželo krok s cenami (jsou třeba data o cenách a řádcích transakcí, která výpis neobsahuje).

## Omezení a otevřené body

- Souvislá data končila 9. 10. 2022 (4 řádky z let 2023–2024 byly vyřazeny); korelace nebyly příčiny; jednotka plánu a plochy skladů nebyly potvrzeny. Reálné výsledky předpokládají, že částky jsou v CZK a v běžných cenách a že obecný index spotřebitelských cen přibližně odpovídá cenám řetězce.
- Otevřené body: monitorovací report v Power BI je navržen, nikoli vytvořen; jeho sesouhlasení se zdrojem a testy zabezpečení na úrovni řádků proto čekají. Upřesňující otázky jsou modelovány s pracovními předpoklady (viz `3_Data_Quality/Data_Owner_Questions.md`).

## Zdroje

- Český statistický úřad: *Průměrná roční míra inflace v ČR v roce 2021 byla 3,8 %* (aktualizováno 12. 1. 2022), https://csu.gov.cz/pak/prumerna-rocni-mira-inflace-v-cr-v-roce-2021-byla-38- (použity roční míry 2011–2021; cenová hladina 2010 = 100 je dopočtena).
- Kontrolní zdroj: OECD, Main Economic Indicators, přes FRED (CPALTT01CZA657N): rozdíl proti ČSÚ nejvýše 0,06 procentního bodu v kterémkoli roce.
- Postup, zdůvodnění a omezení: `5_Reference/CPI_Source_and_Method.md`.

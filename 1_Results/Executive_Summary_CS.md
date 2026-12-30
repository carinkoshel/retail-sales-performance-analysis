# Proč klesly tržby a kde začít: shrnutí pro vedení

**Cvičný případ: data nepocházejí ze skutečné firmy.**

Zaznamenané tržby řetězce klesly mezi lety 2010 a 2021 o 9,6 %. Ubylo transakcí (−9,5 %), jejich zaznamenaná průměrná hodnota se nezměnila. Známí zákazníci neodešli, ale nakupovali méně často. Pokles má celý řetězec; 29 prodejen tvoří 13 % tržeb a 29 % poklesu.

**Doporučení:** potvrdit cenovou bázi dat, posoudit 29 označených prodejen (nejdřív 20 z nich) a zároveň zjistit, proč stálí zákazníci nakupují méně často. Samotné posouzení prodejen by většinu poklesu neřešilo.

## Hlavní zjištění

- **Podle záznamů méně transakcí o stejné hodnotě.** Počet transakcí klesl z 63 969 na 57 915. Do roku 2014 byl stabilní, od roku 2015 klesal každý rok. Průměrná hodnota transakce zůstala kolem 3 150.
- **Zákazníci zůstali, ale nakupovali méně často.** U transakcí s ID zákazníka (60 % všech) klesl počet nakupujících zákazníků o 2,4 % a počet nákupů na zákazníka o 7,6 %. Z těch, kdo nakoupili v letech 2010–2012, nakoupilo 99,7 % i v letech 2019–2021. Anonymní zákazníky spočítat nelze. Náhodně rozložený úbytek transakcí by dal téměř stejná čísla, takže jde o popis poklesu, ne o jeho vysvětlení.
- **29 prodejen je místo, kde začít, ne vysvětlení poklesu.** Mají tržby na m² v nejnižší čtvrtině a růst nejvýše na úrovni mediánu. Jejich tržby klesly o 21,5 %, u ostatních 145 prodejen o 7,8 %. Na ostatní prodejny připadá 71 % poklesu. Nízký růst je součástí pravidla výběru, takže podíl kolem 29 % se dá čekat i při náhodném rozložení růstu mezi prodejny. Prodejny označené podle dřívějších let si později nevedly hůř než ostatní.
- **20 z 29 prodejen má i nízké celkové tržby.** Jejich označení tedy nevysvětluje velikost prodejny, a proto mají přednost. Seznam je v dokumentu `Business_Case.pdf` na str. 3.
- **Personální plán sleduje plochu, ne tržby.** Všech 29 prodejen bylo koncem roku 2021 pod plánem, z ostatních 43 ze 145. Neznamená to, že pokles způsobil nedostatek lidí: skutečný počet zaměstnanců odpovídá tržbám, plán ne.

## Předpoklad, který může závěr změnit

Spotřebitelské ceny za stejné období vzrostly o 24,7 %. Jsou-li částky v běžných cenách, klesly tržby reálně o 27,5 % a zhruba dvě třetiny poklesu připadají na průměrnou hodnotu transakce, která nedržela krok s cenami. Data ale nabádají k opatrnosti: malé, střední i velké transakce jsou v roce 2021 zhruba stejně velké jako v roce 2010, což je při růstu cen o čtvrtinu neobvyklé. Cenovou bázi je proto třeba potvrdit dřív, než se reálné číslo použije pro rozhodnutí.

## Co dál

| # | Krok | Navržený vlastník a termín | Měřítko úspěchu |
|---|---|---|---|
| 1 | Potvrdit, zda jsou částky v běžných cenách | Finance, první dva týdny | Jedno odsouhlasené hlavní číslo |
| 2 | Posoudit 29 označených prodejen, začít 20 prioritními | Regionální manažeři, 1.–60. den | Růst oproti podobným prodejnám, které ještě nebyly posouzeny |
| 3 | Zjistit, proč stálí zákazníci nakupují méně často | Marketing a CRM, 1.–60. den | Nákupy na zákazníka |
| 4 | Porovnat personální plán s pracovní zátěží; do té doby jej neměnit | HR a provoz, 30.–90. den | Rozdíl mezi plánem a zátěží |
| 5 | Vysvětlit vývoj průměrné hodnoty transakce, jen pokud krok 1 potvrdí běžné ceny | Kategorový management, 60.–90. den | Reálná hodnota transakce |

Kraje, sezónnost, dny v týdnu, otevírací doba ani skupiny zákazníků pokles nevysvětlují. Ceny, slevy, sortiment a konkurenci nelze ověřit, protože v datech chybí.

## Spolehlivost a omezení

- Před analýzou proběhlo 37 kontrol a 31 hodnocených pravidel (index kvality dat 94,8 %). Zaznamenáno bylo 28 problémů, 6 zůstává otevřených; jeden je kritický (cenová báze). Výpočet se zastaví, pokud neprojde některá z 23 kontrol typu ano/ne.
- Zdrojem je devět souborů se 787 422 záznamy transakcí. Čtyři záznamy z let 2023–2024 byly vyřazeny, zbývá 787 418 transakcí. Souvislá data končí 9. 10. 2022, takže výsledky popisují toto období, ne současnost.
- Data nepocházejí ze skutečné firmy a zřejmě byla vygenerována: částky jsou rozloženy rovnoměrně, polovina transakcí předchází nástupu zaměstnance a chybí týdenní i sváteční výkyvy. Výsledky tedy ukazují postup, ne skutečný trh. Trendy a podíly jsou spolehlivější než celkové tržby jednotlivých prodejen.
- Zjištění jsou souvislosti, ne prokázané příčiny.

## Zdroje

- Český statistický úřad: *Průměrná roční míra inflace v ČR v roce 2021 byla 3,8 %* (aktualizováno 12. 1. 2022), https://csu.gov.cz/pak/prumerna-rocni-mira-inflace-v-cr-v-roce-2021-byla-38- (použity roční míry 2011–2021; cenová hladina 2010 = 100 je dopočtena).
- Kontrolní zdroj: OECD, Main Economic Indicators, přes FRED (CPALTT01CZA657N): rozdíl proti ČSÚ nejvýše 0,06 procentního bodu v kterémkoli roce.
- Postup, zdůvodnění a omezení: `5_Reference/CPI_Source_and_Method.md`.

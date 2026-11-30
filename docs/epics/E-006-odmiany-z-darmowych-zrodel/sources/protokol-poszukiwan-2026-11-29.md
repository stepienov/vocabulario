# F-003/T-002 — protokół poszukiwań, 29 XI 2026

Dowód dla [E-006/F-003/T-002](../features/F-003-darmowe-zrodla/tasks/T-002-szerokie-wyszukanie-zrodel.md). Zakres tej iteracji: **wyszukanie**, nie nowe testy T-003 ani integracja. [Katalog](./katalog-zrodel-2026-11-29.md) zachowuje pozycje przydatne, nieodpowiednie i wymagające wyjaśnienia; wcześniejsze próby pozostają w [T-001](./badanie-zrodel-2026-11-28.md) i [raporcie częściowym](./szersze-badanie-zrodel-2026-11-29.md).

## Protokół i granice

- Dla każdego z 16 kodów: zapytania angielskie i lokalne, dodatkowe zapytania o właściwe POS/formy, repozytoria/pakiety, katalogi instytucjonalne i publikacje. `pt-br` i `pt-pt` osobno; nie przypisywać wspólnych danych do regionu bez dowodu.
- Wyszukiwanie ogólne: narzędzie `web_search`. Pierwotne dokumenty: `web_fetch` oraz publiczne strony/rejestry. Dalsze tropy w źródłach są sprawdzane, a nie zastępowane opisem z wyszukiwarki.
- Numery stron wyników nie są dostępne w `web_search`. Poprzednie próby DuckDuckGo/Bing nie dały dwóch niezależnych stron; CAPTCHA nie była obchodzona. Bieżąca iteracja sprawdza alternatywy i dokumentuje faktyczny wynik, bez utożsamiania różnych zapytań z dwiema stronami jednego zapytania.
- Licencja kodu nie jest licencją danych. CC BY/SA, GPL/AGPL i wymóg atrybucji nie oznaczają automatycznego odrzucenia; niejasne prawa zachowujemy jako temat oceny T-003/F-008. Nie akceptujemy dodatkowych zobowiązań w imieniu właściciela.
- Warunek zakończenia badania: przejście wszystkich zaplanowanych rodzin i języków, rozwinięcie istotnych nowych tropów, runda poszukiwania znanych pominięć i katalog/macierze ze wszystkimi pozycjami. To nie jest dowód znalezienia wszystkich źródeł internetu.

## Etapy i trwałe zapisy

| Etap | Zakres | Stan i zapis |
|---|---|---|
| 1 | Kontrakt, wcześniejsi kandydaci, F-002 | Zapisano protokół; bazą są dwa wcześniejsze raporty i siatki 16 × 7 |
| 2 | Rodziny wielojęzyczne i rejestry | Zapisano rodziny i oddzielne artefakty; uzupełniono w rundzie 6 |
| 3 | EN, DE, PL, RU | Zapisano kandydatów; ostatnie odnośniki i nieprzejrzane końcówki stron rozliczono w rundzie 6 |
| 4 | ES, FR, IT, PT-BR, PT-PT | Zapisano odrębne źródła, warianty i prawa; dodatkowe tropy oraz blokadę paginacji rozliczono w rundzie 6 |
| 5 | AR, HI, TR, JA, KO, ZH, VI | Zapisano kandydatów i blokady; dodatkowe rejestry i ograniczenia rozliczono w rundzie 6 |
| 6 | Dodatkowa runda znanych źródeł/luk, paginacja | Wykonano; nowe źródła i blokady zapisane poniżej oraz w katalogu |
| 7 | Katalog, kolejka T-003, macierz, kontrola AC | Zakończono; 236 pozycji, pełna kolejka i macierz, kontrola w sekcji odbioru |

Ustalenia są dopisywane po etapie do tego protokołu i katalogu. Jednorazowe skrypty i surowe odpowiedzi wyłącznie w ignorowanym `.local/`; dokumenty nie wymagają dostępu do nich, aby zrozumieć wnioski.

## Baza językowa

Kody: `ar`, `de`, `en`, `es`, `fr`, `hi`, `it`, `ja`, `ko`, `pl`, `pt-br`, `pt-pt`, `ru`, `tr`, `vi`, `zh`. Kategorie: `verb`, `noun`, `adj`, `adv`, `pron`, `det`, `num`; zgodnie z [F-002](../features/F-002-siatki-odmian/README.md). Brak ogólnej fleksji w ZH/VI lub JA/KO nie oznacza braku słowników: szukamy również rzeczywistych form warunkowych, a nie wymyślonych paradygmatów.

## Etap 2 — rodziny i rejestry

Zapytania `web_search`:

1. `Open multilingual full form inflection lexicons morphology datasets MorphyNet UniMorph Apertium GiellaLT FreeLing Unitex SIGMORPHON Lexical resources licenses`
2. `Free open source morphology generation libraries multilingual Pattern SimpleNLG mlconjug3 verbecc conjugation datasets license data`

Przeczytano: tabelę i README UniMorph dla wszystkich znalezionych języków aplikacji; `.gitmodules` Apertium; README i podział wyjątków FreeLing COPYING; katalog języków Unitex; DBnary dataset; ACoLi overview; README Pattern, SimpleNLG i verbecc; strony Wikidata i Kaikki. GitHub API: **paginowana pełna lista publicznych repozytoriów GiellaLT**, dopasowanie dokładnych kodów i odczyt znalezionych LICENSE. CLARIN lexical-resources zwrócił 502 — pozostaje do alternatywnego sprawdzenia w etapie 6.

Ważne nowe tropy: **DBnary morphology**, pozostałe repozytoria UniMorph, słowniki FreeLing z różnymi prawami, moduły Apertium, GiellaLT i odrębne SimpleNLG dla języków. Zachowano także korpusy UD i słowniki Hunspell jako pomocnicze, bez deklaracji pełnych paradygmatów.

Paginacja ogólna: Brave udostępnił rzeczywistą stronę `offset=1` dla `open free inflection morphological lexicon Polish`; odczytano tropy ACL Wiki/SGJP/Morfeusz. Późniejsza próba `offset=0` przez zwykły klient HTTP zwróciła 429; nie próbowano obchodzić ograniczenia. Mojeek `s=11` zwrócił 403. Rozwinięcie tego protokołu pozostaje w etapie 6, z respektowaniem ograniczeń.

## Etap 3 — EN, DE, PL, RU

Dokładne zapytania `web_search`:

- EN: `English open inflection dictionary lexicon word forms datasets AGID SCOWL WordNet SPECIALIST LemmInflect inflect pyinflect irregular plural comparative free license`.
- DE: `Deutsche offene Flexionslexika Morphologie Morphy SMOR DEMorphy GermaLemma Germanet CELEX Flexion Konjugation Daten Lizenz kommerziell`.
- PL: `Polskie darmowe źródła odmiany słownik API SGJP PoliMorf Morfologik Morfeusz WSJP SJP pl Dobry słownik ClarIN licencja dane fleksyjne`.
- RU: `Русский открытый словарь словоформ склонение спряжение AOT OpenCorpora pymorphy rnnmorph UDAR russian morphology dict license GPL CC BY коммерческий`.
- Dalsze tropy: `Zmorge Morphisto DeLex MucLex German morphological lexicon download license`; `Russian UDAR morphological analyser GitHub mystem Yandex license free commercial`.

Brave: wzorzec `https://search.brave.com/search?q=open+free+inflection+morphological+lexicon+{English|German|Polish|Russian}&offset={0|1}`. Odczytano obie odrębne strony każdego zapytania, na razie pierwsze 6500–14000 znaków; **nie przedstawiamy tego jako pełnego przejrzenia stron**. Końcówki wymagają przejścia w rundzie 6. Przykłady różnych wyników: DE strona 1 DeLex/DEMorphy/Morphisto, strona 2 MucLex/Zmorge; PL strona 1 PoliMorf/META-SHARE/IPIPAN, strona 2 ACL Wiki/SEJFEK; RU strona 1 StimulStat/pymorphy2, strona 2 UW/pymorphy3.

Pierwotne odczyty: AGID (format i copyright/source), NIH terms, pyInflect README, inflect README, Morphy/Naber i German POS README, SMOR official license, DEMorphy i słownik/tagset/licencja narzędzia, SJP.PL obie rodziny pobrań, IPI PAN PoliMorf/SEJF/LRT, WSJP, Morfologik, gramdict README, AOT→nlp_base, trop UDAR. Wyniki utrwalono jako S070–S107. **Nowa ważna rozbieżność**: bieżące dane Naber CC BY-SA 4.0, starszy słownik FreeLing CC BY-SA 3.0.

Transport Morfeusz `.../doc/license/en` nie powiódł się; publiczne starsze dowody nadal zachowane. Yandex i zgadywany stary URL UDAR zwróciły 404; odnaleziono rzeczywiste repo UDAR `reynoldsnlp/udar` przez wyszukiwarkę. Powtórzenie zwykłego klienta Brave po długiej przerwie: 429 bez `Retry-After`, bez kolejnych prób tego klienta. Odczyty `web_fetch` udostępniają wyniki; nie twierdzimy, że były bezpośrednią żywą sesją wyszukiwarki.

## Etap 4 — języki romańskie

`web_search`, dokładne zapytania:

| Kod | Angielskie | Lokalne |
|---|---|---|
| fr | `French open inflection lexicons Lefff Morphalou Lexique Verbiste Grammalecte conjugation dataset license` | `français lexique formes fléchies pronoms déterminants adverbes numéraux API dictionnaire libre licence Morphalou Lefff` |
| it | `Italian open morphology inflection dictionary CoLFIS Morph-it simpleNLG conjugation license` | `italiano dizionario forme flesse coniugazione declinazione verbi sostantivi aggettivi pronomi numerali dati API licenza aperta` |
| es | `Spanish free inflection lexicon Spanish Resource Grammar es-conjugator SimpleNLG-ES dataset license` | `español diccionario morfológico flexiones conjugaciones pronombres determinantes numerales API datos abiertos licencia` |
| pt-br | `Brazilian Portuguese open morphological lexicon MorphoBr LexPorBR DELAF inflection dictionary license` | `português brasileiro léxico flexionado conjugação dados dicionário MorphoBr Unitex DELAF licença API` |
| pt-pt | `European Portuguese morphology lexicon LABEL-LEX Dicionario Aberto LX inflection dictionary license` | `português europeu português Portugal léxico flexão dicionário aberto API conjugação pronome artigo numeral licença` |

Dodatkowo `European Portuguese LX Morphology LX-Suite PALAVRAS free license inflection dictionary`. Sprawdzono oryginalne strony ALMAnaCH (Lefff, Alexina/downloads), Lexique, LABEL-LEX, Dicionário Aberto i dokumentację API, Grammalecte; README MorphoBr, mirror Unitex-BR oraz forków SimpleNLG ES/IT/DE. Pełna lista katalogów Unitex z GitHub API potwierdza konkretne ścieżki i oddzielne PT-BR/PT-PT. Trop SimpleLEX-IT zachowano osobno. Opracowane wyniki: S110–S148.

Ograniczenia: Morphalou frontend daje szkielet JS — wykorzystano indeksowaną dokumentację oraz pozostawiono identyfikację aktualnego archiwum T-003. CoLFIS i hosty Verbiste niedostępne, starszy Morph-it host DNS failure. Nie uznano tego za brak źródła. `SimpleNLG-BP/README.md` 404 — pozostaje znalezienie właściwej nazwy pliku. Lefff EN/FR ma sprzeczne nazwy licencji, więc nie zatwierdzono dowolnej z nich.

## Etap 5 — pozostałe języki

`web_search`, dokładne zapytania:

| Kod | Angielskie | Lokalne |
|---|---|---|
| ar | `Arabic open morphological generation lexicon CAMeL Morph Qutrub AraMorph ElixirFM Buckwalter free data license` | `معجم تصريف عربي مفتوح المصدر أسماء أفعال ضمائر صفة قطرب صرف بيانات API مجاني ترخيص` |
| hi | `Hindi open morphology generation inflection lexicon MorpHIN hindi_gen IIT Bombay data license` | `हिन्दी रूपिम शब्दकोश क्रिया संज्ञा सर्वनाम विशेषण रूपांतरण खुला स्रोत डेटा रूप निर्माण` |
| tr | `Turkish open inflection generation dictionary TRmorph Zemberek Starlang morphology data license` | `Türkçe açık kaynak çekim sözlüğü fiil isim sıfat zamir zarf sayı ekler morfoloji veri API lisans` |
| ja | `Japanese open conjugation lexicon J-UniMorph kamiya-codec UniDic Sudachi Juman IPADIC license` | `日本語 活用 辞書 動詞 形容詞 助動詞 データ 公開 API ライセンス 商用 UniDic` |
| ko | `Korean open conjugation dictionary lexicon Sejong Kiwi korean conjugation API data license` | `한국어 활용 사전 동사 형용사 불규칙 공개 데이터 API 라이선스 국립국어원` |
| zh | `Chinese open dictionary morphology word forms CC-CEDICT Unihan OpenCidian dictionary data license` | `中文 开放词典 词形 变化 动词 形容词 名词 词库 数据 API 商用 许可` |
| vi | `Vietnamese open dictionary morphology word forms VnLex vntudien data API license` | `tiếng Việt từ điển mở dữ liệu biến đổi từ động từ danh từ tính từ API giấy phép thương mại` |

Dodatkowe zapytania: `MorpHIN Hindi morphological analyzer generator open license dataset Github`; `dongsa dictionary Korean conjugation GitHub npm dongsa license`. Lokalny HI zwrócił również niemiecki conjugator w hindi oraz stronę gramatyczną — **nie uznano tych wyników za źródła Hindi**.

Pierwotne odczyty: Camel Morph (różne frozen releases/live on-demand), Sarf, ElixirFM, Qalsadi, ar-conjugation; hindi_gen i IIT Bombay; TRmorph i Starlang; Kamiya-codec, J-UniMorph, UniDic, SudachiDict, JUMAN; Kiwi, NIKL portal i Sejong/pySejongFrame; MDBG/CC-CEDICT, Unicode Unihan, THUOCL; README minhqnd/dictionary i jego źródła. Wcześniejsze Qutrub/Zemberek/PyKatsuyou/korean-word-data pozostają wyłącznie dawnymi próbami, nie nowymi testami.

Ważne nowe ustalenia: **TRmorph ma odrębny GiellaLT external model**, którego ścisły filtr kodu nie obejmował. **UniDic i SudachiDict** oferują jawne typy/formy, ale nie dają automatycznej zgody na wszystkie komponenty. **NIKL ma dwa odrębne API**, nie jeden umowny słownik. **Aktualny CC-CEDICT jest CC BY-SA 4.0** mimo indeksów 3.0. S210 deklaruje mieszankę źródeł GPL oraz CC BY-SA i przykłady AI — nie zatwierdzono całej pochodnej.

## Etap 6 — kontrola pominięć i ograniczenia wyszukiwania

Wykonano kolejne zapytania ogólne, kontrolę znanych nazw, rejestrów i odnośników do źródeł. W pierwszych etapach zapisano stan pośredni; poniższe ustalenia go uzupełniają, nie udają wykonanych wcześniej odczytów.

### Dodatkowe zapytania i odczyty

Dokładne zapytania angielskie uzupełniające EN/DE/PL/RU:

- `English inflection morphology dictionary dataset API open source legal commercial irregular verb noun adjective adverb pronoun determiner numeral`
- `German inflection morphology dictionary dataset API open source legal commercial noun adjective pronoun determiner numeral`
- `Polish inflection morphology dictionary dataset API open source legal commercial noun adjective adverb pronoun numeral`
- `Russian inflection morphology dictionary dataset API open source legal commercial verb noun adjective adverb pronoun numeral`

Dodatkowe zapytania rejestrowe i kontrolne:

- `site:zenodo.org inflection lexicon Chinese Vietnamese Korean Hindi Arabic Turkish Japanese`
- `site:huggingface.co/datasets inflection morphology dictionary Polish Russian German Spanish French Italian Portuguese`
- `AlKhalil Morpho Sys 2 Arabic morphology generator download open licence`
- `English inflection dictionary API Wordnik dictionaryapi word forms free license`
- `Netzverb verbformen data dictionary license CC BY-SA API inflection German`
- `Polish inflection dictionary SJP WSJP Grammatical Dictionary SGJP SEJF API open dataset`
- `Spanish open verb conjugator GPL MIT conjugate SpanishDict RAE license`
- `French Verbiste conjugation LGPL dictionary XML GitHub original`
- `Italian ItLex Alexina morphology inflection free lexicon download`
- `Hindi pronoun numeral determiner adverb inflection dictionary Anusaaraka MorpHIN free`
- `Japanese conjugation dictionary UniDic JUMAN J-UniMorph free open alternatives`
- `Korean open dictionary conjugation irregular pronoun numeral free Urimalsaem API`
- `Chinese Vietnamese lexicon word variants reduplication dictionary free data OpenCidian VnLex`
- `CoGrOO original Portuguese morphological dictionary lexicon source license Apache`
- `Ho Ngoc Duc Free Vietnamese Dictionary dict data original download informatik uni leipzig`
- `Jspell ptBR Portuguese dictionary source github license cogroo`
- `DeLex MucLex Morphisto lexicon official download github GPL CC license`
- `CELEX English German lexical database commercial license free XTAG CatVar`
- `EsPal Spanish lexical database free download dictionary inflected forms license`
- `MeCab-ko-dic original bitbucket eunjeon license dictionary inflect.csv`
- `CatVar categorial variation database University Maryland license download XTAG morphology lexicon`
- `Italian ItLex open full form lexicon download`
- `Portuguese LexPorBR VERO ViPEr free lexical resources licence morphology download`
- `Verbiste English morphology XTAG morphological database free license University Pennsylvania XTAG download lexicon`

Ostatnia kontrolna seria:

- `VERO Portuguese spelling dictionary LibreOffice legal LGPL Jspell morphology`
- `ViPEr Portuguese verb lexical resource free LGPL licence download`
- `ItLex Italian Alexina lexicon download free morphological`
- `MucLex DeLex DWDSmor Zmorge German open morphology lexicon alternative full forms`
- `Hindi open inflection lexical resources Anusaaraka hindi_gen MorpHIN Apertium free morphology`
- `Arabic free morphology lexicon ElixirFM AlKhalil Buckwalter AraMorph Arramooz Ayaspell`
- `French Spanish Italian Portuguese open inflection lexical databases GLAWI GLAFF Morph-it Lefff LABEL-LEX MorphoBr`
- `Japanese Korean free inflection paradigm data lexicon Kamiya JUniMorph UniDic IPADIC Kiwi Klex dongsa`
- `Chinese Vietnamese free dictionary grammatical word form data Wiktionary CC-CEDICT vntk FVDP OpenCidian`

Nazwa w zapytaniu nie dowodzi znalezienia osobnego źródła. Np. `ItLex` nie zostało potwierdzone jako odrębny otwarty artefakt; wyniki prowadziły do płatnego ILC i innych włoskich leksykonów. DE kontrola zwróciła też słowo „Zmorge” w DWDS — odrzucono ten nietrafny wynik. Nie utożsamiono Sanskrit generatora SAMSADHINI z Hindi; odnaleziono właściwy moduł `new_hnd_mo` Anusaaraka.

Pierwotne odczyty i rozwinięcia:

- **FR:** GLAWI i GLÀFF, odrębne formaty/prawa; conjugation-fr potwierdza pochodzenie z Verbiste i deklarację GPL-2-or-later bazy. Nie uznano wrappera za nowy niezależny słownik.
- **DE:** DWDSmor README doczytano do License, **Open Edition GPL-2 versus full DWDS Edition individual rights**; MucLex README potwierdza CC BY-SA 3 dla danych i MPL parsera; Netzverb udziela CC BY-SA 4 tylko oznaczonym treściom, nie całej stronie. Duden pozostaje W, dwie zgadywane ścieżki AGB 404.
- **PL:** polish-inflection README i osobny pakiet danych, SGJP jako proweniencja. Naprawiono błędne przypisanie BSD do całego SGJP/Morfeusza: wcześniejszy T-001 nie potwierdził tych praw.
- **IT:** SimpleLEX-IT README ujawnia **NC**, z błędną/niejednoznaczną nazwą SimpleNLG-IT; nie zatwierdzono komercyjnego użycia. CompL-it ma oryginalny README i release oraz składowe LexicO/M-GLF/UD, których prawa są osobne. Obie wskazane ścieżki CLARIN-IT zwróciły 404. ELRA-L0006 pokazuje płatną ofertę, nie tylko dawną etykietę Academic NC.
- **PT:** SimpleNLG-BP ma README **bez rozszerzenia** — odczytano, licencja nadal nieustalona. CoGrOO README prowadzi do Jspell-BR, jego README do oryginalnego Jspell-PT; nie przeniesiono Apache CoGrOO na słowniki Jspell. VERO README danych wskazuje LGPL-3/MPL, LexPorBR CC BY-NC-SA 4. ViPER indeks CLARIN wskazuje CC BY-NC-ND, odczyt 502.
- **AR/HI:** pierwotne LDC Buckwalter v1 deklaruje GPL-2 i bezpłatny web download na wniosek, lecz wzmianka commercial licensing wymaga wyjaśnienia. AlKhalil strona ma Source/JAR/Rest API i copyright, nie jasną zgodę danych/kodu. Anusaaraka `new_hnd_mo/README` dokumentuje generację i PRON/parsarg.
- **JA/KO:** pełna paginowana lista repozytoriów Apertium ujawniła JA/KO poza released collection oraz VI szkielet. Odczytano JA/KO README z TODO w testach; VI `dev` zawiera tylko `vie.speling.txt`, nie potwierdzony model. KoNLPy ma prawdziwy **index.json**, nie zgadywany index.xml: osobne deklaracje słownika KOMORAN i MeCab-ko-dic. KOMORAN i OpenKoreanText README/licencje nie dają automatycznego prawa do każdego modelu. Urimalsaem to **trzecie** API NIKL; odczytano wymagany key, XML/JSON i search/dict.
- **RU/ZH/VI:** ruMorph/rumorph-wiktionary mają oryginalne README i przypięty snapshot ruwiktionary, ale cały ruMorph zawiera też OpenCorpora. OpenCidian data README i schema opisują glosy/readings/classifiers, nie fleksję. Nie pomylono go z niezwiązanym repozytorium o tej samej nazwie (aplikacja notatek). FVDP `/Dict/` i wskazana przez indeks `/TD/td/...` 404. Agregator NhanAZ-Drops SOURCES ujawnił Underthesea UVD, wordlists, Hunspell-VI, OMW i mirrory; zachowano oryginalne linki i nie przyjęto jego `use`/CC0 jako naszej zgody.
- **Rejestry:** ACL/ALMAnaCH, META-SHARE/ELRA, PORTULAN/CLARIN-IT, IPI PAN, NINJAL/NIKL, KoNLPy, Zenodo/Hugging Face oraz GitHub/PyPI/npm wykorzystano jako alternatywy. CLARIN lexica zwracał 502; nie deklarujemy przejrzenia całego tego portalu. `morph_features` HF ma **form–features–segments, bez lemma** i osobne prawa języków — to pochodna, nie gotowy zamiennik oryginalnego UniMorph. Lexibank/CatVar to inne relacje leksykalne, nie paradygmaty.

### Paginacja: czego faktycznie nie przejrzano

`web_search` nie udostępnia numerowanej paginacji, zwykle zwracał 1–2 wyniki. Nie liczymy dwóch zapytań ani dwóch fragmentów jednej strony jako dwóch stron. Historyczne DDG CAPTCHA, Bing `first=1/11` z identycznymi/niedziałającymi wynikami i Mojeek 403 nie spełniły tego kryterium.

Brave najpierw udostępnił dwie odrębne strony EN/DE/PL/RU, lecz odczytano tylko początki. Późniejszy zwykły klient HTTP dostał 429, także po długiej przerwie (brak `Retry-After`); zaprzestano tego klienta. Następnie również `web_fetch` dla **Spanish/French, offset 0/1**, zwrócił 429. Zaprzestano dalszych żądań do tego hosta, bez zmiany tożsamości/klienta dla obejścia limitu. Końcówek wcześniejszych stron nie odczytano.

Alternatywy ogólne: Google `q=free+morphological+lexicon+English+download&start=0/10` przekierował do `ucbcb=1`/enablejs i obfuskowanego JS, bez czytelnych wyników; nie uznano kodu JS za listę wyników. Yahoo Japanese `b=1/11` przekierował do `_bv/v.gif`/HTTP 500. Nie obchodzono żadnego ograniczenia. Zamiast porzucić badanie rozszerzono ukierunkowane zapytania i śledzenie rejestrów/odnośników; **to alternatywa, nie wykonana paginacja**.

Wszystkie poniższe odczyty i zapytania: 29 XI 2026. „Po globalnym 429” oznacza celowo niewykonaną serię Brave, **nie** indywidualną odpowiedź tego języka.

| Kod | Strony ogólne | Rzeczywista alternatywa i konkretne tropy |
|---|---|---|
| en | Brave offset 0/1 częściowo; Google start 0/10 bez wyników | EN zapytania, AGID/NIH/WordNet/XTAG/MorphAdorner, API Wordnik/Oxford, UniMorph EN/MorphyNet, PyPI/UD/Hunspell |
| de | Brave offset 0/1 częściowo | DE+EN zapytania, Naber/Morphy/DWDSmor/MucLex, ACL/DeLex/Morphisto, Netzverb/Duden, UniMorph DE/FreeLing/Apertium/GiellaLT |
| pl | Brave offset 0/1 częściowo | PL+EN zapytania, IPI PAN/PoliMorf/SEJF, SGJP/Morfologik/SJP/WSJP, PyPI polish-inflection, UniMorph PL i rozbieżność MorphyNet PL |
| ru | Brave offset 0/1 częściowo | RU+EN zapytania, OpenCorpora/gramdict/AOT/UDAR, OpenRussian, HF ruMorph snapshot, UniMorph RU/GiellaLT/FreeLing |
| es | Brave offset 0/1: 429 | ES+EN zapytania, SRG/FreeLing/UniMorph, conjugate-esp, SimpleNLG-ES, EsPal, GiellaLT external |
| fr | Brave offset 0/1: 429 | FR+EN zapytania, ALMAnaCH/Lefff, ORTOLANG/Morphalou, CLLE/GLAWI/GLÀFF, Lexique/Grammalecte/Verbiste |
| it | Dalsze Brave zaniechano po globalnym 429 | IT+EN zapytania, Bologna/Morph-it/CoLFIS, ELRA/CompL-it/CLARIN-IT, SimpleLEX NC, FreeLing/Unitex/UniMorph |
| pt-br | Jak wyżej; brak dwóch odczytanych stron | BR+EN zapytania, NILC/Unitex-BR/MorphoBr, CoGrOO/Jspell-BR/VERO/LexPorBR, BR SimpleNLG |
| pt-pt | Jak wyżej; brak dwóch odczytanych stron | PT+EN zapytania, LABEL-LEX/Jspell-PT/Unitex-PT, Dicionário Aberto API, PORTULAN/LX/ViPER; brak potwierdzonego BR/PT w por/Kaikki |
| ar | Jak wyżej; brak dwóch odczytanych stron | AR+EN zapytania, CAMeL releases/Calima, LDC Buckwalter/AlKhalil, Qutrub/Sarf/ElixirFM, UniMorph AR/Unitex/Apertium |
| hi | Jak wyżej; brak dwóch odczytanych stron | HI+EN zapytania, CFILT/IIT Bombay, hindi_gen/Anusaaraka, UniMorph HI/Apertium/GiellaLT; Sanskrit odrzucono jako ogólny HI |
| tr | Jak wyżej; brak dwóch odczytanych stron | TR+EN zapytania, TRmorph/Zemberek/Starlang/TDK, UniMorph TR, external GiellaLT; kod/lexicon osobno |
| ja | Jak wyżej; Yahoo b=1/11 HTTP 500 | JA+EN zapytania, NINJAL/UniDic/MeCab-IPADIC/Sudachi/JUMAN, J-UniMorph/Kamiya/PyKatsuyou/JMdictDB, dodatkowe Apertium JA |
| ko | Po globalnym 429; brak dwóch odczytanych stron | KO+EN zapytania, NIKL **Basic/Standard/Urimalsaem**, Sejong/Kiwi/KoNLPy index.json/KOMORAN/MeCab-ko/Klex, Apertium KO |
| zh | Jak wyżej; brak dwóch odczytanych stron | ZH+EN zapytania, MDBG/CC-CEDICT/Unicode/THUOCL, Youdao API, OpenCidian, Apertium/Unitex; nie przypisano EN wordFormats do ZH |
| vi | Jak wyżej; brak dwóch odczytanych stron | VI+EN zapytania, viwiktionary i enwiktionary, FVDP/vntk/Underthesea/mirrory, OpenCidian/CVDICT; listy/znaki odróżniono od warunkowych form |

## Etap 7 — odbiór T-002

| AC taska | Dowód i granica |
|---|---|
| 1: protokół dla 16 kodów i klas źródeł | Zapytania etapów 2–6, tabela 16 kodów i pierwotne odczyty; ograniczenie dwóch **pełnych** stron jest jawne, zastosowano udokumentowaną alternatywę dopuszczoną w pkt 4 sposobu pracy |
| 2: jednoznaczni kandydaci, prawa/pochodzenie osobno | [Katalog](./katalog-zrodel-2026-11-29.md), ID/oryginały/datowanie, P/W/N i przyczyny; nieznane wartości i poziom odczytu jawne, źródła z dawnych prób zachowane |
| 3: macierz 16 × 7, deklaracje/próby/luki | [Macierz](./katalog-zrodel-2026-11-29.md#macierz-16--7): D/E/?/invariant zgodnie z wykonanym F-002; BR/PT bez fałszywego dowodu regionalności |
| 4: kolejka z linkiem do każdego wpisu | [Kolejka T-003](./kolejka-zrodel-2026-11-29.md), obejmuje również N; rodziny/pochodne oznaczone, nie liczba niezależnych baz |

Zakończenie oznacza wykonanie zaplanowanego szerokiego wyszukania i kontroli znanych pominięć, **nie formalny dowód wyczerpania internetu**. Ostatnie serie dawały głównie powtórzenia i pochodne, ale również dalsze źródła VI — wszystkie zapisano. Nie stwierdzamy, że dalsze poszukiwania nie mogą nic wnieść ani że reviewer na pewno nie znajdzie pominięcia.

Nieznane prawa/konkretne pliki/formy wskazane jako W pozostają pracą **T-003/F-008**, a nie udawanym ukończonym testem. Nie wykonano nowych testów słowników/generatorów, integracji, deployu, resetu danych ani płatnych wywołań.

### Kontrola końcowa dokumentacji

- Automatycznie sprawdzono **236 unikalnych ID i kotwic**, oceny (50 P / 164 W / 22 N), brak brakujących odwołań i dokładnie jeden link kolejki do każdego wpisu.
- Sprawdzono **16 wierszy × 7 kategorii**, brak pominiętych/powtórzonych kodów i zgodność wszystkich sześciu komórek `invariant` z rzeczywistymi manifestami F-002; pozostałe 106 są `conditional`.
- Sprawdzono względne linki raportów/tasków/indeksów, strukturę tabel i białe znaki także nowych, jeszcze nieśledzonych raportów. `git diff --check` przeszedł; ostrzeżenia LF→CRLF nie oznaczały błędu.
- Kontrola porównawcza kandydatów tabel dwóch wcześniejszych raportów ujawniła dwa brakujące wpisy: **it-conjugator API oraz PKU Chinese grammar dataset**. Dopisano S266/S267, zachowano blokady; uzupełniono oryginalne aliasy dokumentacji Morph-it/APy i poprawiono źródłowe repo Morph-it UD. Nie uznano nowych linków za nowe próby.
- T-002 ma status `done`, T-003 i F-003 pozostają `in_progress`. Walidacja była dokumentacyjna; nie uruchamiano CI aplikacji/APK, nie zmieniano kodu aplikacji.

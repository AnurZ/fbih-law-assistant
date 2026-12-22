# Search results

57 answerable questions, 13 that must be refused.
With 57 questions, one question is about 2%, so small differences mean little.

| Method | Right provision first | In top 3 | In top 6 | MRR | Time per question |
|---|---|---|---|---|---|
| keyword | 26% | 35% | 42% | 0.32 | 0 ms |
| vector | 65% | 89% | 93% | 0.77 | 288 ms |
| hybrid | 37% | 56% | 74% | 0.50 | 223 ms |
| rerank | 79% | 91% | 95% | 0.85 | 5347 ms |

The language model gets the whole articles of the first 6 results, not only the stav that was found. That way it sees a right provision for 55 of 57 questions.

## Refusing by score

Threshold in use: 0.0042 (suggested by the dev half: 0.0042).
On the test half it stops 67% of off-topic questions before the language model and wrongly stops 7% of real ones. The model has to catch the rest.

## Where the best method was not first

- Završio sam smjenu u 23h, a sutra počinjem u 7h. Je li to dozvoljeno? (2026-12-22): expected 45(1), first result 40(1), right one not in the first 10
- U kojem roku moram javiti firmi da sam bolestan? (2026-12-22): expected 72(5), first result 56(1), right one at 2
- Koliko najviše dana smije proći između dvije plate? (2026-12-22): expected 79(1), first result 45(1), right one at 3
- Razbio sam firmin laptop i sad mi odbijaju od plate bez pitanja. Je li to legalno? (2026-12-22): expected 82(1), first result 171(1) t. 46, right one not in the first 10
- Firma mi daje otkaz. Koliko najmanje mora trajati otkazni rok? (2026-12-22): expected 105(1), first result 105(3), right one at 2
- Koliko godina imam da tražim neisplaćene plate? (2026-12-22): expected 115, first result 80(1), right one at 2
- Radim bez ikakvog papira. Šta to znači za moj radni odnos? (2026-12-22): expected 24(3), first result 20a(1), right one at 3
- Kolika je kazna firmi koja drži radnike na crno? (2026-12-22): expected 170(1), 170(2), first result 171(1) t. 26, right one at 4
- Hoću li i ja platiti kaznu ako me inspekcija nađe da radim neprijavljen? (2026-12-22): expected 170(4), first result 171(1) t. 16, right one at 2
- Može li petnaestogodišnjak raditi preko ljeta? (2026-12-22): expected 20(2), 20(1), first result 38(3), right one at 3
- Imam 27 godina i još studiram. Mogu li potpisati studentski ugovor o povremenim poslovima? (2026-12-22): expected 166a(5), first result 166a(2), right one at 4
- Moram li prvo pisati firmi prije nego što je tužim za neisplaćenu platu? (2026-12-22): expected 114(3), first result 80(1), right one not in the first 10

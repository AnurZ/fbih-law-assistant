# Search results

96 answerable questions, 20 that must be refused.
With 96 questions, one question is about 1%, so small differences mean little.

| Method | Right provision first | In top 3 | In top 6 | MRR | Time per question |
|---|---|---|---|---|---|
| keyword | 16% | 26% | 30% | 0.22 | 3 ms |
| vector | 62% | 80% | 92% | 0.73 | 224 ms |
| hybrid | 28% | 48% | 68% | 0.43 | 237 ms |
| rerank | 70% | 90% | 93% | 0.79 | 8005 ms |

The language model gets the whole articles of the first 6 results, not only the stav that was found. That way it sees a right provision for 92 of 96 questions.

## The best method, law by law

| Law | Questions | Right provision first | In top 6 |
|---|---|---|---|
| Zakon o radu FBiH | 57 | 45 | 55 |
| Zakon o zaštiti na radu FBiH | 5 | 3 | 5 |
| Zakon o štrajku FBiH | 3 | 2 | 3 |
| Zakon o mirnom rješavanju radnih sporova FBiH | 2 | 1 | 1 |
| Zakon o reprezentativnosti sindikata i udruženja poslodavaca FBiH | 1 | 1 | 1 |
| Zakon o penzijskom i invalidskom osiguranju FBiH | 10 | 6 | 9 |
| Porodični zakon FBiH | 10 | 6 | 10 |
| Zakon o zaštiti potrošača BiH | 8 | 3 | 5 |

## Refusing by score

Threshold in use: 0.0042 (suggested by the dev half: 0.0011).
On the test half it stops 60% of off-topic questions before the language model and wrongly stops 6% of real ones. The model has to catch the rest.

## Where the best method was not first

- Završio sam smjenu u 23h, a sutra počinjem u 7h. Je li to dozvoljeno? (2026-12-22): expected ZR 45(1), first result ZR 40(1), right one not in the first 10
- Može li tata uzeti porodiljsko umjesto mame? (2026-12-22): expected ZR 62(4), ZR 62(5), first result PZ 131(2), right one at 2
- U kojem roku moram javiti firmi da sam bolestan? (2026-12-22): expected ZR 72(5), first result ZR 56(1), right one at 3
- Koliko najviše dana smije proći između dvije plate? (2026-12-22): expected ZR 79(1), first result ZR 45(1), right one at 3
- Firma mi daje otkaz. Koliko najmanje mora trajati otkazni rok? (2026-12-22): expected ZR 105(1), first result ZR 105(3), right one at 2
- Može li me šef otpustiti samo usmeno? (2026-12-22): expected ZR 104(1), ZR 104(2), first result ZNR 38(3), right one at 3
- Koliko godina imam da tražim neisplaćene plate? (2026-12-22): expected ZR 115, first result ZR 80(1), right one at 3
- Kolika je kazna firmi koja drži radnike na crno? (2026-12-22): expected ZR 170(1), ZR 170(2), first result ZR 171(1) t. 26, right one at 4
- Hoću li i ja platiti kaznu ako me inspekcija nađe da radim neprijavljen? (2026-12-22): expected ZR 170(4), first result ZR 171(1) t. 16, right one at 2
- Može li petnaestogodišnjak raditi preko ljeta? (2026-12-22): expected ZR 20(2), ZR 20(1), first result ZR 57(1), right one at 3
- Imam 27 godina i još studiram. Mogu li potpisati studentski ugovor o povremenim poslovima? (2026-12-22): expected ZR 166a(5), first result ZR 166a(2), right one at 2
- Moram li prvo pisati firmi prije nego što je tužim za neisplaćenu platu? (2026-12-22): expected ZR 114(3), first result ZR 80(1), right one not in the first 10
- Radim na visini bez opreme. Smijem li odbiti posao dok je opasno? (2026-12-22): expected ZNR 53(1), first result ZR 55(3), right one at 2
- Moram li ja platiti obuku iz zaštite na radu? (2026-12-22): expected ZNR 47(3), first result ZNR 34(6), right one at 2
- Koliko dana ranije sindikat mora najaviti štrajk? (2026-12-22): expected ZS 4(1), first result ZS 4(2), right one at 3
- U svađi sam s firmom oko prava iz ugovora. Mogu li to riješiti mirenjem, bez suda, i kome se javljam? (2026-12-22): expected MRS 11(1), MRS 11(2), first result MRS 6(2), right one not in the first 10
- Imam 40 godina staža a tek 59 godina života. Mogu li u punu penziju? (2026-12-22): expected PIO 40, first result PIO 143, right one at 3
- Do koje godine student može primati penziju iza umrlog roditelja? (2026-12-22): expected PIO 73(2), first result PIO 108(2), right one at 3
- Koliki dio penzije umrlog muža dobija udovica ako je sama? (2026-12-22): expected PIO 76(1), first result PIO 70(1), right one not in the first 10
- Kad se penzije povećavaju i koliko puta godišnje? (2024-05-01): expected PIO 79(1), first result PIO 140(3), right one at 2
- Imamo dijete i hoćemo se razvesti. Moramo li prvo na mirenje? (2026-12-22): expected PZ 45(1), first result PZ 44(1), right one at 2
- Stan sam kupio prije braka. Dijeli li se pri razvodu? (2026-12-22): expected PZ 254(1), first result PZ 255(2), right one at 2
- Snaha mi ne da da viđam unuka. Imam li kao nana kakvo pravo? (2026-12-22): expected PZ 148(1), first result PZ 222(1), right one at 4
- Koliko godina moram imati da usvojim dijete? (2026-12-22): expected PZ 96(1), PZ 96(3), first result PZ 101, right one at 5
- Naručio sam patike preko interneta i ne sviđaju mi se. Koliko dana imam da ih vratim? (2026-12-22): expected ZZP 47(1), first result ZZP 47(5), right one at 7
- Kupljeni telefon je neispravan. Šta mogu tražiti od prodavnice? (2026-12-22): expected ZZP 18(1), first result ZZP 10(2), right one at 2
- Na polici piše jedna cijena, a na kasi mi naplate veću. Smiju li to? (2026-12-22): expected ZZP 11(10), ZZP 11(6), first result ZZP 83(4), right one not in the first 10
- Koliko dana trgovac ima da mi odgovori na reklamaciju ako tvrdi da kvara nema? (2026-12-22): expected ZZP 20(2), first result ZZP 21(2), right one at 2
- Živim u Republici Srpskoj. Mogu li vratiti robu kupljenu preko interneta? (2026-12-22): expected ZZP 47(1), first result ZZP 47(6), right one not in the first 10

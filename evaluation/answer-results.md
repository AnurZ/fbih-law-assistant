# Answer results

All 116 questions, asked through the running app on 23.12.2026 with gemini-3.5-flash-lite.

| Check | Result |
|---|---|
| Real questions answered with a right citation | 83 of 96 |
| Real questions wrongly refused | 12 of 96 |
| Real questions answered from another provision | 1 of 96 |
| Answers thrown away for a bad citation | 0 of 116 |
| Off-topic questions refused | 20 of 20 |

The 57 labour law questions got the same result as when the app only had that law: 53 right
and 4 refused. For the 39 other questions it is 30 right, 8 refused and 1 answered from another provision.

One answer key was corrected after the run. On refusing dangerous work, the app cited Zakon o
radu 55(3) instead of Zakon o zaštiti na radu 53(1). Both give that right, so both count now.

## Reading the answers

A right citation does not prove the wording is right, so every answer was also compared with
the law. None contradicted it, but some were weak:

- Many answers repeat the rule and leave the last step to the reader. "Can I retire at 59 with 40
  years of work?" gets the rule, but not the word "yes".
- For a higher price at the till, it said the shop must keep to its price, but cited the
  article with the fines instead of the one with the rule. This is the one counted separately.
- Some answers add an "exception" that isn't one, for example on blood donors.

## Wrongly refused

| Question | Why |
|---|---|
| Završio sam smjenu u 23h, a sutra počinjem u 7h. Je li to dozvoljeno? | Search did not find the rule |
| U svađi sam s firmom oko prava iz ugovora. Mogu li to riješiti mirenjem, bez suda, i kome se javljam? | Search did not find the rule |
| Koliki dio penzije umrlog muža dobija udovica ako je sama? | Search did not find the rule |
| Razbio sam firmin laptop i sad mi odbijaju od plate bez pitanja. Je li to legalno? | Score threshold |
| Moram li prvo pisati firmi prije nego što je tužim za neisplaćenu platu? | Score threshold |
| Imamo dijete i hoćemo se razvesti. Moramo li prvo na mirenje? | Score threshold |
| Dobio sam na lutriji dok sam bio u braku. Pripada li pola ženi? | Score threshold |
| Kupljeni telefon je neispravan. Šta mogu tražiti od prodavnice? | Score threshold |
| Tek sam se zaposlio prvi put u životu. Kad stičem pravo na puni godišnji? | The model refused |
| Kako se dijeli imovina kod razvoda? | The model refused |
| Ko plaća zaštitne cipele i kacigu? | The model refused |
| Živim u Republici Srpskoj. Mogu li vratiti robu kupljenu preko interneta? | The model refused |

The threshold was chosen when the app had one law. With the new questions the same rule would
choose a lower one, which should help with some of the five it stopped.

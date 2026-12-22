# Answer results

The first 70 questions, when the app only had the Labour Law, asked through the running app on 22.12.2026 with gemini-3.5-flash-lite.

| Check | Result |
|---|---|
| Real questions answered with a right citation | 53 of 57 |
| Real questions wrongly refused | 4 of 57 |
| Answers thrown away for a bad citation | 0 of 70 |
| Off-topic questions refused | 13 of 13 |

Three questions first failed because Gemini was overloaded (error 503) and were asked again.
The app now retries by itself.

## Reading the answers

A right citation does not prove the wording is right, so every answer was also compared with
the law. None contradicted it, but two were weak:

- Overtime: it gave the limit of eight hours a week, but not that overtime is only allowed in
  cases like force majeure or a sudden increase in work.
- Night work in pregnancy: the right month, followed by an "exception" that isn't one.

## Wrongly refused

| Question | Why |
|---|---|
| Završio sam smjenu u 23h, a sutra počinjem u 7h. Je li to dozvoljeno? | Search did not find the rule about 12 hours of rest |
| Razbio sam firmin laptop i sad mi odbijaju od plate bez pitanja. Je li to legalno? | Stopped by the score threshold |
| Moram li prvo pisati firmi prije nego što je tužim za neisplaćenu platu? | Stopped by the score threshold |
| Tek sam se zaposlio prvi put u životu. Kad stičem pravo na puni godišnji? | Search puts the right rule first, but the model refused |

The threshold was not changed after seeing this. Choosing it to fit these questions would make
the result look better without making the app better.

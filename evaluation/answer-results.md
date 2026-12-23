# Answer results

All 116 questions, asked through the running app on 23.12.2026 with gemini-3.5-flash-lite.

| Check | First run | After the changes |
|---|---|---|
| Real questions answered with a right citation | 83 of 97 | **89 of 97** |
| Real questions wrongly refused | 13 of 97 | 7 of 97 |
| Real questions answered from another provision | 1 of 97 | 1 of 97 |
| Answers thrown away for a bad citation | 0 of 116 | 0 of 116 |
| Off-topic questions refused | 19 of 19 | **19 of 19** |

## What changed between the runs

- **A lower score limit**, 0.0011 instead of 0.0042. The old one was chosen when the app had one
  law. The new one comes from the same rule, applied to the development half of all questions.
- **A better prompt.** It explains that people say "plata" where the law says "plaća", asks for
  "Da" or "Ne" when the law is clear, and says that the consumer law also applies in
  Republika Srpska.

The prompt was changed after reading the first answers to these same questions, so the second
column is a bit optimistic. New questions would be the real test.

Two answer keys were corrected along the way, and both runs are counted with the corrected keys:

- Refusing dangerous work: Zakon o radu 55(3) gives the same right as Zakon o zaštiti na radu 53(1).
- Student work in 2023: I expected a refusal, because the student rule only came in 2024. But the
  general limit of 60 days (Zakon o radu 166) already applied to students, and the app found it.

## Reading the answers

A right citation does not prove the wording is right, so every answer was also compared with
the law. None contradicted it. What was still weak:

- Five answers to "how many" questions started with a needless "Da,". The code now removes it.
- For a higher price at the till it gave the right answer, but cited the article with the fines
  instead of the one with the rule. This is the one counted separately.

## Wrongly refused

| Question | Why |
|---|---|
| Završio sam smjenu u 23h, a sutra počinjem u 7h. Je li to dozvoljeno? | Search did not find the rule |
| U svađi sam s firmom oko prava iz ugovora. Mogu li to riješiti mirenjem, bez suda, i kome se javljam? | Search did not find the rule |
| Koliki dio penzije umrlog muža dobija udovica ako je sama? | Search did not find the rule |
| Razbio sam firmin laptop i sad mi odbijaju od plate bez pitanja. Je li to legalno? | Score limit |
| Tek sam se zaposlio prvi put u životu. Kad stičem pravo na puni godišnji? | The model refused |
| Kako se dijeli imovina kod razvoda? | The model refused |
| Ko plaća zaštitne cipele i kacigu? | The model refused |

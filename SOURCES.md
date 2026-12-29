# Curriculum and source notes

[The bilingual curriculum](curriculum.json) covers six topics in mathematics and science. Each topic has a learning objective, an activity and three difficulty levels. Each level includes an explanation, an example, a hint and three authored questions with answers and feedback. The result is **54 passages and 54 questions per language**. English and Telugu share the same concepts and answer keys. The two translations count as one item when reporting the size of the question bank.

## Where the ideas come from

The table links to the OpenStax sections used to check each concept. OpenStax publishes the reference material in English. The short explanations, Telugu renderings, examples, questions, distractors, teaching activities and proposed progression are AI-assisted adaptations for this demonstration. No textbook illustrations, original assessment items, real student records or private school data are included.

| Topic | Starting point | Further reading for applications |
|---|---|---|
| Equivalent fractions | [Prealgebra 2e §4.1](https://openstax.org/books/prealgebra-2e/pages/4-1-visualize-fractions) | [§4.2 Simplifying fractions](https://openstax.org/books/prealgebra-2e/pages/4-2-multiply-and-divide-fractions), [§4.5 Common denominators](https://openstax.org/books/prealgebra-2e/pages/4-5-add-and-subtract-fractions-with-different-denominators) |
| Ratios | [Prealgebra 2e §5.6](https://openstax.org/books/prealgebra-2e/pages/5-6-ratios-and-rate) | [§6.5 Proportions](https://openstax.org/books/prealgebra-2e/pages/6-5-solve-proportions-and-their-applications) |
| Percentages | [Prealgebra 2e §6.1](https://openstax.org/books/prealgebra-2e/pages/6-1-understand-percent) | [§6.2 Applications and percentage change](https://openstax.org/books/prealgebra-2e/pages/6-2-solve-general-applications-of-percent), [§6.3 Discounts](https://openstax.org/books/prealgebra-2e/pages/6-3-solve-sales-tax-commission-and-discount-applications) |
| Photosynthesis | [Concepts of Biology §5.1](https://openstax.org/books/concepts-biology/pages/5-1-overview-of-photosynthesis) | Figures 5.5 and 5.7 in that section show inputs, outputs and leaf structures. |
| States of matter | [Chemistry 2e §1.2](https://openstax.org/books/chemistry-2e/pages/1-2-phases-and-classification-of-matter) | [§10.3 Phase transitions](https://openstax.org/books/chemistry-2e/pages/10-3-phase-transitions). Section 1.2 also covers conservation of mass. |
| Food chains | [Concepts of Biology §20.1](https://openstax.org/books/concepts-biology/pages/20-1-energy-flow-through-ecosystems) | Figures 20.4–20.6 illustrate feeding paths, energy transfer and food webs. |

A citation identifies the reference for the principle being taught. For example, the discount chapter supports the method of calculating a reduced price. The example price in rupees is an invented practice value. The program retrieves the local adaptations, so there is no live search of the textbook pages during a lesson.

## Attribution and reuse

The live editions linked above credit OpenStax and carry the [Creative Commons Attribution–NonCommercial–ShareAlike 4.0 International licence](https://creativecommons.org/licenses/by-nc-sa/4.0/). The adapted curriculum in this repository is shared under the same licence. When sharing or adapting it, retain the credits and source links, identify changes, keep the use noncommercial and share adaptations under the same terms. This notice applies to the educational content. The software and model have separate terms.

- **Prealgebra 2e** by Lynn Marecek, MaryAnne Anthony-Smith and Andrea Honeycutt Mathis, OpenStax. [Access for free at OpenStax](https://openstax.org/books/prealgebra-2e/pages/1-introduction). [Edition and licence](https://openstax.org/books/prealgebra-2e/pages/preface).
- **Concepts of Biology** by Samantha Fowler, Rebecca Roush and James Wise, OpenStax. [Access for free at OpenStax](https://openstax.org/books/concepts-biology/pages/1-introduction). [Edition and licence](https://openstax.org/books/concepts-biology/pages/preface).
- **Chemistry 2e** by Paul Flowers, Klaus Theopold, Richard Langley and William R. Robinson, OpenStax. [Access for free at OpenStax](https://openstax.org/books/chemistry-2e/pages/1-introduction). [Edition and licence](https://openstax.org/books/chemistry-2e/pages/preface).

## Data contract and review

| Field | Meaning |
|---|---|
| `id`, `subject`, `topic` | A stable topic key and bilingual labels. Text pairs use `en` and `te`. |
| `objective`, `activity`, `keywords` | The learning goal, a classroom task and retrieval vocabulary. |
| `source` | Reference title, HTTPS section URL and licence. A level can supply a more specific reference. |
| `levels` | Three ordered entries from introduction through application to reasoning. Grades 6–8 start at levels 1–3 respectively. |
| `questions` | Each item has three options and a zero-based answer index shared by both languages. Feedback explains the method or reasoning. |

Before changing a lesson, check the cited section, work out the answer separately, review every distractor and compare the English and Telugu meanings. Run the tests after changing either language. Keep the same index for matching choices. Mathematics practice can also draw new numbers from [the calculation templates](practice.py).

This is a small prototype. Grade assignments are design choices. No school board alignment, independent classroom evaluation, endorsement or professional translation review is claimed. The word “reviewed” in a mode label refers to locally prepared content checked during development. A subject teacher and a fluent Telugu educator should review the material before classroom use.

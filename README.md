# Lesson Studio

**AI-Powered Personalized Learning Assistant · Grades 6–8 · English and తెలుగు**

[**Open the live app**](https://sravani-learning-studio.streamlit.app/) · [Two-minute walkthrough](INTERVIEW.md) · [Curriculum sources](SOURCES.md) · [Model and safeguards](MODEL.md)

How can a learner switch languages, practise a difficult idea and still check where the explanation came from? Lesson Studio pairs short, illustrated lessons with three-question practice rounds. A learner can start with a concept, an example or a hint. A teacher can turn the same material into a timed classroom plan.

![Lesson Studio showing a bilingual lesson selector, illustrated topic, worked example and practice controls](screenshots/overview.png)

[Telugu lesson](screenshots/telugu.png) · [Teacher plan](screenshots/teacher.png) · [Mobile](screenshots/mobile.png)

## Try one lesson

1. Choose **Mathematics → Equivalent fractions → Grade 7** and start with **Example**. Follow how cutting a ribbon into smaller pieces changes two thirds into eight twelfths without changing its length.
2. Switch to **తెలుగు**. Open the sources panel to inspect the two passages behind the study prompt. Try generating an AI prompt.
3. Choose **Start practice**. Read the reasoning for each answer, then open **Progress** to check your next level and download your scores as CSV.
4. In **Teacher**, choose a 30-minute lesson. Download the objective, warm-up, explanation, demonstration, activity and final question. The plan includes the answer key for the teacher.

## What adapts

| Subject | Topics |
|---|---|
| Mathematics | Equivalent fractions, ratios, percentages |
| Science | Photosynthesis, states of matter, food chains |

Grades 6, 7 and 8 start at levels 1, 2 and 3 respectively. A score of **3/3** advances one level, **2/3** holds the level and **0–1/3** steps back one. Levels stay within 1–3. Each topic and grade keeps its own recommendation across language changes.

The [curriculum](curriculum.json) contains 54 passages and 54 authored questions, each available in both languages. A mathematics round adds one freshly calculated problem to two questions from the bank. A science round shuffles three authored questions and their answer options. Repeated rounds can revisit familiar material.

## Architecture

```mermaid
flowchart TD
    A["Streamlit · topic, grade, language and focus"] --> B["TF-IDF search and cosine ranking"]
    C["Bilingual OpenStax adaptations"] --> B
    B --> D["Lesson with source links"]
    B --> E["Two passages for optional FLAN-T5 generation"]
    E --> F["Constrained study prompt or labelled fallback"]
    D --> G["Timed teacher plan"]
    D --> H["Three-question practice"]
    H --> I["Answer keys, arithmetic and feedback"]
    I --> J[("SQLite · one database per session")]
    J --> K["Plotly progress chart and CSV"]
    J -->|Next difficulty| B
```

[The retrieval engine](engine.py) converts words into weighted vectors and finds relevant passages within the chosen topic and difficulty. Similarity scores measure vocabulary overlap. The model receives the English versions of the retrieved passages and composes a short reflection from permitted phrases. Each phrase has a corresponding Telugu rendering. This is a bounded form of retrieval-augmented generation (RAG).

[FLAN-T5 Small](model.py) runs on the Streamlit host. The app labels prepared, model-generated and fallback prompts. If the model is unavailable, lessons, [practice](practice.py), scoring and teacher plans still work. The model has no role in assigning scores or choosing correct answers.

## Run locally

Use Python 3.12. From a terminal on macOS or Linux, run the following commands.

```sh
git clone https://github.com/sveerapareddy/ai-learning-assistant.git
cd ai-learning-assistant
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows, create the environment with `py -3.12 -m venv .venv` and activate it with `.venv\Scripts\Activate.ps1` in PowerShell. Streamlit Community Cloud uses [app.py](app.py) as its entry point and [requirements.txt](requirements.txt) for dependencies.

No API key is required. The first AI request downloads approximately 95 MB of [pinned model assets](MODEL.md) from Hugging Face and verifies their checksums. The core app works offline after installation.

### Verification

| Command | What it checks |
|---|---|
| `python -m unittest test_engine -v` | Retrieval, all 54 answer keys, 900 seeded arithmetic problems, level changes and session isolation |
| `python -m unittest test_app -v` | Language switching, quiz feedback, progress, teacher plans and simulated model failure and retry |
| `python model.py` | Actual model loading and generation in both language modes. First run needs an internet connection. |

## Responsible use

Scores stay in a session-specific, in-memory SQLite database on the server. Refreshing or closing the page may end the session. Download the results first or use **Clear all scores** to remove them. Use topic keywords only in search. The application uses no student names, school records or confidential government data.

This [educational prototype](SCOPE.md) has no measured learning outcomes or formal curriculum alignment. A three-question score is a practice signal. Subject specialists and fluent Telugu educators should review the content and difficulty progression before classroom use.

**[Sravani Veerapareddy](https://github.com/sveerapareddy)** · Independent portfolio project developed with AI assistance for programming, bilingual content preparation, documentation and testing.

The adapted educational material is shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). [Source notes](SOURCES.md) credit OpenStax and the textbook authors. The separately downloaded FLAN-T5 model uses the [Apache 2.0 licence](https://www.apache.org/licenses/LICENSE-2.0).

# Explaining Lesson Studio in an interview

## A 30-second introduction

> I wanted to explore how a learner could practise a concept in English or Telugu and still check where the explanation came from. Lesson Studio uses short lessons based on OpenStax, adjusts difficulty after a three-question round and gives teachers a plan they can adapt. The AI has a limited role. It uses passages from the lesson to generate a study prompt within a small set of allowed phrases. The lesson facts and answers stay separate. I used AI assistance for implementation, bilingual content preparation and testing.

Use your own words. Describe the parts you have actually tested and what you would still want to verify with teachers.

## A two-minute demonstration

1. In a fresh session, choose **Mathematics → Equivalent fractions → Grade 7**. Begin with the example. Explain that cutting each third of a ribbon into four equal pieces gives twelve pieces. Two of the original thirds now cover eight pieces. The ribbon is unchanged, so 2/3 = 8/12.
2. Switch to **తెలుగు**. Point to the same numbers and the textbook link. Both languages share one answer key. The wording was prepared ahead of time.
3. Show the two passages used for the study prompt. Try the optional AI button. If the fallback appears, explain that the prompt is prepared and that this run did not produce a model result.
4. Complete one practice round. Read the feedback, then use the actual score to predict the next difficulty. At level 2, three correct answers move up to level 3, two stay at level 2, and zero or one moves down to level 1. Confirm the result in the progress view.
5. In the teacher view, choose 30 minutes. The five activities take 3, 6, 6, 9 and 6 minutes. Find the final question and its key. This download is for a teacher, so remove the key before handing it to learners.

## Questions to practise

**What exactly is retrieved?**

The [curriculum](curriculum.json) has six topics. Each has three levels with an explanation, a worked example and a hint. That gives 54 short passages in each language. The [retrieval code](engine.py) turns words into weighted lists of numbers called vectors. TF-IDF gives distinctive terms more influence than words that appear everywhere. Cosine similarity compares the direction of two vectors. A higher score signals stronger vocabulary overlap. It cannot establish factual accuracy.

**How does retrieval influence generation?**

For a lesson, the app restricts the search to one language, topic and level. It puts the requested starting point first and chooses a companion passage using similarity. The model receives the English versions of those two passages, the grade and the objective. This is a small example of retrieval-augmented generation, or RAG. The separate keyword search lets a reader explore the library. Try `carbon dioxide` in English or `పత్రహరితం` in Telugu.

**What prevents an invented answer?**

[FLAN-T5](model.py) can only continue a sentence along an allowed sequence of tokens, the small pieces of text that the model processes. The chosen English prompt has a matching Telugu version. If the model cannot run, the app says so. [Practice](practice.py) uses stored question keys and calculations. Even with these safeguards, the source material and translations could contain errors. A bilingual subject teacher should check them.

**What makes the experience personal?**

The grade sets the initial level. A simple score rule then adjusts the next round separately for each topic and grade. The rule stays between levels 1 and 3. An in-memory SQLite database stores attempts for the current session. Switching language preserves the level. A new session can lose the history, so a learner can export progress before leaving.

**What evidence would show that learners benefit?**

Software tests establish that the app behaves as expected. Learning gains require a separate study. First ask teachers to review both languages and difficulty levels. Then, with appropriate permission, compare fixed and adaptive practice using equivalent questions before and after practice and a later retention check. Account for starting knowledge and repeated exposure. Report the uncertainty and avoid claiming improvement from the prototype alone.

## Check your understanding

Close the app and draw the path from a topic choice to a study prompt. On a second line, draw the path from quiz answers to the next level. Circle the step that uses the model. Explain why grading and progress still work when that step is unavailable.

"""Lesson Studio. Run with streamlit run app.py."""
from uuid import uuid4

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import engine
from interface import block, brand, hero, stats

st.set_page_config(page_title="Lesson Studio · English & తెలుగు", page_icon="📖", layout="wide")
state = st.session_state
if "db" not in state:
    state.db = engine.connect()
db = state.db
lang = state.get("language", "en")


def tr(en, te):
    return te if lang == "te" else en


def move(name):
    if name == "quiz" and "score" in state.get("attempt", {}):
        state.pop("attempt")
    state["page"] = name
    state["view_"+lang] = name


def clear():
    engine.reset(db)
    for key in ("attempt", "coached"):
        state.pop(key, None)


def source(item):
    s = item["source"]
    note = tr("Adapted for grades 6–8", "6–8 తరగతులకు అనుసరణ")
    st.caption(f'{note} · OpenStax · [{s["title"]}]({s["url"]}) · '
               f'[{s["license"]}](https://creativecommons.org/licenses/by-nc-sa/4.0/)')


def fresh_round():
    state.pop("attempt", None)


def lesson_view(topic, grade, level, card):
    titles = {"explanation": tr("The idea", "ముఖ్య భావం"),
              "example": tr("Worked example", "ఉదాహరణ"),
              "hint": tr("A useful hint", "సూచన")}
    focus_labels = {"concept": tr("Concept", "భావం"), "example": tr("Example", "ఉదాహరణ"),
                    "practice": tr("Hint", "సూచన")}
    left, right = st.columns([1.55, 1], gap="large")
    with left:
        focus = st.segmented_control(tr("Start with", "మొదట"), list(focus_labels),
                                     format_func=focus_labels.get, default="concept",
                                     required=True, key="focus")
        params = (topic, grade, lang, level, focus)
        if state.get("coached", (None,))[0] == params:
            card = state.coached[1]
        else:
            card = engine.lesson(*params)
        st.html('<section>' + ''.join(block(titles[k], card[k], lang)
                                       for k in card["order"]) + '</section>')
        source(card)
    with right:
        st.button(tr("Start practice", "సాధన మొదలుపెట్టండి"), on_click=move, args=("quiz",),
                  type="primary", width="stretch", key="practice")
        st.caption(tr("3 questions · Your score sets the next level.",
                      "3 ప్రశ్నలు · మీ ఫలితం ఆధారంగా తదుపరి స్థాయి మారుతుంది."))
        st.html(block(tr("Think it through", "ఆలోచించండి"), card["guide"], lang, True))
        if card["mode"] == "model":
            st.caption(tr("AI study prompt · FLAN-T5 with a limited phrase set",
                          "AI అధ్యయన ప్రశ్న · పరిమిత పదబంధాలతో FLAN-T5"))
        elif card["mode"] == "fallback":
            st.warning(tr("AI is unavailable. Showing a prepared study prompt.",
                          "AI అందుబాటులో లేదు. ముందుగా సిద్ధం చేసిన ప్రశ్న చూపిస్తున్నాం."))
        else:
            st.caption(tr("Prepared prompt · AI is optional", "ముందుగా సిద్ధం చేసిన ప్రశ్న · AI ఐచ్ఛికం"))
        if card["mode"] != "model" and st.button(
                tr("Generate an AI study prompt", "AI అధ్యయన ప్రశ్న రూపొందించండి"), width="stretch", key="ai"):
            with st.spinner(tr("Loading the local model. First use can take a minute.",
                               "మోడల్‌ను లోడ్ చేస్తున్నాం. మొదటిసారి కొంత సమయం పట్టవచ్చు.")):
                state.coached = (params, engine.lesson(*params, use_ai=True))
            st.rerun()
        st.html(block(tr("Try it on paper", "కాగితంపై ప్రయత్నించండి"), card["activity"], lang))
    with st.expander(tr("How this lesson uses sources and AI", "పాఠానికి ఆధారాలు, AI వినియోగం")):
        st.write(tr("Your topic, level and starting point narrow the search. The two passages below guide the model. "
                    "The numbers measure word overlap using TF-IDF vectors, not accuracy. FLAN-T5 generates a prompt "
                    "from approved phrases. Telugu uses the matching translation. Lesson facts and answers stay fixed.",
                    "అంశం, స్థాయి, ఎంపిక ఆధారంగా ఈ రెండు భాగాలను తీసుకున్నాం. స్కోరు పదాల సారూప్యతను సూచిస్తుంది. "
                    "FLAN-T5 పరిమిత పదబంధాలతో ప్రశ్నను రూపొందిస్తుంది. తెలుగులో దానికి సరిపోలే అనువాదాన్ని చూపిస్తాం. పాఠ్యాంశాలు, జవాబులు మారవు."))
        for passage in card["citations"]:
            st.markdown(f'**{titles[passage["kind"]]} · {passage["score"]:.2f}**')
            st.write(passage["text"])
        source(card)
    with st.expander(tr("Search the topic library", "పాఠ్యాంశాలను వెతకండి")):
        query = st.text_input(tr("Enter keywords only, without personal details", "వ్యక్తిగత వివరాలు లేకుండా పదాలను రాయండి"),
                              max_chars=80, placeholder=tr("e.g. leaves, denominator", "ఉదా. ఆకులు, హారం"))
        if query.strip():
            matches = engine.search(query, lang)
            if not matches:
                st.info(tr("No matching text. Try a word from a lesson.", "ఫలితాలు లేవు. పాఠంలోని పదాన్ని ప్రయత్నించండి."))
            for match in matches:
                st.markdown(f'**[{match["topic"]}]({match["url"]})** · {match["score"]:.2f}')
                st.write(match["text"])
            if matches:
                st.caption("OpenStax · CC BY-NC-SA 4.0 · " + tr("Adapted excerpts", "అనుసరణలు"))


def remember_pick(index, widget_key):
    """Keep choice positions so translated labels can change without losing work."""
    attempt = state.attempt
    options = attempt["items"][index]["options"]
    value = state[widget_key]
    attempt["choices"][index] = options.index(value) if value is not None else None


def practice_view(topic, grade, level, card):
    identity = (topic, grade, lang)
    previous = state.get("attempt")
    if previous is None or "seed" not in previous or previous["identity"][:2] != identity[:2]:
        uid = uuid4().hex
        state.attempt = dict(identity=identity, id=uid, level=level,
                             seed=int(uid[:12], 16), choices=[None] * 3)
    a = state.attempt
    if "items" not in a or a["identity"] != identity:
        # A language change replays the same seeded items at the round's original
        # level, including after scoring has advanced the next recommendation.
        a["identity"] = identity
        a["items"] = engine.quiz(topic, a["level"], lang, a["seed"])
    if "score" not in a:
        st.subheader(tr("Check your understanding", "మీ అవగాహనను పరీక్షించుకోండి"))
        with st.container(border=True):
            for i, q in enumerate(a["items"]):
                key = f'{a["id"]}_{lang}_{i}'
                if key not in state and a["choices"][i] is not None:
                    state[key] = q["options"][a["choices"][i]]
                st.radio(f'{i+1}. {q["question"]}', q["options"], index=None,
                         key=key, on_change=remember_pick, args=(i, key))
            count = sum(choice is not None for choice in a["choices"])
            st.caption(tr(f"{count} of 3 answered", f"3 ప్రశ్నల్లో {count} ప్రశ్నలకు జవాబిచ్చారు"))
            submitted = st.button(tr("Check answers", "జవాబులు చూడండి"), type="primary")
        if submitted and None in a["choices"]:
            st.warning(tr("Choose an answer for each question first.", "ముందుగా అన్ని ప్రశ్నలకు జవాబు ఎంచుకోండి."))
        elif submitted:
            correct = sum(choice == q["answer"] for choice, q in zip(a["choices"], a["items"]))
            nxt = engine.record(db, topic, grade, a["level"], correct, 3, a["id"])
            a.update(score=correct, next_level=nxt)
            st.rerun()
    else:
        stats([(tr("Your score", "సరైన జవాబులు"), f'{a["score"]} / 3'),
               (tr("Round level", "ప్రస్తుత స్థాయి"), a["level"]),
               (tr("Next level", "తదుపరి స్థాయి"), a["next_level"])])
        for i, (choice, q) in enumerate(zip(a["choices"], a["items"]), 1):
            pick = q["options"][choice]
            answer = q["options"][q["answer"]]
            st.markdown(f'**{i}. {q["question"]}**')
            if pick == answer:
                st.success(tr("Correct", "సరైనది") + f" · {pick}")
            else:
                st.info(tr(f"You chose {pick}. The answer is {answer}.",
                           f"మీ ఎంపిక {pick}. సరైన జవాబు {answer}."))
            st.write(q["feedback"])
        c, d = st.columns(2)
        c.button(tr("New round", "మళ్లీ సాధన"), on_click=fresh_round, type="primary", width="stretch")
        d.button(tr("View progress", "ప్రగతి చూడండి"), on_click=move, args=("progress",), width="stretch")
    source(engine.lesson(topic, grade, lang, a["level"]))


def progress_view():
    data = engine.history(db)
    st.subheader(tr("Your session", "ఈ సెషన్‌లో మీ ప్రగతి"))
    st.caption(tr("Scores stay in this browser session only. Download before refreshing or closing the tab.",
                  "ఈ సెషన్‌లో మాత్రమే ఫలితాలు నిల్వ ఉంటాయి. పేజీ మూసే ముందు డౌన్‌లోడ్ చేసుకోండి."))
    if not data:
        st.info(tr("Finish a practice round to see your scores here.", "ఫలితాల కోసం ఒకసారి సాధన పూర్తి చేయండి."))
        st.button(tr("Start practice", "సాధన మొదలుపెట్టండి"), on_click=move, args=("quiz",), type="primary")
        return
    names = {row["id"]: row["topic"] for row in engine.catalog(lang)}
    frame = pd.DataFrame(data).drop(columns=["attempt_id", "created_at"])
    frame["topic"] = frame.topic_id.map(names)
    frame.insert(0, "round", range(1, len(frame)+1))
    selected = st.selectbox(tr("Filter by topic", "అంశాన్ని ఎంచుకోండి"), ["all", *frame.topic_id.unique()],
                            format_func=lambda k: names.get(k, tr("All topics", "అన్ని అంశాలు")))
    if selected != "all":
        frame = frame[frame.topic_id == selected]
    stats([(tr("Rounds", "ప్రయత్నాలు"), len(frame)), (tr("Topics", "అంశాలు"), frame.topic.nunique()),
           (tr("Correct", "సరైనవి"), f"{frame.correct.sum()} / {frame.total.sum()}")])
    fig = go.Figure(go.Bar(x=frame["round"].astype(str), y=frame.correct, text=frame.correct,
                           textposition="outside", cliponaxis=False, marker_color="#4941AD",
                           customdata=frame.topic, hovertemplate="%{customdata} · %{y}/3<extra></extra>"))
    fig.update_layout(height=245, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="white",
                      margin=dict(t=18,b=25,l=18,r=18), bargap=.52,
                      xaxis=dict(type="category", title=tr("Round", "ప్రయత్నం")),
                      yaxis=dict(range=[0,3.55], dtick=1, title=tr("Correct", "సరైనవి")))
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False})
    displayed = frame[["round","topic","grade","level","correct","next_level"]].copy()
    displayed.columns = tr(["Round","Topic","Grade","Level","Correct / 3","Next level"],
                           ["ప్రయత్నం","అంశం","తరగతి","స్థాయి","సరైనవి / 3","తదుపరి స్థాయి"])
    st.dataframe(displayed, hide_index=True, width="stretch")
    st.download_button(tr("Download results", "ఫలితాలు డౌన్‌లోడ్ చేయండి"), displayed.to_csv(index=False).encode("utf-8-sig"),
                       "progress.csv", "text/csv")
    with st.expander(tr("Clear this session", "ఫలితాలు తొలగించండి")):
        st.write(tr("This clears scores for all topics.", "అన్ని అంశాల ఫలితాలు తొలగిపోతాయి."))
        st.button(tr("Clear all scores", "అన్ని ఫలితాలు తొలగించండి"), on_click=clear)


def teacher_view(topic, grade, level):
    st.subheader(tr("Classroom plan", "పాఠ ప్రణాళిక"))
    a, b = st.columns(2)
    minutes = a.select_slider(tr("Class length in minutes", "తరగతి సమయం (నిమిషాలు)"),
                              options=[15,20,25,30,35,40,45,50,55,60], value=30, key="plan_minutes")
    target = b.selectbox(tr("Teaching level", "బోధన స్థాయి"), [1,2,3], index=level-1,
                         key=f"plan_level_{topic}_{grade}")
    plan = engine.plan(topic, grade, lang, target, minutes)
    st.html(block(tr("Learning objective", "అభ్యసన లక్ష్యం"), plan["objective"], lang, True))
    headings = [f'{s["minutes"]} {tr("min","నిమి")} · {s["title"]}' for s in plan["steps"]]
    st.html("<section>" + "".join(block(h,s["detail"],lang) for h,s in zip(headings,plan["steps"])) + "</section>")
    src = plan["source"]
    text = [plan["topic"], tr(f"Grade {grade} · Level {target} · {minutes} minutes",
                              f"{grade}వ తరగతి · స్థాయి {target} · {minutes} నిమిషాలు"), plan["objective"]]
    text.extend(h+"\n"+s["detail"] for h,s in zip(headings,plan["steps"]))
    text.append(f'Adapted from OpenStax · {src["title"]}\n{src["url"]}\n{src["license"]} · https://creativecommons.org/licenses/by-nc-sa/4.0/')
    st.download_button(tr("Download plan", "ప్రణాళిక డౌన్‌లోడ్ చేయండి"), "\n\n".join(text),
                       f"{topic}-{lang}-plan.txt", "text/plain", type="primary")
    source(plan)


def main():
    brand()
    nav = {"lesson":tr("Lesson","పాఠం"),"quiz":tr("Practice","సాధన"),
           "progress":tr("Progress","ప్రగతి"),"plan":tr("Teacher","బోధన")}
    view_key = "view_" + lang
    state.setdefault(view_key, state.get("page", "lesson"))
    v = st.segmented_control("View", list(nav), format_func=nav.get, key=view_key,
                             required=True, label_visibility="collapsed", width="stretch")
    state.page = v
    available = {i["id"]:i for i in engine.catalog(lang)}
    base = {i["id"]:i for i in engine.catalog()}
    subjects = list(dict.fromkeys(i["subject"] for i in base.values()))
    a,b,c,d = st.columns([1.25,1.8,.78,1])
    # Rebuild translated dropdowns while retaining the IDs separately. Streamlit
    # can otherwise keep the previous language's selected display string.
    subject = a.selectbox(
        tr("Subject", "విషయం"), subjects, key=f"subject_{lang}",
        index=subjects.index(state.get("selected_subject", subjects[0])),
        format_func=lambda s: next(available[k]["subject"] for k in base if base[k]["subject"] == s),
    )
    state.selected_subject = subject
    topics = [k for k in base if base[k]["subject"] == subject]
    chosen = state.get("selected_topics", {})
    topic = b.selectbox(
        tr("Topic", "అంశం"), topics, key=f"topic_{subject}_{lang}",
        index=topics.index(chosen.get(subject, topics[0])), format_func=lambda k: available[k]["topic"],
    )
    state.selected_topics = {**chosen, subject: topic}
    grade = c.selectbox(tr("Grade","తరగతి"), [6,7,8], key="grade")
    d.selectbox("Language / భాష", ["en","te"], format_func={"en":"English","te":"తెలుగు"}.get, key="language")
    level = engine.level_for(db, topic, grade)
    card = engine.lesson(topic, grade, lang, level)
    if v == "progress":
        progress_view()
    else:
        if v == "lesson":
            hero(topic,card["topic"],card["objective"],tr(f"Grade {grade}   ·   Level {level} of 3",
                 f"{grade}వ తరగతి   ·   స్థాయి {level} / 3"),lang)
            lesson_view(topic,grade,level,card)
        elif v == "quiz":
            st.caption(f'{card["topic"]} · {tr("Grade","తరగతి")} {grade}')
            practice_view(topic,grade,level,card)
        else:
            teacher_view(topic,grade,level)
    st.divider()
    st.caption(tr("Practice only · No names or personal records · AI-assisted development",
                  "సాధన కోసం మాత్రమే · వ్యక్తిగత వివరాలు అవసరం లేదు · AI సహకారంతో అభివృద్ధి") +
               " · [Sravani Veerapareddy](https://github.com/sveerapareddy/ai-learning-assistant)")


if __name__ == "__main__":
    main()

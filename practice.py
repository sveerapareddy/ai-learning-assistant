"""Seeded practice. Keep arithmetic exact and build feedback from the same values."""

from random import Random


def _numeric(question, answer, reason):
    choices = [str(n) for n in (answer, answer - 1, answer + 1)]
    return question, choices, reason


def _fractions(rng, level, lang):
    te = lang == "te"
    d = rng.randint(5, 10)
    n = rng.randint(2, d - 2)
    scale = rng.randint(2, level + 3)
    if level == 1:
        ask = (f"{d} సమ భాగాల్లో {n} భాగాలకు రంగు వేశారు. రంగు వేసిన భాగాన్ని ఏ భిన్నం సూచిస్తుంది?"
               if te else f"You shade {n} of {d} equal parts. Which fraction is shaded?")
        why = (f"రంగు వేసిన భాగాలు {n}. మొత్తం భాగాలు {d}. అందుకే భిన్నం {n}/{d}."
               if te else f"Put the {n} shaded parts over all {d} parts to get {n}/{d}.")
        return ask, [f"{i}/{d}" for i in (n, n + 1, n - 1)], why
    if level == 2:
        eq = f"{n}/{d} = ?/{d * scale}"
        ask = f"{eq} లో ప్రశ్నార్థకం స్థానంలో ఏ సంఖ్య రావాలి?" if te else f"Find the missing number in {eq}."
        why = (f"హారాన్ని {scale}తో గుణించాం. లవాన్నీ అదే సంఖ్యతో గుణించాలి."
               if te else f"The denominator is multiplied by {scale}. Multiply the numerator by {scale} too.")
        return _numeric(ask, n * scale, f"{why} {n} × {scale} = {n * scale}.")
    b = d * scale
    a = n * scale - rng.randint(1, scale - 1)
    left, right = f"{n}/{d}", f"{a}/{b}"
    ask = (f"{left} నుంచి {right} తీసివేస్తే వచ్చే భిన్నాన్ని {b} హారంతో రాయండి."
           if te else f"What is {left} minus {right}, written with denominator {b}?")
    diff = n * scale - a
    why = f"{left} = {n * scale}/{b}. {n * scale}/{b} − {right} = {diff}/{b}."
    return ask, [f"{v}/{b}" for v in (diff, diff + 1, diff + 2)], why


def _ratios(rng, level, lang):
    te = lang == "te"
    red, blue = rng.sample(range(2, 9), 2)
    factor = rng.randint(2, 7)
    if level == 1:
        ask = (f"{red} ఎరుపు, {blue} నీలం పూసలు ఉన్నాయి. ఎరుపు పూసలకు నీలం పూసలకు మధ్య నిష్పత్తి ఎంత?"
               if te else f"There are {red} red beads and {blue} blue beads. What is the red to blue ratio?")
        why = (f"మొదట ఎరుపు పూసల సంఖ్య, తర్వాత నీలం పూసల సంఖ్య రాయాలి. నిష్పత్తి {red}:{blue}."
               if te else f"Write red first, then blue. The ratio is {red}:{blue}.")
        return ask, [f"{red}:{blue}", f"{blue}:{red}", f"{red}:{red + blue}"], why
    if level == 2:
        eq = f"{red}:{blue} = {red * factor}:?"
        ask = f"{eq} లో ప్రశ్నార్థకం స్థానంలో ఏ సంఖ్య రావాలి?" if te else f"Find the missing number in {eq}."
        why = (f"రెండు సంఖ్యలనూ {factor}తో గుణించాలి." if te else f"Multiply both numbers by {factor}.")
        return _numeric(ask, blue * factor, f"{why} {blue} × {factor} = {blue * factor}.")
    total = (red + blue) * factor
    ask = (f"{total} పూసల్లో ఎరుపు, నీలం పూసల నిష్పత్తి {red}:{blue}. ఎరుపు పూసలు ఎన్ని?"
           if te else f"Divide {total} beads in a red to blue ratio of {red}:{blue}. How many are red?")
    why = (f"ఒక భాగంలో {factor} పూసలు. ఎరుపు పూసలకు {red} భాగాలు."
           if te else f"One share has {factor} beads and red takes {red} shares.")
    return _numeric(ask, red * factor, f"{why} {total} ÷ ({red} + {blue}) × {red} = {red * factor}.")


def _percentages(rng, level, lang):
    te = lang == "te"
    p = rng.choice((5, 10, 15, 20, 25, 30, 40, 50, 60, 75))
    if level == 1:
        ask = (f"100 చతురస్రాల్లో {p} చతురస్రాలకు రంగు వేశారు. రంగు వేసినవి ఎన్ని శాతం?"
               if te else f"You shade {p} squares on a grid of 100. What percentage is shaded?")
        why = (f"శాతం అంటే ప్రతి వందలో ఎన్ని అనేది. 100లో {p} అంటే {p}%."
               if te else f"Percent means per hundred. Shading {p} in every 100 gives {p}%.")
        return ask, [f"{x}%" for x in (p, p + 5, p - 5)], why
    base = 20 * rng.randint(3, 16)
    portion = base * p // 100  # base is a multiple of 20 and p a multiple of 5.
    work = f"{base} × {p} ÷ 100 = {portion}."
    if level == 2:
        ask = f"{base}లో {p}% ఎంత?" if te else f"What is {p}% of {base}?"
        why = "శాతాన్ని హారం 100 గల భిన్నంగా రాయండి." if te else "Write the percentage as a fraction over 100."
        return _numeric(ask, portion, f"{why} {work}")
    ask = (f"₹{base} ధర గల పుస్తకంపై {p}% తగ్గింపు ఇస్తే చెల్లించాల్సిన మొత్తం ఎన్ని రూపాయలు?"
           if te else f"A book costs ₹{base} before a {p}% discount. What is the final price in rupees?")
    why = ("ధర నుంచి తగ్గింపు తీసివేయండి." if te else "Subtract the discount from the original price.")
    return _numeric(ask, base - portion, f"{work} {why} {base} − {portion} = {base - portion}.")


GENERATORS = {"fractions": _fractions, "ratios": _ratios, "percentages": _percentages}


def assemble(topic_id, section, lang, seed):
    """Construct three items and independently permute each answer key."""
    rng = Random(seed)
    items = []
    for item in rng.sample(section["questions"], 2 if topic_id in GENERATORS else 3):
        choices = [option[lang] for option in item["options"]]
        correct = choices.pop(item["answer"])
        items.append((item["question"][lang], [correct, *choices], item["feedback"][lang], False))
    if topic_id in GENERATORS:
        items.append((*GENERATORS[topic_id](rng, section["level"], lang), True))
    rng.shuffle(items)
    result = []
    for question, choices, reason, generated in items:
        order = rng.sample(range(3), 3)
        result.append({"question": question, "options": [choices[i] for i in order],
                       "answer": order.index(0), "feedback": reason, "generated": generated})
    return result

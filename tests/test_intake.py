import io

import pytest

from symphysis.intake import IntakeError, read_survey
from symphysis.questionnaire import QuestionnaireError, check_answer, is_visible, normalise

SURVEY_TEXT = """# Site data survey

## Background

1. What is your main role?
- Structural engineer
- Data engineer
- Other

2. Which records do you use? Select all that apply, up to 2.
[ ] Drawings
[ ] Sensor data
[ ] Permits

## Trust

3. How much do you trust sensor data? (1 = Not at all, 5 = Completely)
4. Rank these by importance:
a) Accuracy
b) Timeliness
5. Rate each statement

| | Disagree | Neutral | Agree |
|---|---|---|---|
| Data arrive on time | | | |
| Data are complete | | | |

6. How many years have you worked with site data?
7. What would you change first?
"""


def _by_id(result):
    return {q["id"]: q for q in normalise(result["questionnaire"])["questions"]}


def _check_full(result):
    q = _by_id(result)
    assert [q[f"q{i}"]["type"] for i in range(1, 8)] == ["single", "multi", "scale", "rank", "matrix", "number", "text"]
    assert [o["label"] for o in q["q1"]["options"]] == ["Structural engineer", "Data engineer", "Other"]
    assert q["q2"]["max_choices"] == 2
    assert (q["q3"]["min"], q["q3"]["max"], q["q3"]["max_label"]) == (1, 5, "Completely")
    assert [r["label"] for r in q["q5"]["rows"]] == ["Data arrive on time", "Data are complete"]


def test_text_and_markdown_give_typed_questions():
    for name in ("a.txt", "a.md"):
        result = read_survey(name, SURVEY_TEXT.encode())
        _check_full(result)
        assert result["title"] == "Site data survey"
        assert [s["title"] for s in normalise(result["questionnaire"])["sections"]] == ["Background", "Trust"]


def test_docx_lists_and_tables_are_read():
    docx = pytest.importorskip("docx")
    doc = docx.Document()
    doc.add_heading("Site data survey", 0)
    doc.add_heading("Trust", 1)
    doc.add_paragraph("1. What is your main role?")
    for o in ("Engineer", "Manager"):
        doc.add_paragraph(o, style="List Bullet")
    doc.add_paragraph("2. Rate each statement")
    t = doc.add_table(rows=2, cols=3)
    for cell, text in zip([c for r in t.rows for c in r.cells], ["", "No", "Yes", "On time", "", ""]):
        cell.text = text
    buf = io.BytesIO()
    doc.save(buf)
    q = _by_id(read_survey("a.docx", buf.getvalue()))
    assert q["q1"]["type"] == "single" and q["q2"]["type"] == "matrix"
    assert [r["label"] for r in q["q2"]["rows"]] == ["On time"]


def test_criteria_bullets_still_work_for_best_worst_studies():
    r = read_survey("c.md", b"---\nid: x\ntitle: T\ninstrument: bwm\n---\n# Criteria\n\n- Q: Quality\n- PT: Provenance trust\n")
    assert r["criteria"] == [{"code": "Q", "label": "Quality"}, {"code": "PT", "label": "Provenance trust"}]
    assert (r["id"], r["instrument"]) == ("x", "bwm")


LSS = """<?xml version="1.0"?><document><LimeSurveyDocType>Survey</LimeSurveyDocType>
<surveys><rows><row><sid>1</sid><language>en</language></row></rows></surveys>
<surveys_languagesettings><rows><row><surveyls_language>en</surveyls_language><surveyls_title><![CDATA[Trust <b>study</b>]]></surveyls_title></row></rows></surveys_languagesettings>
<groups><rows><row><gid>7</gid><group_order>1</group_order></row></rows></groups>
<group_l10ns><rows><row><gid>7</gid><language>en</language><group_name>Main</group_name></row></rows></group_l10ns>
<questions><rows>
<row><qid>2</qid><gid>7</gid><type>F</type><title>GRID</title><question_order>2</question_order><mandatory>N</mandatory><relevance>USE.NAOK == "Y"</relevance></row>
<row><qid>1</qid><gid>7</gid><type>Y</type><title>USE</title><question_order>1</question_order><mandatory>Y</mandatory><relevance>1</relevance></row>
<row><qid>3</qid><gid>7</gid><type>X</type><title>INFO</title><question_order>3</question_order></row>
<row><qid>4</qid><gid>7</gid><type>M</type><title>PICK</title><question_order>4</question_order></row>
</rows></questions>
<subquestions><rows>
<row><qid>21</qid><parent_qid>2</parent_qid><title>R1</title><question_order>1</question_order></row>
<row><qid>41</qid><parent_qid>4</parent_qid><title>P1</title><question_order>1</question_order></row>
<row><qid>42</qid><parent_qid>4</parent_qid><title>P2</title><question_order>2</question_order></row>
</rows></subquestions>
<answers><rows><row><aid>1</aid><qid>2</qid><code>A1</code><sortorder>1</sortorder></row><row><aid>2</aid><qid>2</qid><code>A2</code><sortorder>2</sortorder></row></rows></answers>
<answer_l10ns><rows><row><aid>1</aid><language>en</language><answer>Low</answer></row><row><aid>2</aid><language>en</language><answer>High</answer></row></rows></answer_l10ns>
<question_l10ns><rows>
<row><qid>1</qid><language>de</language><question>Nutzen?</question></row><row><qid>1</qid><language>en</language><question>Do you use it?</question></row>
<row><qid>2</qid><language>en</language><question>Rate</question></row><row><qid>21</qid><language>en</language><question>Speed</question></row>
<row><qid>4</qid><language>en</language><question>Pick</question></row><row><qid>41</qid><language>en</language><question>One</question></row><row><qid>42</qid><language>en</language><question>Two</question></row>
</rows></question_l10ns></document>"""


def test_limesurvey_types_options_order_and_conditions():
    r = read_survey("s.lss", LSS.encode())
    q = _by_id(r)
    assert r["title"] == "Trust study"
    assert list(q) == ["USE", "GRID", "PICK"]
    assert q["USE"]["text"] == "Do you use it?" and q["USE"]["required"]
    assert q["GRID"]["type"] == "matrix" and [o["label"] for o in q["GRID"]["options"]] == ["Low", "High"]
    assert q["GRID"]["show_if"] == {"question": "USE", "in": ["Y"]}
    assert [o["label"] for o in q["PICK"]["options"]] == ["One", "Two"]
    assert any("INFO" in w for w in r["warnings"])


def test_limesurvey_does_not_read_local_files(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("TOPSECRET")
    bad = LSS.replace('<?xml version="1.0"?>', f'<?xml version="1.0"?><!DOCTYPE d [<!ENTITY x SYSTEM "file://{secret}">]>').replace("Do you use it?", "&x;")
    assert "TOPSECRET" not in str(read_survey("s.lss", bad.encode()))


def test_unusable_files_say_why():
    with pytest.raises(IntakeError, match="supported"):
        read_survey("a.exe", b"x")
    with pytest.raises(IntakeError, match="could not be opened"):
        read_survey("a.pdf", b"not a pdf")


def test_normalise_reports_every_problem_at_once():
    with pytest.raises(QuestionnaireError) as e:
        normalise({"questions": [{"id": "a", "type": "single", "text": "x", "options": ["one"]}, {"id": "a", "type": "nope", "text": ""},
                                 {"id": "b", "type": "text", "text": "t", "show_if": {"question": "zz", "in": ["1"]}}]})
    assert len(e.value.problems) == 5


def test_answers_are_checked_per_type():
    qs = {q["id"]: q for q in normalise({"questions": [
        {"id": "s", "type": "single", "text": "s", "options": ["x", "y"]},
        {"id": "m", "type": "multi", "text": "m", "options": ["x", "y", "z"], "max_choices": 2, "show_if": {"question": "s", "in": ["A1"]}},
        {"id": "r", "type": "rank", "text": "r", "options": ["x", "y"]},
        {"id": "g", "type": "matrix", "text": "g", "rows": ["p", "q"], "options": ["x", "y"]},
        {"id": "n", "type": "scale", "text": "n", "min": 1, "max": 5}]})["questions"]}
    good = {"s": "A1", "m": ["A1", "A3"], "r": ["A2", "A1"], "g": {"R1": "A1", "R2": "A2"}, "n": 4}
    bad = {"s": "A9", "m": ["A1", "A2", "A3"], "r": ["A2"], "g": {"R1": "A1"}, "n": True}
    for k in qs:
        assert check_answer(qs[k], good[k]) == [] and check_answer(qs[k], None) == []
        assert check_answer(qs[k], bad[k])
    assert is_visible(qs["m"], {"s": {"answer": "A1"}}) and not is_visible(qs["m"], {"s": {"answer": None}})


def test_word_lists_get_back_the_numbers_and_bullets_word_does_not_store():
    from docx import Document

    doc = Document()
    doc.add_heading("Site data", 0)
    doc.add_paragraph("Which record do you use most?", style="List Number")
    doc.add_paragraph("Paper", style="List Bullet")
    doc.add_paragraph("Photos", style="List Bullet")
    doc.add_paragraph("What would you change?", style="List Number")
    buf = io.BytesIO()
    doc.save(buf)
    got = read_survey("s.docx", buf.getvalue())
    assert got["title"] == "Site data"
    assert [(q["type"], len(q.get("options") or [])) for q in got["questionnaire"]["questions"]] == [("single", 2), ("text", 0)]


def test_symbol_font_bullets_from_pdf_files_are_bullets():
    from symphysis.intake import _GLYPH_BULLET

    assert _GLYPH_BULLET.sub("- ", "\uf0b7 Missing timestamps") == "- Missing timestamps"

"""Explicit live checks using only synthetic text, never the user's database."""
import json
from app.ai.builtin import classify, summarize


def main():
    cases = [
        ("en", "positive", "The instructor is excellent. Her explanations make difficult concepts easy."),
        ("en", "negative", "I cannot understand how assignments are graded. We need a rubric."),
        ("ru", "positive", "Преподаватель понятно объясняет материал и отвечает на вопросы. Практические задания очень полезные."),
        ("ru", "negative", "Критерии оценивания непонятные. Объясните пожалуйста как выставляются оценки."),
        ("kk", "positive", "Сабақтар түсінікті және практикалық тапсырмалар пайдалы. Оқытушы сұрақтарға толық жауап береді."),
        ("kk", "negative", "Тапсырмалар тым көп, бағалау талаптары түсініксіз. Кері байланысты уақытында беруді сұраймын."),
    ]
    outputs = classify([item[2] for item in cases])
    for (language, sentiment, _), result in zip(cases, outputs):
        actual = result["analysis"]
        assert actual["language"] == language, (language, actual)
        assert actual["sentiment"] == sentiment, (sentiment, actual)
    comments = [("example-1", "The grading instructions are unclear. Please provide a marking rubric."), ("example-2", "I cannot understand how assignments are graded. Clear criteria would help."), ("example-3", "The teacher explains clearly but marking requirements are confusing.")]
    summary = summarize(comments)
    ids = {item[0] for item in comments}
    assert summary.recommendations and all(set(item.evidence_ids) <= ids for item in summary.recommendations)
    assert any(word in json.dumps(summary.model_dump()).lower() for word in ("grading", "rubric", "criteria", "assessment"))
    print(json.dumps({"multilingual_checks": len(cases), "summary": summary.model_dump()}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

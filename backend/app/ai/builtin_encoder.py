"""Multilingual neural nearest-prototype classification, in an isolated process.

Class descriptions define the labels, not the results. Every result requires
inference through the pretrained quantized MiniLM model. No lexical sentiment
fallback is provided. Language labels use the supported scripts, not an LLM.
"""
import json
from pathlib import Path
import re
import sys

PROTOTYPES = [
    ("Teaching quality", "positive", "The teacher explains concepts clearly and helps students understand the subject."),
    ("Teaching quality", "negative", "The teacher explains things badly and the explanations are confusing and unclear."),
    ("Communication", "positive", "The teacher answers questions and provides helpful feedback promptly."),
    ("Communication", "negative", "Feedback arrives too late and questions are not answered."),
    ("Course difficulty", "positive", "The content is easy to understand and the course level is appropriate."),
    ("Course difficulty", "negative", "The course is too difficult and moves too fast to follow."),
    ("Learning materials", "positive", "The books, slides and course resources are useful, complete and well prepared."),
    ("Learning materials", "negative", "Learning resources are missing, outdated, incomplete and hard to use."),
    ("Workload", "positive", "The amount of homework is manageable and students have enough time to complete tasks."),
    ("Workload", "negative", "There are far too many assignments, an excessive workload and overlapping deadlines."),
    ("Assessment fairness", "positive", "Grading is fair and marking requirements and assessment criteria are clear."),
    ("Assessment fairness", "negative", "Grading instructions and assessment criteria are unclear and confusing."),
    ("Course organization", "positive", "The course is well organized and the schedule and deadlines are clearly communicated."),
    ("Course organization", "negative", "The course is poorly organized and the timetable and deadlines are confusing."),
    ("Student engagement", "positive", "Interactive activities and discussions help students participate and stay interested."),
    ("Student engagement", "negative", "Lessons are boring and students have no opportunities to participate or discuss."),
    ("Technical issues", "positive", "The online learning platform works reliably and files open correctly."),
    ("Technical issues", "negative", "The online learning platform is broken and files cannot be opened or uploaded."),
    ("Learning environment", "positive", "The classrooms are comfortable and provide a quiet supportive place to study."),
    ("Learning environment", "negative", "The classrooms are noisy, overcrowded and uncomfortable."),
]


def language(text):
    if re.search("[әғқңөұүһіӘҒҚҢӨҰҮҺІ]", text):
        return "kk"
    if re.search("[А-Яа-яЁё]", text):
        return "ru"
    if re.search("[A-Za-z]", text):
        return "en"
    return "other"


class Encoder:
    def __init__(self, directory):
        import numpy as np
        import onnxruntime as ort
        import sentencepiece as spm
        ort.disable_telemetry_events()
        self.np = np
        options = ort.SessionOptions()
        options.intra_op_num_threads = options.inter_op_num_threads = 1
        options.enable_cpu_mem_arena = False
        options.log_severity_level = 3
        directory = Path(directory)
        # The original compact SentencePiece vocabulary avoids the large
        # temporary JSON tokenizer allocations on small cloud instances.
        self.tokenizer = spm.SentencePieceProcessor(model_file=str(directory / "sentencepiece.bpe.model"))
        self.model = ort.InferenceSession(str(directory / "encoder.onnx"), sess_options=options, providers=["CPUExecutionProvider"])
        self.prototypes = np.stack([self.encode(item[2]) for item in PROTOTYPES])
        self.neutral = np.stack([self.encode("The course meets twice a week and assignments are submitted online."), self.encode("The syllabus lists five assignments during the semester.")])

    def encode(self, text):
        np = self.np
        # XLM-R's fairseq mapping: BOS=0, PAD=1, EOS=2, UNK=3;
        # regular SentencePiece IDs are shifted by one.
        ids = [0] + [item + 1 if item else 3 for item in self.tokenizer.encode(text)[:126]] + [2]
        feed = {"input_ids": np.array([ids], dtype=np.int64), "attention_mask": np.ones((1, len(ids)), dtype=np.int64), "token_type_ids": np.zeros((1, len(ids)), dtype=np.int64)}
        output = self.model.run(None, {item.name: feed[item.name] for item in self.model.get_inputs()})[0]
        vector = output[0].mean(axis=0)
        return vector / max(float(np.linalg.norm(vector)), 1e-10)

    def analyze(self, text):
        np = self.np
        pieces = [part.strip() for part in re.split(r"[.!?;\n]+|,|\bbut\b|\bно\b|\bбірақ\b", text, flags=re.I) if len(part.strip()) >= 12][:8]
        if not pieces:
            pieces = [text]
        patterns = []
        for piece in pieces:
            scores = self.prototypes @ self.encode(piece)
            best = int(np.argmax(scores))
            positive = float(np.max(scores[::2]))
            negative = float(np.max(scores[1::2]))
            topic, polarity, description = PROTOTYPES[best]
            if max(positive, negative) < 0.28 or abs(positive - negative) < 0.025:
                polarity = "neutral"
            pattern = {"topic": topic, "sentiment": polarity, "description": description if polarity != "neutral" else "No clear positive or negative experience was identified."}
            if pattern not in patterns:
                patterns.append(pattern)
        # A request for clearer criteria can resemble a positive class description.
        # Do not turn opposing labels for the same topic into a claimed strength.
        negative_topics = {item["topic"] for item in patterns if item["sentiment"] == "negative"}
        patterns = [item for item in patterns if not (item["sentiment"] == "positive" and item["topic"] in negative_topics)]
        scores = self.prototypes @ self.encode(text)
        best = int(np.argmax(scores))
        positive, negative = float(np.max(scores[::2])), float(np.max(scores[1::2]))
        sentiment = PROTOTYPES[best][1]
        if max(positive, negative) < 0.28 or abs(positive - negative) < 0.025 or float(np.max(self.neutral @ self.encode(text))) >= max(positive, negative):
            sentiment = "neutral"
        if len(pieces) == 2 and {item["sentiment"] for item in patterns} == {"positive", "negative"}:
            sentiment = "neutral"
        topics = list(dict.fromkeys(item["topic"] for item in patterns))[:10]
        return {"analysis": {"sentiment": sentiment, "confidence": None, "topics": topics, "language": language(text)}, "patterns": patterns}


if __name__ == "__main__":
    request = json.load(sys.stdin)
    if not isinstance(request.get("comments"), list) or not 1 <= len(request["comments"]) <= 100:
        raise SystemExit("Invalid classifier input")
    encoder = Encoder(request["directory"])
    result = [encoder.analyze(str(text)[:4000]) for text in request["comments"]]
    print(json.dumps(result, ensure_ascii=False))

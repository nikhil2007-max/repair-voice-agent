"""Small RAG over faq.md: retrieve with TF-IDF, then answer only from what was retrieved."""
import os
from pathlib import Path
from typing import Optional

from pydantic import BaseModel
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

STOP = ["what", "is", "the", "how", "much", "will", "do", "you", "your", "a", "an", "are",
        "there", "can", "i", "be", "hai", "ka", "kya", "ho"]
THRESHOLD = 0.6  # offline mode: below this we say "I don't know"


def _load():
    questions, answers = [], []
    text = (Path(__file__).parent.parent / "faq.md").read_text(encoding="utf-8")
    for block in text.split("\n## ")[1:]:
        head, body = block.split("\n", 1)
        for variant in head.split("|"):
            questions.append(variant.strip())
            answers.append(body.strip())
    return questions, answers


QUESTIONS, ANSWERS = _load()
VECTORIZER = TfidfVectorizer(stop_words=STOP)
MATRIX = VECTORIZER.fit_transform(QUESTIONS)


class Grounded(BaseModel):
    found: bool
    answer: str


def answer(question: str) -> Optional[str]:
    """Return an answer from the FAQ, or None if it is not there."""
    scores = cosine_similarity(VECTORIZER.transform([question]), MATRIX)[0]
    if os.getenv("MODEL"):
        from langchain.chat_models import init_chat_model

        # The FAQ is tiny, so pass the best matches and let the model judge.
        best = scores.argsort()[::-1][:6]
        context = "\n".join(f"Q: {QUESTIONS[i]}\nA: {ANSWERS[i]}" for i in best)
        model = init_chat_model(os.environ["MODEL"], temperature=0)
        result = model.with_structured_output(Grounded).invoke([
            ("system", "Answer ONLY from the context. If the context does not directly answer "
                       "the question, set found=false. A visit charge is not a repair cost.\n"
                       + context),
            ("human", question)])
        return result.answer if result.found else None
    i = scores.argmax()
    return ANSWERS[i] if scores[i] >= THRESHOLD else None

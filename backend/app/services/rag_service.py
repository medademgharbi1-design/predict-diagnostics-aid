import os
from pathlib import Path

from ..schemas.rag import RagRequest, RagResponse, RagSource


class RagService:
    def __init__(self) -> None:
        backend_dir = Path(__file__).resolve().parents[2]
        self.docs_dir = backend_dir.parent / "data" / "docs"
        self.index_dir = backend_dir / "vectorstore"
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.api_key = os.getenv("GROQ_API_KEY")
        self.model_name = os.getenv("MODEL_NAME", "openai/gpt-oss-20b")

    def read_document(self, path: Path) -> str:
        if path.suffix.lower() == ".pdf":
            try:
                from pypdf import PdfReader

                reader = PdfReader(str(path))
                return "\n\n".join(page.extract_text() or "" for page in reader.pages)
            except Exception:
                return ""
        if path.suffix.lower() in {".txt", ".md"}:
            return path.read_text(encoding="utf-8", errors="ignore")
        return ""

    def retrieve(self, question: str, limit: int = 4) -> list[RagSource]:
        sources: list[RagSource] = []
        if not self.docs_dir.exists():
            return sources

        terms = {word.lower().strip(".,;:") for word in question.split() if len(word) > 3}
        for path in sorted(self.docs_dir.iterdir()):
            if not path.is_file():
                continue
            text = self.read_document(path)
            chunks = [chunk.strip() for chunk in text.split("\n\n") if chunk.strip()]
            for chunk in chunks:
                chunk_words = {word.lower().strip(".,;:") for word in chunk.split()}
                overlap = len(terms.intersection(chunk_words))
                score = min(0.99, 0.55 + overlap * 0.08)
                sources.append(RagSource(
                    document=path.name,
                    section="Maintenance document",
                    excerpt=chunk[:500],
                    score=score,
                ))
        sources.sort(key=lambda source: source.score or 0, reverse=True)
        return sources[:limit]

    def query(self, request: RagRequest) -> RagResponse:
        sources = self.retrieve(request.question)
        context = "\n\n".join(
            f"[{source.document} - {source.section}] {source.excerpt}"
            for source in sources
        )
        prediction = request.active_prediction

        if self.api_key:
            from groq import Groq

            state = prediction.predicted_class if prediction else "not evaluated"
            prompt = (
                "You are an industrial motor maintenance assistant. "
                "Answer in " + ("French" if request.language == "fr" else "English") + ". "
                "Use only the supplied context and clearly label uncertainty.\n\n"
                f"Active prediction: {state}\n\n"
                f"Context:\n{context or 'No local documents available.'}"
            )
            history = [
                {"role": message.role, "content": message.content}
                for message in request.history[-8:]
            ]
            result = Groq(api_key=self.api_key).chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": prompt},
                    *history,
                    {"role": "user", "content": request.question},
                ],
                temperature=0.2,
            )
            answer = result.choices[0].message.content
            if not answer:
                raise RuntimeError("Groq returned an empty chat completion")
            return RagResponse(answer=answer, sources=sources)

        french = request.language == "fr"
        state = prediction.predicted_class.replace("_", " ") if prediction else ("non évalué" if french else "not evaluated")
        if french:
            answer = (
                "### Évaluation technique\n"
                f"État du moteur : **{state}**.\n\n"
                "1. Couper et isoler le moteur avant toute intervention.\n"
                "2. Vérifier les roulements, les fixations et l’alignement de l’arbre.\n"
                "3. Comparer température, courant et vibration aux limites du fabricant.\n\n"
                "**Mode hors ligne** — aucune clé Groq configurée ou aucun document récupérable."
            )
        else:
            answer = (
                "### Technical assessment\n"
                f"Motor condition: **{state}**.\n\n"
                "1. Safely stop and isolate the motor before inspection.\n"
                "2. Inspect bearings, mounting bolts, and shaft alignment.\n"
                "3. Compare temperature, current draw, and vibration with manufacturer limits.\n\n"
                "**Offline mode** — no Groq key configured or no recoverable documents."
            )
        return RagResponse(answer=answer, sources=sources)


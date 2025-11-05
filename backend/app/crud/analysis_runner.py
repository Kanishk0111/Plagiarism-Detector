import time
import difflib
import asyncio
import logging
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.corpus import CorpusDocument
from app.models.analysis import AnalysisStatus, Analysis
from app.crud.analysis import analysis_crud
from app.crud.similarity_match import similarity_match_crud
from app.services.plagiarism_engine import compute_tfidf_similarity

# Configure local logger
logger = logging.getLogger(__name__)


# ==============================================================
# ASYNC WRAPPER (to prevent FastAPI blocking)
# ==============================================================
async def run_analysis_process(db: Session, analysis_id: int):
    """
    Async wrapper to run the plagiarism analysis in a background thread.
    Prevents blocking FastAPI event loop.
    """
    await asyncio.to_thread(_run_analysis_sync, db, analysis_id)


# ==============================================================
# CORE PLAGIARISM ANALYSIS LOGIC (SYNC)
# ==============================================================
def _run_analysis_sync(db: Session, analysis_id: int):
    """Heavy plagiarism analysis process — runs safely in a thread."""

    logger.info(f"🚀 Starting plagiarism analysis ID={analysis_id}")

    # 1️⃣ Fetch the analysis record
    analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if not analysis:
        raise ValueError(f"Analysis {analysis_id} not found")

    # Mark analysis as IN_PROGRESS
    analysis_crud.update_status(db, analysis, AnalysisStatus.IN_PROGRESS)
    db.commit()

    start_time = time.time()

    try:
        # 2️⃣ Fetch source document
        doc = db.query(Document).filter(Document.id == analysis.source_document_id).first()
        if not doc:
            raise ValueError("Source document not found")

        # 3️⃣ Fetch all active corpus documents
        corpus_docs = db.query(CorpusDocument).filter(CorpusDocument.is_active == True).all()
        if not corpus_docs:
            raise ValueError("No active corpus documents found")

        # 4️⃣ Read source document text
        with open(doc.file_path, "r", encoding="utf-8", errors="ignore") as f:
            source_text = f.read()

        # 5️⃣ Prepare comparison texts
        compare_texts = []
        valid_corpus_docs = []

        for corpus_doc in corpus_docs:
            try:
                with open(corpus_doc.file_path, "r", encoding="utf-8", errors="ignore") as f:
                    corpus_text = f.read()
                compare_texts.append(corpus_text)
                valid_corpus_docs.append(corpus_doc)
            except Exception as e:
                logger.warning(f"⚠️ Skipping corpus doc {corpus_doc.id}: {e}")
                continue

        # 6️⃣ Compute similarity (TF-IDF → fallback to difflib)
        try:
            similarities = [
                compute_tfidf_similarity(source_text, t)["similarity_score"]
                for t in compare_texts
            ]
            method_used = "TF-IDF Cosine"
        except Exception as tfidf_error:
            logger.warning(f"TF-IDF failed, using difflib fallback: {tfidf_error}")
            similarities = [
                difflib.SequenceMatcher(None, source_text, t).ratio()
                for t in compare_texts
            ]
            method_used = "Difflib Fallback"

        # 7️⃣ Store similarity results
        results = []
        for corpus_doc, score in zip(valid_corpus_docs, similarities):
            results.append({
                "corpus_id": corpus_doc.id,
                "filename": corpus_doc.filename,
                "similarity": round(score * 100, 2)
            })

            similarity_match_crud.create_match(
                db=db,
                analysis_id=analysis.id,
                source_document_id=doc.id,
                corpus_document_id=corpus_doc.id,
                similarity_score=score
            )

        db.commit()

        # 8️⃣ Compute aggregate statistics
        scores = [r["similarity"] for r in results]
        avg_score = sum(scores) / len(scores) if scores else 0
        max_score = max(scores) if scores else 0
        min_score = min(scores) if scores else 0

        # 9️⃣ Update analysis summary
        analysis_crud.update_results(
            db=db,
            analysis=analysis,
            overall_score=avg_score,
            max_score=max_score,
            min_score=min_score,
            avg_score=avg_score,
            total_comparisons=len(results),
            processing_time=round(time.time() - start_time, 2)
        )
        db.commit()

        # 🔟 Mark as COMPLETED
        analysis_crud.update_status(db, analysis, AnalysisStatus.COMPLETED)
        db.commit()

        logger.info(f"✅ Analysis {analysis_id} completed using {method_used}. "
                    f"Avg={avg_score:.2f}%, Max={max_score:.2f}%")

        return {"status": "completed", "avg_similarity": avg_score}

    except Exception as e:
        db.rollback()
        analysis_crud.update_status(db, analysis, AnalysisStatus.FAILED, str(e))
        db.commit()
        logger.error(f"❌ Analysis {analysis_id} failed: {e}", exc_info=True)
        raise e

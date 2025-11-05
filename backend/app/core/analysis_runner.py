import time
from sqlalchemy.orm import Session
from app.crud import analysis_crud, similarity_match_crud, corpus_crud, document_crud
from app.models.analysis import AnalysisStatus
from app.core.utils.text_processing import calculate_similarity_tfidf

def process_analysis(db: Session, analysis_id: int):
    """Run the full plagiarism analysis pipeline."""
    start_time = time.time()

    analysis = analysis_crud.get(db, analysis_id)
    if not analysis:
        return

    try:
        analysis_crud.update_status(db, analysis, AnalysisStatus.RUNNING)

        # Get the source document
        source_doc = document_crud.get(db, analysis.source_document_id)
        if not source_doc or not source_doc.content:
            analysis_crud.update_status(db, analysis, AnalysisStatus.FAILED, "Source document has no content")
            return

        # Get corpus documents
        corpus_docs = corpus_crud.get_all(db)
        if not corpus_docs:
            analysis_crud.update_status(db, analysis, AnalysisStatus.FAILED, "No corpus documents available")
            return

        total_comparisons = 0
        scores = []

        # Compare source doc against each corpus doc
        for corpus_doc in corpus_docs:
            score = calculate_similarity_tfidf(source_doc.content, corpus_doc.content)
            scores.append(score)
            total_comparisons += 1

            # Save match
            similarity_match_crud.create_match(
                db=db,
                analysis_id=analysis.id,
                source_document_id=source_doc.id,
                corpus_document_id=corpus_doc.id,
                similarity_score=score
            )

        if not scores:
            analysis_crud.update_status(db, analysis, AnalysisStatus.FAILED, "No comparisons completed")
            return

        processing_time = time.time() - start_time
        analysis_crud.update_results(
            db=db,
            analysis=analysis,
            overall_score=sum(scores) / len(scores),
            max_score=max(scores),
            min_score=min(scores),
            avg_score=sum(scores) / len(scores),
            total_comparisons=total_comparisons,
            processing_time=processing_time
        )

        analysis_crud.update_status(db, analysis, AnalysisStatus.COMPLETED)

    except Exception as e:
        analysis_crud.update_status(db, analysis, AnalysisStatus.FAILED, str(e))

from app.api.routes import engine
from app.workflows import code_review, summarization, data_quality
from app.tools import definitions

def register_all_workflows():
    # Register Code Review
    engine.register_node("extract_functions", code_review.extract_functions)
    engine.register_node("check_complexity", code_review.check_complexity)
    engine.register_node("detect_issues", code_review.detect_issues)
    engine.register_node("suggest_improvements", code_review.suggest_improvements)
    engine.register_condition("code_quality_gate", code_review.quality_gate)
    
    # Register Summarization
    engine.register_node("split_text", summarization.split_text)
    engine.register_node("generate_summaries", summarization.generate_summaries)
    engine.register_node("merge_summaries", summarization.merge_summaries)
    engine.register_node("refine_summary", summarization.refine_summary)
    engine.register_condition("summary_length_gate", summarization.summary_length_condition)
    
    # Register Data Quality
    engine.register_node("profile_data", data_quality.profile_data)
    engine.register_node("identify_anomalies", data_quality.identify_anomalies)
    engine.register_node("generate_rules", data_quality.generate_rules)
    engine.register_node("apply_rules", data_quality.apply_rules)
    engine.register_condition("anomaly_gate", data_quality.anomaly_condition)

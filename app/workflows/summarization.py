def split_text(state):
    text = state.get("text", "")
    # Mock split by 50 chars
    chunks = [text[i:i+50] for i in range(0, len(text), 50)]
    return {"chunks": chunks}

def generate_summaries(state):
    chunks = state.get("chunks", [])
    summaries = [f"Summ({c[:10]}...)" for c in chunks]
    return {"summaries": summaries}

def merge_summaries(state):
    summaries = state.get("summaries", [])
    merged = " ".join(summaries)
    return {"merged_summary": merged}

def refine_summary(state):
    current = state.get("merged_summary", "")
    # Mock refinement: make it shorter
    if len(current) > 20:
        refined = current[:-5] # remove 5 chars
    else:
        refined = current
    return {"final_summary": refined, "merged_summary": refined} 
    # Update merged_summary so loop works if we looped back to refine?
    # The prompt says "Refine final summary", then "Stop when summary length under a limit".
    # Assuming loop: Refine -> Check Limit -> (Loop Refine) or Stop.

def summary_length_condition(state) -> str:
    summary = state.get("final_summary", "")
    if len(summary) < 50: # Threshold
        return None # End
    return "refine_summary"

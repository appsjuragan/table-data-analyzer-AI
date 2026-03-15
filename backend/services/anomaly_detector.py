import requests
import json
import pandas as pd
import logging
import os
import re

# Configuration
AI_PROVIDER = os.environ.get("AI_PROVIDER", "lmstudio")
LM_STUDIO_URL = os.environ.get("LM_STUDIO_URL", "http://localhost:1234/v1/chat/completions")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2:0.5b")

logging.basicConfig(level=logging.INFO)

def call_ai(prompt: str):
    """Abstraction layer for AI providers with raw logging."""
    if AI_PROVIDER == "ollama":
        payload = {"model": OLLAMA_MODEL, "prompt": prompt, "format": "json", "stream": False}
        try:
            resp = requests.post(OLLAMA_URL, json=payload, timeout=30)
            if resp.status_code == 200:
                return resp.json().get('response', '{}')
        except Exception as e:
            logging.error(f"Ollama error: {e}")
    else:
        payload = {
            "model": "local-model",
            "messages": [
                {"role": "system", "content": "You are a data cleaning assistant. Always respond with valid JSON and no other text."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.1,
        }
        try:
            resp = requests.post(LM_STUDIO_URL, json=payload, timeout=30)
            if resp.status_code == 200:
                raw_content = resp.json()['choices'][0]['message']['content']
                logging.info(f"Raw AI Response: {raw_content}")
                return raw_content
        except Exception as e:
            logging.error(f"LM Studio error: {e}")
    return None

def extract_json(text: str):
    """Robustly extract JSON (list or object) from AI response, handling single quotes and markdown."""
    if not text:
        return None
    try:
        # 1. Clean markdown blocks if present
        text = re.sub(r'```(?:json)?|```', '', text).strip()
        
        # 2. Extract the first valid looking JSON block
        match = re.search(r'([\[\{].*[\]\}])', text, re.DOTALL)
        if match:
            blob = match.group(1)
            try:
                # Try standard JSON first
                return json.loads(blob)
            except json.JSONDecodeError:
                # 3. Fallback: Try fixing common LLM mistakes (single quotes, trailing commas)
                try:
                    # Replace single quotes with double quotes for keys/values
                    # This is naive but works for simple cases common in LLMs
                    fixed = re.sub(r"'(.*?)'", r'"\1"', blob)
                    return json.loads(fixed)
                except:
                    # Last resort: use ast.literal_eval if it's valid Python dict/list
                    import ast
                    try:
                        return ast.literal_eval(blob)
                    except:
                        logging.error(f"Failed to parse JSON blob: {blob[:100]}...")
                        return None
        return json.loads(text)
    except Exception as e:
        logging.error(f"JSON extraction error: {e}")
        return None

def detect_anomalies_in_df(df: pd.DataFrame, max_rows: int = 50, batch_size: int = 5):
    anomalies = []
    columns = df.columns.tolist()
    subset_df = df.head(max_rows)
    
    rows_to_process = []
    for idx, row in subset_df.iterrows():
        row_dict = row.where(pd.notna(row), None).to_dict()
        rows_to_process.append({"row_id": int(idx), "data": row_dict})
        
    for i in range(0, len(rows_to_process), batch_size):
        batch = rows_to_process[i:i + batch_size]
        
        prompt = (
            f"Objective: Identify anomalies (bad/outlier/missing data) in the provided rows.\n"
            f"Columns: {columns}\n"
            f"Data Batch (JSON): {json.dumps(batch)}\n\n"
            f"Instructions:\n"
            f"1. Evaluate each row independently based on columns and context.\n"
            f"2. Respond with ONLY a JSON list of objects for anomalous rows.\n"
            f"3. Each object MUST include: {{\"row_id\": integer, \"is_anomaly\": true, \"reason\": \"string explanation\"}}\n"
            f"4. If a row is NOT anomalous, do NOT include it in the list.\n"
            f"Output Format Example: [{{'row_id': 0, 'is_anomaly': true, 'reason': 'missing age'}}, ...]"
        )
        
        response_text = call_ai(prompt)
        if response_text:
            parsed_list = extract_json(response_text)
            if isinstance(parsed_list, list):
                for item in parsed_list:
                    if item.get('is_anomaly'):
                        rid = item.get('row_id')
                        # Match back to original data
                        orig = next((r for r in batch if r['row_id'] == rid), None)
                        if orig:
                            anomalies.append({
                                "row_id": rid,
                                "data": orig['data'],
                                "reason": item.get('reason', 'Complexity detected by AI batch scan')
                            })
            elif isinstance(parsed_list, dict) and parsed_list.get('is_anomaly'):
                # Fallback for single object response
                rid = parsed_list.get('row_id')
                orig = next((r for r in batch if r['row_id'] == rid), None)
                if orig:
                    anomalies.append({
                        "row_id": rid,
                        "data": orig['data'],
                        "reason": parsed_list.get('reason', 'Anomaly detected in singleton batch response')
                    })
        elif i == 0 and not anomalies:
            # Fallback if AI server is down
            anomalies.append({
                "row_id": batch[0]['row_id'],
                "data": batch[0]['data'],
                "reason": "AI Service unavailable. Batch processing failed."
            })
            
    return anomalies

def ask_ai_to_complete_data(row_dict: dict, columns: list):
    prompt = (
        f"Fix or complete this data row.\n"
        f"Row: {json.dumps(row_dict)}\n"
        f"Cols: {columns}\n"
        f"Required Output Format: {{\"suggested_data\": <fixed_row_object>, \"thought\": \"your reasoning\"}}"
    )
    
    response_text = call_ai(prompt)
    if response_text:
        parsed = extract_json(response_text)
        if parsed:
            return parsed
    return {"suggested_data": row_dict, "thought": "AI could not provide a specific conclusion."}

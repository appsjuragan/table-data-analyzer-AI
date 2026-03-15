from fastapi import FastAPI, UploadFile, File, HTTPException, Body, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import shutil
import os
import uuid
import pandas as pd
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from services.data_loader import load_file, load_db_table
from services.anomaly_detector import detect_anomalies_in_df, ask_ai_to_complete_data
from database import SessionLocal, SessionMetadata, AnomalyRecord

app = FastAPI(title="Data Anomalies Marking Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("data_store", exist_ok=True)

# In-memory runtime storage for active dataframes
DATA_STORE: Dict[str, pd.DataFrame] = {}

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class DbConnectRequest(BaseModel):
    uri: str
    table_name: str

class RowActionRequest(BaseModel):
    action: str # "ignore", "delete", "update", "manual_insert"
    new_data: dict = None # Provided for update/manual_insert

@app.get("/api/sessions")
async def list_sessions(db: Session = Depends(get_db)):
    """List all historical analysis sessions."""
    sessions = db.query(SessionMetadata).order_by(SessionMetadata.created_at.desc()).all()
    return sessions

@app.post("/api/upload")
async def upload_file_endpoint(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Uploads a file, saves session to SQLite, and returns info."""
    table_id = str(uuid.uuid4())
    file_path = f"data_store/{table_id}_{file.filename}"
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        df = load_file(file_path, file.filename)
        DATA_STORE[table_id] = df
        
        # Save session metadata to SQLite
        new_session = SessionMetadata(
            id=table_id,
            filename=file.filename,
            columns=df.columns.tolist(),
            total_rows=len(df)
        )
        db.add(new_session)
        db.commit()
        
        return {
            "table_id": table_id,
            "filename": file.filename,
            "columns": df.columns.tolist(),
            "rows": len(df)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/connect")
async def connect_db_endpoint(req: DbConnectRequest, db: Session = Depends(get_db)):
    """Connects to DB, saves session, and returns info."""
    try:
        df = load_db_table(req.uri, req.table_name)
        table_id = str(uuid.uuid4())
        DATA_STORE[table_id] = df
        
        # Save session metadata
        new_session = SessionMetadata(
            id=table_id,
            filename=f"DB Table: {req.table_name}",
            columns=df.columns.tolist(),
            total_rows=len(df)
        )
        db.add(new_session)
        db.commit()
        
        return {
            "table_id": table_id,
            "table_name": req.table_name,
            "columns": df.columns.tolist(),
            "rows": len(df)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/tables/{table_id}/anomalies")
async def get_anomalies(table_id: str, db: Session = Depends(get_db)):
    """Detects anomalies and persists them to SQLite."""
    # Check if we already have persisted anomalies for this session
    existing = db.query(AnomalyRecord).filter(AnomalyRecord.session_id == table_id).all()
    if existing:
        return {
            "table_id": table_id, 
            "anomalies": [{
                "row_id": a.row_id,
                "data": a.data,
                "reason": a.reason,
                "status": a.status
            } for a in existing if a.status == "pending"]
        }

    if table_id not in DATA_STORE:
        # Try to reload if possible (In reality, we'd need to re-read files/db)
        raise HTTPException(status_code=404, detail="Active dataset not found in memory. Please re-upload or select session.")
        
    df = DATA_STORE[table_id]
    anomalies = detect_anomalies_in_df(df)
    
    # Persist anomalies to SQLite
    for ano in anomalies:
        record = AnomalyRecord(
            session_id=table_id,
            row_id=ano['row_id'],
            data=ano['data'],
            reason=ano['reason']
        )
        db.add(record)
    db.commit()
    
    return {"table_id": table_id, "anomalies": anomalies}

@app.post("/api/tables/{table_id}/rows/{row_id}/action")
async def row_action(table_id: str, row_id: int, req: RowActionRequest, db: Session = Depends(get_db)):
    """User actions to correct or discard anomalies (Syncs with SQLite)."""
    if table_id not in DATA_STORE:
        # Recovery attempt: Find the file in data_store
        session = db.query(SessionMetadata).filter(SessionMetadata.id == table_id).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Look for the file: {table_id}_{filename}
        # Note: Actual filename might differ if it was a DB sync, but we usually store files in data_store
        files = [f for f in os.listdir("data_store") if f.startswith(table_id)]
        if files:
            file_path = os.path.join("data_store", files[0])
            DATA_STORE[table_id] = load_file(file_path, session.filename)
        else:
            raise HTTPException(status_code=404, detail="Active dataset not found in memory and local file missing.")
        
    df = DATA_STORE[table_id]
    
    # Update SQLite record status
    record = db.query(AnomalyRecord).filter(
        AnomalyRecord.session_id == table_id, 
        AnomalyRecord.row_id == row_id
    ).first()
    
    if record:
        record.status = req.action if req.action != "update" else "resolved"
        db.commit()
    
    if req.action == "delete":
        if row_id in df.index:
            df = df.drop(index=row_id)
            DATA_STORE[table_id] = df
            return {"status": "deleted"}
    elif req.action == "update":
        if row_id in df.index and req.new_data:
            try:
                for col, val in req.new_data.items():
                    if col in df.columns:
                        # Attempt to cast value to column's dtype to avoid 500 errors
                        try:
                            target_dtype = df[col].dtype
                            if pd.api.types.is_numeric_dtype(target_dtype) and val == "":
                                val = None
                            elif target_dtype != object:
                                val = pd.Series([val]).astype(target_dtype).iloc[0]
                        except:
                            pass # Fallback to original value
                        
                        df.at[row_id, col] = val
                
                updated_row = df.loc[row_id].to_dict()
                updated_row = {k: (v.item() if hasattr(v, 'item') else v) for k, v in updated_row.items()}
                return {"status": "updated", "row": updated_row}
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Data conversion error: {str(e)}")
    elif req.action == "manual_insert":
        if req.new_data:
            new_row_df = pd.DataFrame([req.new_data])
            df = pd.concat([df, new_row_df], ignore_index=True)
            DATA_STORE[table_id] = df
            return {"status": "inserted", "new_row_id": len(df) - 1}
    elif req.action == "ignore":
        return {"status": "ignored"}
    
    return {"status": "failed", "detail": "Invalid action or missing data"}

@app.post("/api/tables/{table_id}/rows/{row_id}/ai_complete")
async def ai_complete_row(table_id: str, row_id: int):
    """Asks AI to complete data."""
    if table_id not in DATA_STORE:
        raise HTTPException(status_code=404, detail="Table not found")
        
    df = DATA_STORE[table_id]
    if row_id not in df.index:
        raise HTTPException(status_code=404, detail="Row not found")
        
    row_data = df.loc[row_id].where(pd.notna(df.loc[row_id]), None).to_dict()
    row_data = {k: (v.item() if hasattr(v, 'item') else v) for k, v in row_data.items()}
    ai_resp = ask_ai_to_complete_data(row_data, df.columns.tolist())
    
    suggested = ai_resp.get("suggested_data", row_data)
    if isinstance(suggested, dict):
        suggested = {k: (v.item() if hasattr(v, 'item') else v) for k, v in suggested.items()}
    
    return {
        "status": "success", 
        "suggested_data": suggested,
        "thought": ai_resp.get("thought", "AI performed internal logic check.")
    }

@app.get("/api/tables/{table_id}")
async def get_table_data(table_id: str, page: int = 1, limit: int = 50):
    if table_id not in DATA_STORE:
        raise HTTPException(status_code=404, detail="Table not active")
    df = DATA_STORE[table_id]
    start = (page - 1) * limit
    end = start + limit
    paginated = df.iloc[start:end]
    paginated = paginated.where(pd.notna(paginated), None)
    
    data = []
    for idx, row in paginated.iterrows():
        row_dict = row.to_dict()
        row_dict = {k: (v.item() if hasattr(v, 'item') else v) for k, v in row_dict.items()}
        row_dict['_id'] = int(idx)
        data.append(row_dict)
        
    return {
        "columns": df.columns.tolist() + ['_id'],
        "total_rows": len(df),
        "data": data
    }

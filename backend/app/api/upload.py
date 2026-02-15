"""
Upload API endpoints.
"""
import uuid
import os
import asyncio
import json
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
import tempfile

from app.core.xes_parser import parse_xes, validate_log
from app.models.schemas import UploadResponse
from app.database import save_event_log, save_domain_context
from app.core.llm_service import get_llm_service

router = APIRouter()

# Directory for storing uploaded files
UPLOAD_DIR = Path(__file__).parent.parent.parent / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/upload", response_model=UploadResponse)
async def upload_xes(file: UploadFile = File(...)):
    """
    Upload and parse XES file.
    
    Returns statistics about the uploaded event log.
    """
    if not file.filename.endswith('.xes'):
        raise HTTPException(status_code=400, detail="File must be a .xes file")
    
    # Generate unique ID
    log_id = str(uuid.uuid4())
    
    # Save file temporarily for parsing
    file_path = UPLOAD_DIR / f"{log_id}.xes"
    
    try:
        # Save uploaded file
        content = await file.read()
        with open(file_path, 'wb') as f:
            f.write(content)
        
        # Parse XES file
        event_log = parse_xes(str(file_path))
        
        # Validate
        issues = validate_log(event_log)
        if issues:
            # Don't fail, just log warnings
            print(f"Validation warnings for {log_id}: {issues}")
        
        if not event_log.traces:
            raise HTTPException(status_code=400, detail="No valid traces found in XES file")
        
        # Get time range
        time_range = event_log.time_range
        if time_range[0] is None:
            raise HTTPException(status_code=400, detail="Could not determine time range")
        
        # Save metadata to database
        save_event_log(
            log_id=log_id,
            filename=file.filename,
            trace_count=len(event_log.traces),
            event_count=event_log.total_events,
            unique_activities=len(event_log.all_activities),
            time_range_start=time_range[0],
            time_range_end=time_range[1],
            activities=event_log.all_activities[:20]  # Store sample
        )
        
        # Perform LLM domain analysis (async, non-blocking)
        domain_analysis = None
        try:
            domain_analysis = await analyze_domain(log_id, event_log)
        except Exception as e:
            print(f"Domain analysis failed (non-critical): {e}")
        
        response_data = {
            "log_id": log_id,
            "trace_count": len(event_log.traces),
            "event_count": event_log.total_events,
            "unique_activities": len(event_log.all_activities),
            "time_range_start": time_range[0],
            "time_range_end": time_range[1],
            "sample_activities": event_log.all_activities[:10]
        }
        
        # Add domain analysis if available
        if domain_analysis:
            response_data.update(domain_analysis)
        
        return UploadResponse(**response_data)
        
    except ValueError as e:
        # Clean up file if parsing fails
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=500, detail=f"Failed to process file: {str(e)}")


async def analyze_domain(log_id: str, event_log) -> dict:
    """
    Analyze event log domain using LLM.
    
    Returns domain insights including:
    - Domain type/category
    - Process description
    - Data quality notes
    - Activity normalization suggestions
    """
    llm = get_llm_service()
    if not llm.enabled:
        return {}
    
    # Build analysis prompt
    activities = event_log.all_activities[:15]  # Sample activities
    activity_list = "\n".join(f"  {i+1}. {act}" for i, act in enumerate(activities))
    
    prompt = f"""
Analyze this business process event log and provide insights.

Process Statistics:
- Total traces: {len(event_log.traces)}
- Total events: {event_log.total_events}
- Unique activities: {len(event_log.all_activities)}

Sample Activities (first 15):
{activity_list}

Provide a JSON response with:
1. "domain_type": One-line domain classification (e.g., "Loan Approval Process", "Order Fulfillment", "IT Incident Management")
2. "process_description": 1-2 sentence description of what this process does
3. "data_quality": Brief assessment (Good/Fair/Poor) with one-line reason
4. "critical_activities": List 2-3 most critical activities (if identifiable)
5. "normalization_suggestions": List any activities that should be normalized/merged (if applicable)

Example:
{{
  "domain_type": "Loan Approval Process",
  "process_description": "Handles loan applications from submission through approval or rejection, involving document verification and credit checks.",
  "data_quality": "Good - consistent activity names and reasonable trace counts",
  "critical_activities": ["Credit Check", "Final Approval", "Rejection"],
  "normalization_suggestions": ["Merge 'Submit_Application' and 'Application_Submitted'"]
}}

Return ONLY valid JSON, no other text.
"""
    
    try:
        response = await llm.generate(
            prompt=prompt,
            task_type='domain_analysis',
            max_tokens=500,
            temperature=0.5
        )
        
        if not response:
            return {}
        
        # Parse JSON response
        analysis = json.loads(response)
        
        # Save to database
        save_domain_context(
            log_id=log_id,
            domain_type=analysis.get('domain_type'),
            process_description=analysis.get('process_description'),
            data_quality_notes=analysis.get('data_quality'),
            critical_activities=json.dumps(analysis.get('critical_activities', [])),
            activity_suggestions=json.dumps(analysis.get('normalization_suggestions', [])),
            llm_analysis_full=json.dumps(analysis)
        )
        
        # Return formatted for API response
        return {
            "domain_analysis": {
                "domain_type": analysis.get('domain_type'),
                "description": analysis.get('process_description'),
                "data_quality": analysis.get('data_quality'),
                "critical_activities": analysis.get('critical_activities', []),
                "suggestions": analysis.get('normalization_suggestions', [])
            }
        }
        
    except json.JSONDecodeError as e:
        print(f"Failed to parse domain analysis JSON: {e}")
        return {}
    except Exception as e:
        print(f"Domain analysis error: {e}")
        return {}


@router.get("/logs/{log_id}")
async def get_log_info(log_id: str):
    """Get information about an uploaded log."""
    from app.database import get_event_log, get_domain_context
    
    log_info = get_event_log(log_id)
    if not log_info:
        raise HTTPException(status_code=404, detail="Log not found")
    
    # Add domain context if available
    domain_data = get_domain_context(log_id)
    if domain_data:
        log_info['domain_analysis'] = {
            'domain_type': domain_data.get('domain_type'),
            'description': domain_data.get('process_description'),
            'data_quality': domain_data.get('data_quality_notes'),
            'critical_activities': json.loads(domain_data.get('critical_activities', '[]')),
            'suggestions': json.loads(domain_data.get('activity_suggestions', '[]'))
        }
    
    return log_info


@router.get("/logs/{log_id}/preview")
async def get_log_preview(log_id: str, limit: int = 5):
    """Get a preview of traces from an uploaded log."""
    file_path = UPLOAD_DIR / f"{log_id}.xes"
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Log file not found")
    
    event_log = parse_xes(str(file_path))
    
    preview = []
    for trace in event_log.traces[:limit]:
        preview.append({
            "case_id": trace.case_id,
            "event_count": len(trace.events),
            "start_time": trace.start_time.isoformat() if trace.events else None,
            "end_time": trace.end_time.isoformat() if trace.events else None,
            "activities": [e.activity for e in trace.events[:10]]
        })
    
    return {"traces": preview}

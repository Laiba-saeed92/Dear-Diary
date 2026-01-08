from fastapi import APIRouter, Depends, HTTPException, status
from typing import List , Dict
from app.api.deps import get_current_active_user
from app.services.history_service import history_service
from app.models.history import HistoryEntryResponse
from app.models.history import CreateHistoryRequest

router = APIRouter()
@router.get("", response_model= Dict(str,List[HistoryEntryResponse])) #This is the return type hint.“This function returns a dictionary where:keys are stringsvalues are lists of dictionaries
async def get_history_entries( current_user= Depends(get_current_active_user) ) -> List[HistoryEntryResponse]:
    """
    Get all historical diary entries of the logged in user 
    """
    try:
        return await history_service.get_my_memories(current_user["id"])
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    
   
@router.get("/{entry_id}", response_model= HistoryEntryResponse)
async def get_history_entry(
    entry_id: str,
    current_user= Depends(get_current_active_user)):
    try:
       return  await history_service.get_single_memory(entry_id, current_user["id"])
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
    
    
    
@router.post("")
async def create_history(
    data: CreateHistoryRequest,
    current_user: dict = Depends(get_current_active_user)):
    try:
        await history_service.create_history_entry(
            user_id=current_user["id"],
            action=data.action,
            entry_id=data.entry_id
        )
        return {"message": "History entry created"}
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    
@router.put("/{entry_id}", response_model= HistoryEntryResponse)
async def edit_history_entry(
    entry_id:str,
    updated_data: HistoryEntryResponse,
    current_user= Depends(get_current_active_user)):
    try:
        await history_service.update_memory( entry_id, current_user["id"], updated_data.dict())
        return {"message": "memory edited successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
  

@router.delete("/{entry_id}")
async def delete_history_entry(
    entry_id: str,
    current_user= Depends(get_current_active_user)):
    try:
        await history_service.delete_memory(entry_id, current_user["id"])
        return {"message": "memory deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) #client sent invalid data

    

    
    
    
   
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from clipper import suggest
api=APIRouter(prefix="/api/clipper")
class Segment(BaseModel):
    start:float
    end:float
    text:str=Field(max_length=5000)
class Input(BaseModel):
    segments:list[Segment]=Field(max_length=2000)
    target:int=Field(default=30,ge=10,le=60)
    limit:int=Field(default=5,ge=1,le=10)
@api.post("/suggest")
def clips(data:Input):
    try:return {"method":"duration_and_word_density","clips":suggest([s.model_dump() for s in data.segments],data.target,data.limit)}
    except ValueError:raise HTTPException(422,"Invalid transcript") from None

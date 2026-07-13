from fastapi import APIRouter

orphan_router = APIRouter()


@orphan_router.get("/old")
def old_endpoint():
    return {"legacy": True}

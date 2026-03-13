from fastapi import APIRouter

router = APIRouter()


@router.get("/")
def ssl_route_placeholder() -> dict[str, str]:
    return {"message": "SSL integration placeholder; implementation deferred to later phases"}

from fastapi import APIRouter

router = APIRouter()


@router.get("/")
def dns_route_placeholder() -> dict[str, str]:
    return {"message": "DNS integration placeholder; implementation deferred to later phases"}

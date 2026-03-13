from fastapi import APIRouter

router = APIRouter()


@router.get("/")
def list_ssl_certificates() -> dict[str, str]:
    return {"message": "SSL certificate metadata route placeholder for Phase 2 completion"}

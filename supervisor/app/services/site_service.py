from app.models.site import Site
from app.schemas.site import SiteCreate
from app.services.crud_base import CRUDBase


class SiteService(CRUDBase[Site, SiteCreate, SiteCreate]):
    pass


site_service = SiteService(Site)

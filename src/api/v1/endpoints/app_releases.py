from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import FileResponse

from src.api.dependencies import AppReleasesServiceDependency, require_permission
from src.modules.app_releases.schemas import PACKAGE_PATTERN, AppReleaseCreate, AppReleaseRead

#: The app the shop uses. The test build has its own id and its own releases.
SHOP_APP = "gt.lavaliente.app"

router = APIRouter(prefix="/app/releases", tags=["App releases"])

PackageQuery = Annotated[str, Query(pattern=PACKAGE_PATTERN, max_length=120)]


@router.get("/latest", response_model=AppReleaseRead)
async def get_latest_release(
    service: AppReleasesServiceDependency, package: PackageQuery = SHOP_APP
) -> AppReleaseRead:
    """The version phones should be running.

    Public, like the download: a phone whose session ended, or whose version is
    too old to sign in, is precisely the one that needs the update.
    """
    return await service.latest(package)


@router.get("/latest/apk", response_class=FileResponse)
async def download_latest_release(
    service: AppReleasesServiceDependency, package: PackageQuery = SHOP_APP
) -> FileResponse:
    """The APK itself. Opened in a phone's browser, it is also the first install."""
    release, path = await service.latest_file(package)
    return FileResponse(
        path,
        media_type="application/vnd.android.package-archive",
        filename=f"LaValiente-{release.version_name}.apk",
    )


@router.post(
    "",
    response_model=AppReleaseRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission("app_releases.publish"))],
)
async def publish_release(
    service: AppReleasesServiceDependency,
    file: Annotated[UploadFile, File(description="The signed APK.")],
    package: Annotated[str, Form(pattern=PACKAGE_PATTERN, max_length=120)],
    version_code: Annotated[int, Form(ge=1, le=2_100_000_000)],
    version_name: Annotated[str, Form(pattern=r"^[0-9]+(\.[0-9]+){1,3}$", max_length=30)],
    notes: Annotated[str | None, Form(max_length=500)] = None,
) -> AppReleaseRead:
    """Publish a version. `APP/publicar.ps1` is what calls this."""
    data = AppReleaseCreate(
        package=package, version_code=version_code, version_name=version_name, notes=notes or None
    )
    return await service.publish(data, file.file)

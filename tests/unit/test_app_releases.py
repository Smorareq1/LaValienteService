"""Publishing a version of the Android app (Plan 0009)."""

import hashlib
import io
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.api.dependencies import get_current_user
from src.core import media
from src.core.exceptions import ConflictError, NotFoundError
from src.main import app
from src.modules.app_releases import service as service_module
from src.modules.app_releases.repository import AppReleasesRepository
from src.modules.app_releases.schemas import AppReleaseCreate
from src.modules.app_releases.service import AppReleasesService

SHOP = "gt.lavaliente.app"


def apk(body: str = "code") -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("AndroidManifest.xml", "manifest")
        archive.writestr("classes.dex", body)
    return buffer.getvalue()


def release(code: int, package: str = SHOP, name: str = "2.0.1") -> AppReleaseCreate:
    return AppReleaseCreate(package=package, version_code=code, version_name=name, notes="Arreglos")


@pytest.fixture
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(media, "media_root", lambda: tmp_path)
    return tmp_path / "app"


@pytest.fixture
def service(folder: Path) -> AppReleasesService:
    return AppReleasesService(AppReleasesRepository())


class TestPublishing:
    async def test_the_published_version_is_the_one_phones_are_told_about(
        self, service: AppReleasesService
    ) -> None:
        content = apk()
        await service.publish(release(201), io.BytesIO(content))

        latest, path = await service.latest_file(SHOP)
        assert (latest.version_code, latest.version_name) == (201, "2.0.1")
        assert latest.size == len(content)
        assert latest.sha256 == hashlib.sha256(content).hexdigest()
        assert path.read_bytes() == content

    async def test_nothing_published_is_not_found(self, service: AppReleasesService) -> None:
        with pytest.raises(NotFoundError):
            await service.latest(SHOP)

    @pytest.mark.parametrize("code", [201, 200])
    async def test_a_version_that_does_not_grow_is_refused(
        self, service: AppReleasesService, code: int
    ) -> None:
        first = apk("first")
        await service.publish(release(201), io.BytesIO(first))
        with pytest.raises(ConflictError):
            await service.publish(release(code), io.BytesIO(apk("second")))
        _, path = await service.latest_file(SHOP)
        assert path.read_bytes() == first

    async def test_something_that_is_not_an_app_is_refused_and_leaves_nothing(
        self, service: AppReleasesService, folder: Path
    ) -> None:
        with pytest.raises(ConflictError):
            await service.publish(release(201), io.BytesIO(b"not an apk"))
        assert list(folder.iterdir()) == []

    async def test_too_large_is_refused_and_leaves_nothing(
        self, service: AppReleasesService, folder: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        settings = service_module.get_settings().model_copy(update={"app_release_max_mb": 1})
        monkeypatch.setattr(service_module, "get_settings", lambda: settings)
        with pytest.raises(ConflictError):
            await service.publish(release(201), io.BytesIO(b"x" * (1024 * 1024 + 1)))
        assert list(folder.iterdir()) == []

    async def test_only_the_previous_apk_is_kept(
        self, service: AppReleasesService, folder: Path
    ) -> None:
        """Somebody may still be downloading the one just replaced; nobody the one before."""
        for code in (201, 202, 203):
            await service.publish(release(code), io.BytesIO(apk(str(code))))
        assert sorted(path.name for path in folder.glob("*.apk")) == [
            f"{SHOP}-202.apk",
            f"{SHOP}-203.apk",
        ]

    async def test_the_test_build_has_its_own_releases(self, service: AppReleasesService) -> None:
        await service.publish(release(201), io.BytesIO(apk()))
        await service.publish(release(900, f"{SHOP}.prueba"), io.BytesIO(apk()))
        assert (await service.latest(SHOP)).version_code == 201

    async def test_an_announcement_without_its_file_is_no_release(
        self, service: AppReleasesService
    ) -> None:
        await service.publish(release(201), io.BytesIO(apk()))
        _, path = await service.latest_file(SHOP)
        path.unlink()
        with pytest.raises(NotFoundError):
            await service.latest(SHOP)


class TestTheRoutes:
    async def test_a_phone_without_a_session_can_update(self, service: AppReleasesService) -> None:
        content = apk()
        await service.publish(release(201), io.BytesIO(content))
        client = TestClient(app)

        assert client.get("/api/v1/app/releases/latest").json()["version_code"] == 201
        download = client.get("/app")
        assert download.content == content
        assert download.headers["content-type"] == "application/vnd.android.package-archive"
        assert "LaValiente-2.0.1.apk" in download.headers["content-disposition"]

    def test_publishing_needs_a_session(self, folder: Path) -> None:
        response = TestClient(app).post(
            "/api/v1/app/releases",
            data={"package": SHOP, "version_code": "201", "version_name": "2.0.1"},
            files={"file": ("app.apk", apk())},
        )
        assert response.status_code == 401
        assert get_current_user not in app.dependency_overrides

    @pytest.mark.parametrize("package", ["../../etc/passwd", "app", "gt.lavaliente/../x"])
    def test_the_package_cannot_name_a_path(self, folder: Path, package: str) -> None:
        response = TestClient(app).get("/api/v1/app/releases/latest", params={"package": package})
        assert response.status_code == 422

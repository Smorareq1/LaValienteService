from __future__ import annotations

import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import BinaryIO

from anyio import to_thread

from src.core.config import get_settings
from src.core.exceptions import ConflictError, NotFoundError
from src.modules.app_releases.repository import AppReleasesRepository
from src.modules.app_releases.schemas import AppReleaseCreate, AppReleaseRead


class AppReleasesService:
    """The version of the Android app that phones should be running (Plan 0009)."""

    def __init__(self, repository: AppReleasesRepository) -> None:
        self.repository = repository

    async def latest(self, package: str) -> AppReleaseRead:
        release = await to_thread.run_sync(self.repository.current, package)
        if release is None:
            raise NotFoundError("No release has been published for that app.")
        return release

    async def latest_file(self, package: str) -> tuple[AppReleaseRead, Path]:
        release = await self.latest(package)
        return release, self.repository.apk(release)

    async def publish(self, data: AppReleaseCreate, source: BinaryIO) -> AppReleaseRead:
        return await to_thread.run_sync(self._publish, data, source)

    def _publish(self, data: AppReleaseCreate, source: BinaryIO) -> AppReleaseRead:
        current = self.repository.current(data.package)
        # Android refuses to install an older version over a newer one, so a
        # number that does not grow is an update no phone could ever take.
        if current is not None and data.version_code <= current.version_code:
            raise ConflictError(
                f"Version {data.version_code} is not newer than the published "
                f"{current.version_code}."
            )

        limit = get_settings().app_release_max_mb * 1024 * 1024
        received, size, digest = self.repository.receive(source, limit)
        try:
            if size > limit:
                raise ConflictError(
                    f"The APK is larger than the {limit // (1024 * 1024)} MB limit."
                )
            if not _looks_like_an_apk(received):
                raise ConflictError("That file is not an Android app.")
            release = AppReleaseRead(
                **data.model_dump(), size=size, sha256=digest, published_at=datetime.now(UTC)
            )
            self.repository.publish(received, release)
        finally:
            received.unlink(missing_ok=True)
        return release


def _looks_like_an_apk(path: Path) -> bool:
    """A zip with a manifest inside. Whether it is *ours* is not decided here.

    That is the signature's job and the phone already does it: Android installs an
    update only when it carries the key of the app it replaces, so an APK slipped
    in by somebody else is refused on every phone.
    """
    if not zipfile.is_zipfile(path):
        return False
    with zipfile.ZipFile(path) as archive:
        return "AndroidManifest.xml" in archive.namelist()

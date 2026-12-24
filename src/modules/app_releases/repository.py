"""Where the published APKs live: files, and no table.

There is one current release per application and nobody ever queries the older
ones. A JSON file next to the APK says it all, and it travels with it: restoring
the database without the volume cannot leave a row announcing an APK that is not
there, which is a phone offering an update that always fails.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import BinaryIO

from src.core import media
from src.modules.app_releases.schemas import AppReleaseRead

FOLDER = "app"
CHUNK = 1024 * 1024


class AppReleasesRepository:
    """Blocking on purpose; the service keeps it off the event loop."""

    def current(self, package: str) -> AppReleaseRead | None:
        card = self._card(package)
        if not card.is_file():
            return None
        release = AppReleaseRead.model_validate_json(card.read_text(encoding="utf-8"))
        return release if self.apk(release).is_file() else None

    def apk(self, release: AppReleaseRead) -> Path:
        return media.resolve(f"{FOLDER}/{release.package}-{release.version_code}.apk")

    def receive(self, source: BinaryIO, limit: int) -> tuple[Path, int, str]:
        """Copy an upload next to its final place. Returns the file, its size and digest.

        Stops one chunk past `limit`: the size is what tells the caller to refuse
        it, and there is no reason to write the rest.
        """
        folder = media.resolve(FOLDER)
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"upload-{os.urandom(8).hex()}.part"
        digest = hashlib.sha256()
        size = 0
        with target.open("wb") as out:
            while size <= limit and (chunk := source.read(CHUNK)):
                size += len(chunk)
                digest.update(chunk)
                out.write(chunk)
        return target, size, digest.hexdigest()

    def publish(self, received: Path, release: AppReleaseRead) -> None:
        """Put the APK in place and only then announce it.

        Both steps are renames, so a phone asking in between sees the previous
        release complete or the new one complete, never half of each. The one
        being replaced stays: somebody may be in the middle of downloading it.
        """
        previous = self.current(release.package)
        os.replace(received, self.apk(release))
        card = self._card(release.package)
        draft = card.with_suffix(".json.part")
        draft.write_text(release.model_dump_json(), encoding="utf-8")
        os.replace(draft, card)

        keep = {self.apk(release)} | ({self.apk(previous)} if previous else set())
        for old in card.parent.glob(f"{release.package}-*.apk"):
            if old not in keep:
                old.unlink(missing_ok=True)

    def _card(self, package: str) -> Path:
        return media.resolve(f"{FOLDER}/{package}.json")

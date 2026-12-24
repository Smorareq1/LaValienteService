from datetime import datetime

from pydantic import BaseModel, Field

#: An Android application id. It ends up in a file name, so the pattern is also
#: what keeps a request from choosing where on the disk it is written.
PACKAGE_PATTERN = r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$"


class AppReleaseCreate(BaseModel):
    """What the publishing script says about the APK it is uploading."""

    package: str = Field(pattern=PACKAGE_PATTERN, max_length=120)
    version_code: int = Field(ge=1, le=2_100_000_000)
    version_name: str = Field(pattern=r"^[0-9]+(\.[0-9]+){1,3}$", max_length=30)
    notes: str | None = Field(default=None, max_length=500)


class AppReleaseRead(AppReleaseCreate):
    size: int
    #: Of the whole file. The phone compares it before handing the APK to the
    #: installer: a download cut short looks exactly like a corrupt app.
    sha256: str
    published_at: datetime

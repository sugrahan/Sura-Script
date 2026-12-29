"""
SuraScript Version Registry & Configuration.
Lead Architect & Creator: Supra
"""

CURRENT_VERSION = "2027.01"
CURRENT_RELEASE_NAME = "Genesis Edition"
BUILD_NUMBER = "2027.01.100"
AUTHOR = "Supra"
COPYRIGHT = "(C) 2027 Supra. Tüm Hakları Saklıdır."

AVAILABLE_VERSIONS = [
    {
        "version": "2027.01",
        "name": "Genesis Edition (LTS)",
        "channel": "Kararlı / Release",
        "release_date": "2027-01",
        "status": "Aktif & Kararlı Sürüm",
        "description": "SuraGL 3D Deferred PBR, 2D Retro ANSI/Piksel Hibrit, Shadow Memory DRM, Blender .blend Yerel Stüdyo ve Deterministik BugEngine 2.0 desteği.",
        "author": "Supra"
    }
]

def get_current_version() -> str:
    """Returns the current active SuraScript version string."""
    return CURRENT_VERSION

def get_version_info(ver_str: str = CURRENT_VERSION) -> dict:
    """Returns detailed metadata dictionary for a specific version."""
    for v in AVAILABLE_VERSIONS:
        if v["version"] == ver_str:
            return v
    return AVAILABLE_VERSIONS[0]

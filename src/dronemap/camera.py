"""Camera profiles and ground-sampling-distance (GSD) maths."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CameraProfile:
    """Optical/sensor description of a camera mode.

    ``sensor_width_mm`` is the long side of the image area. The height is derived from
    the pixel aspect ratio so that pixels stay square.
    """

    name: str
    image_width_px: int
    image_height_px: int
    focal_length_mm: float
    sensor_width_mm: float
    intervals_s: tuple[float, ...]
    note: str = ""

    @property
    def megapixels(self) -> float:
        return self.image_width_px * self.image_height_px / 1e6

    @property
    def pixel_pitch_m(self) -> float:
        return self.sensor_width_mm * 1e-3 / self.image_width_px

    @property
    def sensor_height_mm(self) -> float:
        return self.pixel_pitch_m * self.image_height_px * 1e3

    @property
    def min_interval_s(self) -> float:
        return min(self.intervals_s)

    def gsd_m(self, agl_m: float) -> float:
        """Ground sampling distance (metres per pixel) at a height above ground."""
        return self.pixel_pitch_m * agl_m / (self.focal_length_mm * 1e-3)

    def agl_for_gsd(self, gsd_m: float) -> float:
        return gsd_m * (self.focal_length_mm * 1e-3) / self.pixel_pitch_m

    def footprint_m(self, agl_m: float) -> tuple[float, float]:
        """Ground footprint ``(long side, short side)`` of one image in metres."""
        return (
            agl_m * self.sensor_width_mm / self.focal_length_mm,
            agl_m * self.sensor_height_mm / self.focal_length_mm,
        )


# Geometry values (8.67 mm focal length, 13.09 mm image width) are third-party measurements
# (Altamira Drones, Oct 2026) that reproduce the published 8192x6144 pixel size. Interval lists
# are from the DJI Mini 5 Pro spec sheet. Always compare with the EXIF of your own images:
# `dronemap check-images` warns when the EXIF focal length deviates from the profile.
_MINI5_OPTICS = {"focal_length_mm": 8.67, "sensor_width_mm": 13.09}

PROFILES: dict[str, CameraProfile] = {
    "mini5pro-50mp": CameraProfile(
        name="mini5pro-50mp",
        image_width_px=8192,
        image_height_px=6144,
        intervals_s=(5, 7, 10, 15, 20, 30, 60),
        note="DJI Mini 5 Pro, 50 MP stills (timed shooting interval >= 5 s)",
        **_MINI5_OPTICS,
    ),
    "mini5pro-12mp": CameraProfile(
        name="mini5pro-12mp",
        image_width_px=4096,
        image_height_px=3072,
        intervals_s=(2, 3, 5, 7, 10, 15, 20, 30, 60),
        note="DJI Mini 5 Pro, 12 MP stills (2x coarser GSD, timed interval >= 2 s)",
        **_MINI5_OPTICS,
    ),
}


def get_profile(name: str) -> CameraProfile:
    try:
        return PROFILES[name]
    except KeyError:
        raise ValueError(f"Unknown camera profile {name!r}. Available: {', '.join(PROFILES)}") from None

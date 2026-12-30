import dataclasses

import pytest

from dronemap import classify, synthetic
from dronemap.camera import get_profile
from dronemap.schema import load_scheme


@pytest.fixture(scope="session")
def scheme():
    return load_scheme()


@pytest.fixture(scope="session")
def tiny_camera():
    """Real Mini 5 Pro optics with 80x60 px images, so that fake photos are small and fast."""
    return dataclasses.replace(get_profile("mini5pro-50mp"), name="tiny", image_width_px=80, image_height_px=60)


@pytest.fixture(scope="session")
def scene(tmp_path_factory):
    out = tmp_path_factory.mktemp("scene")
    return synthetic.make_scene(out, size_m=(120, 90), seed=7, n_regions=40)


@pytest.fixture(scope="session")
def classified(scene, scheme, tmp_path_factory):
    out = tmp_path_factory.mktemp("classified")
    summary = classify.run(scene["ortho"], scene["training"], out, dsm=scene["dsm"], dtm=scene["dtm"], scheme=scheme, log=lambda *_: None)
    return out, summary

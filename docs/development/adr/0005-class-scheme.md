# 0005 Small class scheme and minimum mapping unit

Status: accepted
Date: 2026-12-30

## Context

* Users want LULC for environmental studies and species-habitat characterisation, but the sensor is an RGB camera.
* Accuracy falls and review effort rises with every class that cannot be separated visually.
* Reporting systems use CORINE (land cover) and EUNIS (habitats); full compliance needs field knowledge.

## Decision

* The default scheme has **9 classes plus 99 "unknown"**: tree canopy, shrub and scrub, grassland and herbaceous
  vegetation, cropland, wetland vegetation, open water, bare ground, buildings and structures, sealed and paved surfaces.
  Each class has an id, a stable text key, a colour, indicative **CORINE** and **EUNIS level-1** codes, and an interpreter hint.
* The scheme is a **YAML file**; users replace it with `--classes`. Class ids must stay stable between surveys.
* Class 99 is a placeholder that cannot be trained and may not remain in a final product (unless `--allow-unknown`).
* **Minimum mapping unit 25 m²** (a 5 × 5 m square; 62 500 pixels at 2 cm) for the automatic product, enforced on request by `finalize`. Users may change it, but should decide **before** the first run and state it in the metadata.
* CORINE and EUNIS codes are **indicative** and are not a conversion rule.

## Consequences

* Habitat types (EUNIS 2-3, Natura 2000) are a second step by a botanist, using this product to stratify the survey.
* Splitting a class later is possible by editing `class_final`, but the split must be **validated** with a new sample.
* Water bodies and shadows remain the main weak spots in RGB-only imagery; the cookbook says so.

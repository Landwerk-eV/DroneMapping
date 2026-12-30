# A1 Brief and class scheme

**Goal**: agree *before the trip* what the map must answer, so that flight height, season and
classes follow from the question and not the other way round.

## Steps

1. **Write the question** in one sentence. Examples:
    * "Which parts of the reserve are open grassland, scrub or reed, and how large are the patches?" (habitat structure)
    * "How much of the buffer zone is sealed or bare?" (land cover)
2. **Draw the area of interest (AOI)** as a polygon in QGIS, save as GeoJSON or GeoPackage in a *projected CRS* (e.g. EPSG:25832 / 25833 in Germany). It is the area you want mapped, not the area you want to fly.
3. **Choose the classes** from the [9-class default scheme](../../reference/class-scheme.md). Remove classes that do not occur and *do not* add classes that RGB cannot separate (see below).
4. **Set the minimum mapping unit (MMU)**: the smallest polygon you will report. Default **25 m2**. Smaller MMU = more review work.
5. **Decide the accuracy you need** and how it will be reported (always area-weighted, [C7](../office/07-validation.md)). Typical request: *overall accuracy ≥ 85 %, no class below 70 % user's accuracy*. This is a target, not a promise.
6. **List the reference information** you will collect in the field ([B5](../field/05-reference-data.md)) for the classes that are hard to see (wetland vegetation vs grassland, shrub vs tall grass).
7. **Fill in the brief** (template below) and file it with the project.

## What RGB at 2-3 cm can and cannot separate

| Reliable | Often confused | Not possible without more data |
|---|---|---|
| Water, buildings, paved, bare ground, tree canopy | Shrub vs tall grass vs young trees; wetland vegetation vs grassland; cropland vs grassland (depends on season) | Species, phenology, plant health, conifer vs broadleaf (RGB only), moisture |

!!! tip "Extend the scheme in a second step"
    Keep the first product small (it is cheap to review). Subdivide classes *afterwards*, e.g.
    split "Grassland" into mown/unmown or "Tree canopy" into conifer/broadleaf using field
    knowledge, by editing `class_final` on the polygons of interest.

## Brief template

```text
Project / site name:
Contact, client:
Question the map answers:
AOI file (projected CRS):                      Area (ha):
Classes needed (ids from class scheme):
Minimum mapping unit (m2):                      Target accuracy:
Survey window (season / dates / constraints):
Existing data (LiDAR DTM, aerial photos, habitat maps, species records):
Field reference data planned (what, how many, who):
Deliverables (formats, CRS, deadline):
Data licence / sharing rules:
```

A copy is in [Forms and CSV files](../../templates/forms.md).

!!! note "Coordinate system"
    Use a projected CRS in metres (ETRS89 / UTM, EPSG:25832 or 25833 in Germany; WGS 84 / UTM
    otherwise). The classifier refuses geographic (degree) CRS. ODM works in UTM by default.

# Louisville real-world instance (`Louisville-n23.vrp`)

A real-world CVRP instance modelled on **Dare to Care Food Bank** last-mile
deliveries in Jefferson County, Kentucky.

## Locations (real)

The depot and all 22 customer sites are **real** food-distribution locations
in Jefferson County, KY. Addresses were curated from public directories:

- Dare to Care Food Bank partner listings (daretocare.org)
- Association of Community Ministries directory (louisvilleministries.org)
- Metro United Way community food resources (metrounitedway.org)
- Louisville Metro government / LOJIC open-data community-ministry listings
- Catholic Charities of Louisville food-pantry directory (Nov 2025)

Coordinates were obtained with the **Nominatim** geocoder (OpenStreetMap),
cached in `geocode_cache.json`. Distances are **road-network driving
distances in metres** from the **OSRM** public demo server
(`/table/v1/driving/`), cached in `osrm_matrix.json`.

The raw OSRM matrix is slightly asymmetric (one-way streets). The stored
matrix is the **mean of both directions**, rounded to integer metres, because
the Clarke-Wright savings algorithm and our solvers assume symmetry.

## Demands and capacity (assumed - documented as such)

Real per-site weekly demand data is **not published**, so we use realistic
assumed values:

- `assumed_households` = households served per week by each pantry
  (judgement-based, 30-75 households, see `sites.csv`);
- `assumed_demand_lb` = households x **30 lb** (one standard emergency food
  box per household);
- vehicle capacity = **4,000 lb** usable payload per route (assumed
  medium-duty box-truck route).

Total demand = 33,300 lb → at least 9 routes required.

## Files

| file | contents |
|---|---|
| `Louisville-n23.vrp` | VRPLIB-format instance (EXPLICIT LOWER_ROW road matrix, lat/lon coords, demands, depot) |
| `sites.csv` | node id, name, address, lat/lon, assumed households, assumed demand |
| `geocode_cache.json` | raw Nominatim/Photon responses (reproducibility) |
| `osrm_matrix.json` | raw symmetrised OSRM distance matrix (metres) |
| `../.. /scripts/build_louisville.py` | regenerates everything above |

## Reproducing

```bash
python scripts/build_louisville.py   # needs network only if caches are deleted
```

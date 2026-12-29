# Lucidota GIS

Rust geospatial workspace containing core coordinate, geometry and map export libraries alongside additional GIS components and organelle adapters. This repository is source code for development, not a verified live service or a complete deployment.

## Build and test

The organelle adapter depends on the public Lucidota host and manifest crates in a sibling checkout. Use the pinned dependency revision, not a moving branch.

```sh
git clone https://github.com/mfspxz/lucidota-gis.git gis
git clone https://github.com/mfspxz/lucidota-organelles.git organelles
git -C organelles checkout b5a0f4b149e58ec8c37aca15995075768b0c9356
cd gis
rustup toolchain install 1.101.0 --profile minimal
cargo +1.101.0 check --workspace --all-targets --locked
cargo +1.101.0 test --locked -p geo_core -p map_export
```

The locked workspace check and 30 core tests in these two packages were exercised locally with the pinned public dependency. Live services, external data, deployment and other test suites are not covered by this result.

## Orientation

- `crates/geo_core`: common spatial data types, coordinates, GeoJSON, raster and tile utilities
- `crates/map_export`: map export library
- `crates/gis-organelles`: organelle integration
- Other workspace members are listed by the root [Cargo.toml](Cargo.toml).

See [LICENSE](LICENSE) for the existing licensing terms.

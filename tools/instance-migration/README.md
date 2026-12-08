# Horizon instance migration for OneShot 1.6.4

The Windows helper migrates existing instance settings before the official Horizon 0.2.108 CLI installs a mod. The catalogue, signature checks and mod installation continue to use Horizon's signed executable.

The base is [launcher@0.2.108](https://gitlab.com/horizon-rust/horizon/-/tree/7954f21558d9b9a0b782af03c28726cc96d43bad). The patch applies the manifest check in [Horizon commit ee8218e4](https://gitlab.com/horizon-rust/horizon/-/commit/ee8218e44a0c36a69e05e64bff3af90cbf6b1d77) to that version. Existing unreadable or malformed manifests still report errors.

The workflow packages the executable, instructions, patch and license texts into instance-migration.zip. Place that archive in the PC launcher's assets folder before running build.cmd. To package an existing build, run python tools/instance-migration/package.py EXE UPSTREAM_CHECKOUT OUTPUT_ZIP.

To reproduce the helper with a Windows x64 MSVC Rust toolchain, check out the base, apply `pack-folders.patch`, copy `main.rs` to `launcher/src/bin/oneshot-instance-migration.rs` and run `cargo build --manifest-path launcher/Cargo.toml --release --locked --bin oneshot-instance-migration` with `RUSTFLAGS=-C target-feature=+crt-static`. The helper inherits the Horizon launcher's LGPL-3.0-or-later license.

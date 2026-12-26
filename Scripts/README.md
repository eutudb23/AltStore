# Bundle dependency validation

On macOS with Xcode command-line tools:

```sh
python3 Scripts/validate_bundle_dependencies.py /path/to/AltStore.app
```

Run against a fresh extraction of the final IPA before distribution. The validator checks every Mach-O image for missing non-system dynamic dependencies and required architectures, including app extensions. A missing dependency exits with status 1. Apple system libraries and modern OS-provided Swift runtime dylibs are excluded.

This does not validate signing, entitlements, OS API availability, or successful launch on a physical device. AltStore must explicitly embed the processed OpenSSL framework produced by SwiftPM because its dependency comes through AltStoreCore; declaring the package dependency alone did not include it in the iPhone app.

# App-group migration regression check

```sh
python3 Scripts/test_app_group_migration.py
```

This extracts the production migration method and compiles it with local preferences/container fixtures. It uses real temporary files and Foundation file coordination. Five checks cover absent shared containers, absent group metadata, already-completed migration, identical Apps paths, and distinct Apps paths. It does not modify a device or production defaults. `--baseline` uses upstream/classic before PR #1783 and is expected to fail the database-preservation check, reproducing the defect in disposable files.

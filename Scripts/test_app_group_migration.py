#!/usr/bin/env python3
"""Run the production migration method against temporary, local file fixtures."""
from pathlib import Path
import argparse
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--baseline', action='store_true', help='Exercise upstream/classic before PR1783 (expected to fail).')
args = parser.parse_args()
relative = 'AltStoreCore/Model/DatabaseManager.swift'
source = (subprocess.check_output(['git', 'show', 'upstream/classic:' + relative], cwd=root, text=True)
          if args.baseline else (root / relative).read_text())
start = source.index('    func migrateDatabaseToAppGroupIfNeeded(')
end = source.index('    func receivedWillMigrateDatabaseNotification()', start)
method = source[start:end].replace('UserDefaults.shared', 'Preferences.shared')
swift = r'''
import Foundation
import CoreData

struct Fixture {
    static var shared: URL?
    static var hasGroupMetadata = true
    static var legacyDatabase: URL!
    static var currentDatabase: URL!
    static var legacyApps: URL!
    static var currentApps: URL!
}
final class Preferences {
    static let shared = Preferences()
    var requiresAppGroupMigration = true
}
extension Bundle {
    var altstoreAppGroup: String? { Fixture.hasGroupMetadata ? "group.fixture" : nil }
}
extension FileManager {
    var altstoreSharedDirectory: URL? { Fixture.shared }
}
enum PersistentContainer {
    static func legacyDirectoryURL() -> URL { Fixture.legacyDatabase }
    static func defaultDirectoryURL() -> URL { Fixture.currentDatabase }
}
enum InstalledApp {
    static var legacyAppsDirectoryURL: URL { Fixture.legacyApps }
    static var appsDirectoryURL: URL { Fixture.currentApps }
}
final class DatabaseManager {
    let coordinator = NSFileCoordinator()
    let coordinatorQueue = OperationQueue()
    let persistentContainer: NSPersistentContainer = {
        let model = NSManagedObjectModel()
        let entity = NSEntityDescription()
        entity.name = "FixtureRow"
        entity.managedObjectClassName = "NSManagedObject"
        model.entities = [entity]
        return NSPersistentContainer(name: "MigrationFixture", managedObjectModel: model)
    }()
'''
swift += method + '\n}\n'
swift += r'''
func check(_ value: Bool, _ message: String) throws {
    if !value { throw NSError(domain: "MigrationFixture", code: 1, userInfo: [NSLocalizedDescriptionKey: message]) }
}
func run(_ label: String, hasContainer: Bool, metadata: Bool = true, requiresMigration: Bool = true, distinctApps: Bool = false) throws {
    let fm = FileManager.default
    let directory = fm.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    defer { try? fm.removeItem(at: directory) }
    Fixture.shared = hasContainer ? directory.appendingPathComponent("Shared") : nil
    Fixture.hasGroupMetadata = metadata
    Preferences.shared.requiresAppGroupMigration = requiresMigration
    Fixture.legacyDatabase = directory.appendingPathComponent("LegacyDatabase")
    Fixture.currentDatabase = hasContainer ? directory.appendingPathComponent("SharedDatabase") : Fixture.legacyDatabase
    Fixture.legacyApps = directory.appendingPathComponent("LegacyApps")
    Fixture.currentApps = distinctApps ? directory.appendingPathComponent("SharedApps") : Fixture.legacyApps
    for path in [Fixture.legacyDatabase!, Fixture.currentDatabase!, Fixture.legacyApps!, Fixture.currentApps!] {
        try fm.createDirectory(at: path, withIntermediateDirectories: true)
    }
    let cachedApp = Fixture.legacyApps.appendingPathComponent("cached-app.bin")
    let original = Data("preserve-existing-content".utf8)
    try original.write(to: cachedApp)
    let database = Fixture.legacyDatabase.appendingPathComponent("AltStore.sqlite")
    let shouldSkip = !hasContainer || !metadata || !requiresMigration
    if shouldSkip { try original.write(to: database) }
    let manager = DatabaseManager()
    let completed = DispatchSemaphore(value: 0)
    var result: Result<Void, Error>?
    manager.migrateDatabaseToAppGroupIfNeeded { result = $0; completed.signal() }
    try check(completed.wait(timeout: .now() + 10) == .success, "migration did not complete")
    if shouldSkip {
        // Check real file preservation before interpreting the migration result.
        try check((try? Data(contentsOf: database)) == original, "existing database was changed or removed")
        try check((try? Data(contentsOf: cachedApp)) == original, "existing app cache was changed or removed")
        try check(Preferences.shared.requiresAppGroupMigration == requiresMigration, "skipped migration changed its retry flag")
    } else {
        let destination = Fixture.currentApps.appendingPathComponent("cached-app.bin")
        try check((try? Data(contentsOf: destination)) == original, "app cache not preserved at destination")
        try check(!Preferences.shared.requiresAppGroupMigration, "successful migration did not clear its flag")
        if distinctApps { try check(!fm.fileExists(atPath: Fixture.legacyApps.path), "legacy app cache was not moved") }
    }
    guard let result else { throw NSError(domain: "MigrationFixture", code: 2) }
    try result.get()
    print("PASS: \(label)")
}
do {
    try run("missing shared container preserves existing database and cached apps", hasContainer: false)
    try run("missing group metadata skips migration", hasContainer: true, metadata: false)
    try run("completed migration remains untouched", hasContainer: true, requiresMigration: false)
    try run("equal Apps paths preserve existing files", hasContainer: true)
    try run("distinct Apps paths still migrate normally", hasContainer: true, distinctApps: true)
} catch {
    print("FAIL: \(error.localizedDescription)")
    exit(1)
}
'''
with tempfile.TemporaryDirectory(prefix='altstore-migration-test-') as name:
    directory = Path(name)
    swift_file = directory / 'MigrationTests.swift'
    executable = directory / 'migration-tests'
    swift_file.write_text(swift)
    subprocess.run(['xcrun', 'swiftc', '-swift-version', '5', str(swift_file), '-o', str(executable)], check=True)
    raise SystemExit(subprocess.run([str(executable)]).returncode)

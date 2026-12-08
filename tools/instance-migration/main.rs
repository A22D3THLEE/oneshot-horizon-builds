// Use the official migration, including its lock and version-pin rules.
fn main() {
    if let Err(message) = horizon_launcher::instances::absorb_held_selection() {
        eprintln!("{message}");
        std::process::exit(1);
    }
}

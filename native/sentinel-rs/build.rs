use std::fs;
use std::path::{Path, PathBuf};
use sha1::{Digest, Sha1};

fn digest(bytes: &[u8]) -> String {
    format!("sha1:{:x}", Sha1::digest(bytes))
}

fn collect(path: &Path, out: &mut Vec<PathBuf>) {
    let mut entries: Vec<_> = fs::read_dir(path).unwrap().map(|item| item.unwrap().path()).collect();
    entries.sort();
    for entry in entries {
        if entry.is_dir() {
            collect(&entry, out);
        } else if matches!(entry.extension().and_then(|v| v.to_str()), Some("rs" | "json")) {
            out.push(entry);
        }
    }
}

fn main() {
    let mut files = vec![PathBuf::from("build.rs"), PathBuf::from("Cargo.toml"), PathBuf::from("Cargo.lock")];
    collect(Path::new("src"), &mut files);
    files.sort();
    let mut combined = Vec::new();
    let mut records = Vec::new();
    for path in files {
        println!("cargo:rerun-if-changed={}", path.display());
        let name = path.to_string_lossy().replace('\\', "/");
        let bytes = fs::read(&path).unwrap();
        combined.extend_from_slice(name.as_bytes());
        combined.push(0);
        combined.extend_from_slice(&(bytes.len() as u64).to_le_bytes());
        combined.extend_from_slice(&bytes);
        records.push(format!("{name}={}", digest(&bytes)));
    }
    let manifest = format!("{}\n{}", digest(&combined), records.join("\n"));
    let destination = PathBuf::from(std::env::var_os("OUT_DIR").unwrap()).join("device-build.txt");
    fs::write(destination, manifest).unwrap();
}

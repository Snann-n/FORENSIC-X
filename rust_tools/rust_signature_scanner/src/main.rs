use clap::Parser;
use std::fs;
use std::path::PathBuf;

/// A high-performance file signature scanner written in Rust.
#[derive(Parser, Debug)]
#[command(author, version, about, long_about = None)]
struct Args {
    /// Path to the file to scan
    #[arg(short, long)]
    file: PathBuf,

    /// Hexadecimal signature to search for (e.g., ffd8ffe0)
    #[arg(short, long)]
    signature: String,
}

fn main() {
    let args = Args::parse();

    // --- 1. Read File ---
    let file_content = match fs::read(&args.file) {
        Ok(content) => content,
        Err(e) => {
            eprintln!("[RUST ERROR] Failed to read file '{}': {}", args.file.display(), e);
            std::process::exit(1);
        }
    };

    // --- 2. Decode Hex Signature ---
    let signature_bytes = match hex::decode(&args.signature.replace(" ", "")) {
        Ok(bytes) => bytes,
        Err(e) => {
            eprintln!("[RUST ERROR] Invalid hexadecimal signature '{}': {}", args.signature, e);
            std::process::exit(1);
        }
    };

    if signature_bytes.is_empty() {
        eprintln!("[RUST ERROR] Signature cannot be empty.");
        std::process::exit(1);
    }

    // --- 3. Search for Signature ---
    let mut found_offsets = Vec::new();
    for (i, window) in file_content.windows(signature_bytes.len()).enumerate() {
        if window == &signature_bytes[..] {
            found_offsets.push(i);
        }
    }

    // --- 4. Output Results ---
    if found_offsets.is_empty() {
        println!("[RUST INFO] Signature not found in file: {}", args.file.display());
    } else {
        println!("[RUST INFO] Found {} occurrence(s) of signature '{}' in file: {}:", found_offsets.len(), args.signature, args.file.display());
        for offset in found_offsets {
            println!("  - Found at byte offset: {}", offset);
        }
    }
}
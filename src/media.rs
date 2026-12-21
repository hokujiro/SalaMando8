// Los archivos binarios nunca se guardan en la instantánea del navegador ni en los prompts.
use std::fs::{self, File, OpenOptions};
use std::io;
use std::os::unix::fs::{DirBuilderExt, OpenOptionsExt};
use std::path::Path;
use tiny_http::{Header, Request, Response};

const MAX_UPLOAD: u64 = 256 * 1024 * 1024;

pub fn valid_id(id: &str) -> bool {
    id.len() == 36
        && id.bytes().enumerate().all(|(i, b)| {
            if matches!(i, 8 | 13 | 18 | 23) {
                b == b'-'
            } else {
                b.is_ascii_hexdigit() && !b.is_ascii_uppercase()
            }
        })
}
fn kind(name: &str) -> Option<&'static str> {
    if let Some(n) = name
        .strip_prefix("ref-")
        .and_then(|v| v.strip_suffix(".jpg"))
    {
        if !n.is_empty() && n.bytes().all(|c| c.is_ascii_digit()) {
            return Some("image/jpeg");
        }
    }
    if let Some(stem) = name.strip_prefix("bpy-s") {
        if let Some((id, extension)) = stem.rsplit_once('.') {
            let parts: Vec<_> = id.split('-').collect();
            if parts.iter().all(|n| !n.is_empty() && n.len() <= 2 && n.bytes().all(|c| c.is_ascii_digit())) {
                return match (parts.len(), extension) {
                    (2, "py" | "blend") => Some("application/octet-stream"),
                    (3, "jpg") => Some("image/jpeg"),
                    _ => None,
                };
            }
        }
    }
    match name {
        "muestra.jpg" | "revision.jpg" => Some("image/jpeg"),
        "piloto.mp4" | "final.mp4" => Some("video/mp4"),
        "metodos.json" | "montaje.json" | "plan.json" | "informes.json" => Some("application/json"),
        "escenas.blend" => Some("application/octet-stream"),
        _ => None,
    }
}
pub fn upload(req: &mut Request, base: &Path, id: &str) -> io::Result<u16> {
    let (id, part) = match id.split_once('/') {
        Some((k, file)) if valid_id(file) => (k, Some(file)),
        Some(_) => return Ok(400),
        None => (id, None),
    };
    if !valid_id(id) {
        return Ok(400);
    }
    let size = req.body_length().unwrap_or(0) as u64;
    if size == 0 || size > MAX_UPLOAD {
        return Ok(413);
    }
    let dir = base.join(id);
    fs::DirBuilder::new()
        .recursive(true)
        .mode(0o700)
        .create(base)?;
    if let Err(e) = fs::DirBuilder::new().mode(0o700).create(&dir) {
        if e.kind() != io::ErrorKind::AlreadyExists {
            return Err(e);
        }
        if part.is_none() || !dir.symlink_metadata()?.is_dir() || dir.join("estado.json").exists() {
            return Ok(409);
        }
    }
    let dest = dir.join(part.unwrap_or("entrada.video"));
    if dest.exists() {
        return Ok(409);
    }
    let path = dest.with_extension("tmp");
    let mut file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(&path)?;
    match io::copy(req.as_reader(), &mut file) {
        Ok(n) if n == size => {
            file.sync_all()?;
            fs::rename(path, dest)?;
            Ok(201)
        }
        _ => {
            let _ = fs::remove_file(path);
            Ok(400)
        }
    }
}
pub fn serve(req: Request, base: &Path, resource: &str) {
    if let Some((id, name)) = resource.split_once('/') {
        if let (true, Some(mime)) = (valid_id(id), kind(name)) {
            let path = base.join(id).join(name);
            if path
                .symlink_metadata()
                .map(|m| m.is_file())
                .unwrap_or(false)
            {
                if let Ok(file) = File::open(path) {
                    let mut r = Response::from_file(file);
                    for (k, v) in [
                        ("Content-Type", mime),
                        ("Cache-Control", "no-store"),
                        ("X-Content-Type-Options", "nosniff"),
                    ] {
                        r.add_header(Header::from_bytes(k, v).unwrap());
                    }
                    let _ = req.respond(r);
                    return;
                }
            }
        }
    }
    let _ = req.respond(Response::empty(404));
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn only_exports() {
        assert!(valid_id("01010101-1010-1010-1010-010101010101"));
        assert!(!valid_id("../../../../../etc/passwd"));
        assert!(kind("../final.mp4").is_none() && kind("entrada.video").is_none());
        assert_eq!(kind("final.mp4"), Some("video/mp4"));
    }
}

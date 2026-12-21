use crate::state::Store;
use serde_json::{json, Value};
use std::io::{self, BufRead, BufReader, Read, Write};
use std::os::unix::net::UnixStream;
use std::sync::{Arc, Mutex};
use std::time::Duration;
use tiny_http::{Header, Request, Response, Server};

pub struct App {
    pub media: std::path::PathBuf,
    pub origin: String,
    pub token: String,
    pub socket: String,
    pub provider: String,
    pub store: Mutex<Store>,
}

macro_rules! assets{
 ($($file:literal),*)=>{fn static_file(url:&str)->Option<&'static str>{
 match url{$(concat!("/",$file)=>Some(include_str!(concat!("../",$file)))),*,_=>None}
 }}
}
assets!(
    "produccion.js",
    "iniciativas.js",
    "seguimiento.js",
    "produccion.css",
    "panel.js",
    "panel.css",
    "encargos.js",
    "carpeta.js",
    "carpeta.css",
    "organigrama.js",
    "organigrama.css",
    "plantillas.js",
    "procesos.js",
    "procesos.css",
    "memoria.js",
    "memoria.css",
    "consumo.js",
    "consumo.css",
    "personajes.js",
    "estudio.css",
    "archivo.js"
);

fn header<'a>(r: &'a Request, name: &'static str) -> Option<&'a str> {
    let mut headers = r.headers().iter().filter(|h| h.field.equiv(name));
    let value = headers.next()?.value.as_str();
    headers.next().is_none().then_some(value)
}
fn send(req: Request, status: u16, body: String, mime: &str) {
    let mut response = Response::from_string(body).with_status_code(status);
    for (key, value) in [
        ("Content-Type", mime),
        ("Cache-Control", "no-store"),
        ("X-Frame-Options", "DENY"),
        ("X-Content-Type-Options", "nosniff"),
        ("Referrer-Policy", "no-referrer"),
    ] {
        response.add_header(Header::from_bytes(key, value).unwrap());
    }
    let _ = req.respond(response);
}
fn reply(req: Request, status: u16, data: Value) {
    send(
        req,
        status,
        data.to_string(),
        "application/json; charset=utf-8",
    );
}
fn reject(req: Request, status: u16) {
    reply(req, status, json!({}))
}
fn route(method: &str, path: &str) -> bool {
    match method {
        "GET" => {
            matches!(path, "/connections" | "/state")
                || path.starts_with("/runs/")
                || path.starts_with("/spend/alerts?projects=")
        }
        "POST" => matches!(
            path,
            "/studio"
                | "/pinterest"
                | "/ask"
                | "/runs"
                | "/stop"
                | "/pause"
                | "/resume"
                | "/loop"
                | "/login"
                | "/workspace"
                | "/folder"
                | "/changes"
                | "/apply"
                | "/memory"
                | "/spend"
        ),
        "PUT" => path == "/state",
        _ => false,
    }
}
// Mantener el orden de los pasos tal como los produce el planificador.
fn call(socket: &str, packet: Value) -> io::Result<(u16, Box<serde_json::value::RawValue>)> {
    let mut conn = UnixStream::connect(socket)?;
    conn.set_read_timeout(Some(Duration::from_secs(200)))?;
    writeln!(conn, "{}", packet)?;
    let mut line = String::new();
    BufReader::new(conn).read_line(&mut line)?;
    Ok(serde_json::from_str(&line)?)
}
impl App {
    pub fn serve(&self, mut req: Request) {
        let method = req.method().as_str().to_owned();
        let url = req.url().to_owned();
        if header(&req, "Host") != self.origin.strip_prefix("http://") {
            return reject(req, 403);
        }
        if method == "GET" {
            if url == "/" {
                let page = include_str!("../index.html")
                    .replace("BOOT_TOKEN", &self.token)
                    .replace("BOOT_PROVIDER", &self.provider);
                return send(req, 200, page, "text/html; charset=utf-8");
            }
            if let Some(asset) = static_file(&url) {
                return send(
                    req,
                    200,
                    asset.into(),
                    if url.ends_with(".css") {
                        "text/css; charset=utf-8"
                    } else {
                        "text/javascript; charset=utf-8"
                    },
                );
            }
            if url == "/session" && header(&req, "X-Sala-Refresh") == Some("1") {
                return reply(req, 200, json!({"token":self.token}));
            }
        }
        if header(&req, "X-Sala") != Some(self.token.as_str()) {
            return reject(req, 403);
        }
        if method == "GET" {
            if let Some(resource) = url.strip_prefix("/media/") {
                return crate::media::serve(req, &self.media, resource);
            }
        }
        if method == "POST" {
            if let Some(id) = url.strip_prefix("/footage/") {
                if header(&req, "Origin") != Some(&self.origin)
                    || header(&req, "Content-Type") != Some("application/octet-stream")
                    || header(&req, "Content-Length").is_none()
                    || req
                        .headers()
                        .iter()
                        .any(|h| h.field.equiv("Transfer-Encoding"))
                {
                    return reject(req, 403);
                }
                let status = crate::media::upload(&mut req, &self.media, id).unwrap_or(500);
                return reply(req, status, json!({}));
            }
        }
        if !route(&method, &url) {
            return reject(req, 404);
        }
        let mut data = Value::Null;
        if method != "GET" {
            if header(&req, "Origin") != Some(&self.origin)
                || header(&req, "Content-Type") != Some("application/json")
                || req
                    .headers()
                    .iter()
                    .any(|h| h.field.equiv("Transfer-Encoding"))
            {
                return reject(req, 403);
            }
            let limit = match url.as_str() {
                "/state" => 32_000_000,
                "/studio" | "/pinterest" => 3000000,
                "/spend" | "/runs" => 512000,
                _ => 32000,
            };
            let size = req.body_length().unwrap_or(0);
            if size == 0 || size > limit || header(&req, "Content-Length").is_none() {
                return reject(req, 413);
            }
            let mut bytes = Vec::with_capacity(size);
            if req
                .as_reader()
                .take(size as u64)
                .read_to_end(&mut bytes)
                .is_err()
                || bytes.len() != size
            {
                return reject(req, 400);
            }
            data = match serde_json::from_slice::<Value>(&bytes) {
                Ok(v) if v.is_object() => v,
                _ => return reject(req, 400),
            };
        }
        if url == "/state" {
            let mut store = self.store.lock().unwrap();
            if method == "GET" {
                return reply(req, 200, store.read());
            }
            let status = store.update(&data).unwrap_or(503);
            return reply(req, status, json!({}));
        }
        match call(
            &self.socket,
            json!({"method":method,"path":url,"data":data}),
        ) {
            Ok((status, value)) => send(
                req,
                status,
                value.get().to_owned(),
                "application/json; charset=utf-8",
            ),
            Err(_) => reply(
                req,
                503,
                json!({"error":"El motor de agentes no responde. Reinicia Sala."}),
            ),
        }
    }
}
pub fn start(server: Server, app: App) {
    let app = Arc::new(app);
    let server = Arc::new(server);
    for _ in 0..12 {
        let (app, server) = (app.clone(), server.clone());
        std::thread::spawn(move || {
            while let Ok(req) = server.recv() {
                app.serve(req)
            }
        });
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn allowlist() {
        assert!(route("PUT", "/state") && route("POST", "/ask"));
        assert!(!route("GET", "/ask") && !route("POST", "/state") && !route("POST", "/other"));
        assert!(static_file("/personajes.js").is_some());
        for path in ["/sala.py", "/../Cargo.toml", "/.sala", "/src/main.rs"] {
            assert!(static_file(path).is_none())
        }
    }
}

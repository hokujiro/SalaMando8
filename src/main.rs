mod media;
mod server;
mod state;

use std::io::{BufRead, BufReader};
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::{env, path::PathBuf};
use tao::{
    dpi::LogicalSize,
    event::{Event, WindowEvent},
    event_loop::{ControlFlow, EventLoop},
    window::WindowBuilder,
};

extern "C" {
    fn sala_menus();
    fn sala_dialogs();
}

struct Engine(Child);
impl Drop for Engine {
    fn drop(&mut self) {
        drop(self.0.stdin.take());
        let _ = self.0.wait();
    }
}
fn start() -> Result<(Engine, String), Box<dyn std::error::Error + Send + Sync>> {
    let exe = env::current_exe()?;
    let bundle = exe.parent().unwrap().parent().unwrap();
    let packaged = bundle.join("Resources/motor");
    let root = if packaged.join("sala.py").is_file() {
        packaged
    } else {
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
    };
    let base = env::var_os("SALA_DATA_DIR")
        .map(PathBuf::from)
        .unwrap_or_else(|| {
            let project = if bundle.ends_with("Contents") {
                bundle.parent().unwrap().parent().unwrap()
            } else {
                &root
            };
            if project.join("Cargo.toml").exists() && project.join("sala.py").exists() {
                project.to_path_buf()
            } else {
                PathBuf::from(env::var_os("HOME").unwrap()).join("Library/Application Support/Sala")
            }
        });
    let path = format!(
        "{}:/opt/homebrew/bin:/usr/local/bin:{}/.local/bin:/opt/anaconda3/bin",
        env::var("PATH").unwrap_or_default(),
        env::var("HOME")?
    );
    let port = env::var("SALA_PORT")
        .unwrap_or_else(|_| "48731".into())
        .parse::<u16>()?;
    let host = format!("127.0.0.1:{port}");
    let origin = format!("http://{host}");
    let http = tiny_http::Server::http(&host)?;
    let folder = base.join(".sala");
    use std::os::unix::fs::DirBuilderExt;
    std::fs::DirBuilder::new()
        .recursive(true)
        .mode(0o700)
        .create(&folder)?;
    let store = Mutex::new(state::Store::open(
        folder.join(format!("estado-{port}.json")),
    )?);
    let mut bytes = [0u8; 32];
    getrandom::fill(&mut bytes).map_err(|_| "Sin entropía")?;
    let token = bytes.iter().map(|b| format!("{b:02x}")).collect();
    let mut worker = Engine(
        Command::new("python3")
            .args(["-I", "-B"])
            .arg(root.join("sala.py"))
            .arg("--worker")
            .env("SALA_DATA_DIR", &base)
            .env("PATH", path)
            .env("SALA_PORT", port.to_string())
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()?,
    );
    let mut hello = String::new();
    let mut output = BufReader::new(worker.0.stdout.take().unwrap());
    output.read_line(&mut hello)?;
    std::thread::spawn(move || {
        let _ = std::io::copy(&mut output, &mut std::io::stderr());
    });
    let (socket, provider) = hello
        .trim()
        .split_once(' ')
        .ok_or("No arrancó el motor de agentes")?;
    server::start(
        http,
        server::App {
            origin: origin.clone(),
            token,
            media: folder.join(format!("estudio-{port}")),
            socket: socket.into(),
            provider: provider.into(),
            store,
        },
    );
    println!("{origin}");
    Ok((worker, origin))
}

fn main() {
    let headless = env::var("BROWSER").as_deref() == Ok("/usr/bin/true")
        || env::args().any(|a| a == "--server");
    let (engine, origin) = match start() {
        Ok(v) => v,
        Err(e) => {
            eprintln!("No se pudo abrir Sala. {e}");
            if !headless {
                let _=Command::new("/usr/bin/osascript").args(["-e",r#"display alert "No se pudo abrir Sala" message "Comprueba si ya está abierta, si la app sigue dentro de su carpeta y si Python está disponible.""#]).status();
            }
            std::process::exit(1)
        }
    };
    if headless {
        let (tx, rx) = std::sync::mpsc::channel();
        ctrlc::set_handler(move || {
            let _ = tx.send(());
        })
        .unwrap();
        let _ = rx.recv();
        drop(engine);
        return;
    }
    let event_loop = EventLoop::new();
    let window = WindowBuilder::new()
        .with_title("Sala de Mando")
        .with_inner_size(LogicalSize::new(1360., 890.))
        .with_min_inner_size(LogicalSize::new(740., 550.))
        .build(&event_loop)
        .expect("Ventana de Sala");
    unsafe { sala_menus() }
    let home = format!("{origin}/");
    let blobs = format!("blob:{origin}/");
    let view = wry::WebViewBuilder::new()
        .with_url(&home)
        .with_navigation_handler(move |url| url == home || url.starts_with(&blobs))
        .with_new_window_req_handler(|_, _| wry::NewWindowResponse::Deny)
        .with_download_started_handler(|_, path| {
            let Some(name) = path.file_name() else {
                return false;
            };
            let Ok(home) = env::var("HOME") else {
                return false;
            };
            let target = PathBuf::from(home).join("Downloads").join(name);
            if target.exists() {
                return false;
            }
            *path = target;
            true
        })
        .build(&window)
        .expect("Vista de Sala");
    unsafe { sala_dialogs() }
    let mut process = Some(engine);
    event_loop.run(move |event, _, control| {
        let _keep = (&view, &window);
        *control = ControlFlow::Wait;
        if matches!(
            event,
            Event::WindowEvent {
                event: WindowEvent::CloseRequested,
                ..
            } | Event::LoopDestroyed
        ) {
            drop(process.take());
            *control = ControlFlow::Exit;
        }
    });
}
